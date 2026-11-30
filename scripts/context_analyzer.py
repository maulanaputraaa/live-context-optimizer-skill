#!/usr/bin/env python3
"""Context analyzer — T-audit mode of live-context-optimizer.

Reads a conversation transcript in JSONL (one message per line) and
attributes tokens per layer, prices them at list rates from
prices.json (snapshot date recorded — never claimed as live rates),
and flags the top leaks: repeated identical tool calls (loop risk),
cache-prefix hygiene problems, and budget breaches.

Transcript format (one JSON object per line):
    {"role": "system"|"user"|"assistant"|"tool",
     "layer": "system_prompt"|"tool_definitions"|"history"|"tool_result"|"output",
     "name": "<tool name, for tool messages>",
     "content": "<text>"}

Layer is authoritative when present; when absent it is derived from
role: system -> system_prompt, tool -> tool_result,
assistant -> output, user -> history. A message may carry BOTH a
tool-call (assistant, layer "tool_definitions" is NOT used for calls —
tool definitions are the system/tool-schema block, usually one big
"system" or "tool_definitions" message).

Token counting: tiktoken o200k_base for OpenAI-family models
(method "measured"). For Claude/Gemini models the counts are
chars/4 and the whole report is labelled "estimated" — see
token_counter.py and references/measurement.md.

Cost: input tokens are priced at the model's input rate, output
tokens (assistant messages) at the output rate. Tool-result and
history tokens are input on the next request, so they are priced as
input. Cache-read pricing is NOT applied unless --cache-hit-rate is
given, and then only to the system_prompt + tool_definitions layers
(the stable prefix); the report states the assumption.

Usage:
    python3 context_analyzer.py --file transcript.jsonl --model gpt-5
    python3 context_analyzer.py --file transcript.jsonl --model gpt-5 --json
    python3 context_analyzer.py --file transcript.jsonl --model gpt-5 \
        --budget-tokens 20000 --budget-usd 0.05
    python3 context_analyzer.py --file transcript.jsonl --model gpt-5 \
        --cache-hit-rate 0.8

Exit codes: 0 ok, 2 usage error / unreadable input. A budget breach
or a loop finding does NOT change the exit code — it is reported in
the verdict field (GO / CONDITIONAL GO / NO-GO per SKILL.md).
"""

import argparse
import collections
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from token_counter import count_text  # noqa: E402

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PRICES_PATH = os.path.join(SCRIPT_DIR, "prices.json")

LAYERS = ["system_prompt", "tool_definitions", "history", "tool_result", "output"]
ROLE_TO_LAYER = {
    "system": "system_prompt",
    "tool": "tool_result",
    "assistant": "output",
    "user": "history",
}

# Patterns that make a cache prefix unstable: a value that changes
# every request placed before the cache breakpoint kills the hit.
DYNAMIC_PATTERNS = {
    "timestamp": re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}"),
    "uuid": re.compile(
        r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.I),
    "request_id": re.compile(r"(request[_-]?id|trace[_-]?id|session[_-]?id)\s*[:=]\s*\S+", re.I),
    "epoch": re.compile(r"\b1[67]\d{8}\b"),
}


def load_prices():
    with open(PRICES_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


def load_transcript(path):
    messages = []
    with open(path, "r", encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError("line %d: invalid JSON: %s" % (lineno, exc))
            if "content" not in msg or "role" not in msg:
                raise ValueError("line %d: message needs 'role' and 'content'" % lineno)
            messages.append(msg)
    if not messages:
        raise ValueError("transcript is empty")
    return messages


def layer_of(msg):
    layer = msg.get("layer")
    if layer in LAYERS:
        return layer
    return ROLE_TO_LAYER.get(msg.get("role"), "history")


def analyze(messages, model, prices, cache_hit_rate=None):
    model_info = prices["models"].get(model)
    if model_info is None:
        raise ValueError("unknown model '%s' in prices.json" % model)
    snapshot = prices["snapshot_date"]
    per_layer = {layer: {"tokens": 0, "messages": 0, "chars": 0} for layer in LAYERS}
    method = "measured"
    notes = []
    total_input = 0
    total_output = 0
    tool_call_counts = collections.Counter()
    tool_call_examples = {}

    for msg in messages:
        layer = layer_of(msg)
        content = msg.get("content", "")
        tokens, m, note = count_text(content, model)
        if m == "estimated":
            method = "estimated"
        per_layer[layer]["tokens"] += tokens
        per_layer[layer]["messages"] += 1
        per_layer[layer]["chars"] += len(content)
        if msg.get("role") == "assistant":
            total_output += tokens
        else:
            total_input += tokens
        # Loop detection: identical tool calls (same name + same args text).
        # Messages already pruned by T-prune (digest placeholders) are
        # NOT counted — a repeated digest is the prune working, not a loop.
        if (msg.get("role") == "tool" or msg.get("tool_call")) and not content.startswith("[pruned tool result"):
            key_source = (msg.get("name") or "") + "|" + content[:500]
            key = hashlib.sha256(key_source.encode("utf-8")).hexdigest()[:12]
            tool_call_counts[key] += 1
            tool_call_examples.setdefault(key, {
                "name": msg.get("name") or msg.get("tool_call") or "(unnamed)",
                "preview": content[:120].replace("\n", " "),
            })

    input_rate = model_info["input"] / 1_000_000.0
    output_rate = model_info["output"] / 1_000_000.0
    cache_read_rate = model_info.get("cache_read")
    if cache_read_rate is not None:
        cache_read_rate = cache_read_rate / 1_000_000.0

    # Cost. Without a cache assumption, everything is priced at full
    # input/output rates. With --cache-hit-rate, that fraction of the
    # stable prefix (system_prompt + tool_definitions) is priced at the
    # cache-read rate instead.
    prefix_tokens = per_layer["system_prompt"]["tokens"] + per_layer["tool_definitions"]["tokens"]
    cost_input_full = total_input * input_rate
    cost_output = total_output * output_rate
    cache_saving = 0.0
    if cache_hit_rate is not None and cache_read_rate is not None:
        cache_saving = prefix_tokens * cache_hit_rate * (input_rate - cache_read_rate)
        notes.append(
            "Cache assumption: %.0f%% hit rate on the stable prefix "
            "(system_prompt + tool_definitions, %d tokens) at the cache-read "
            "rate $%.2f/1M. Only the cached prefix is discounted; output is "
            "never discounted by caching." % (
                cache_hit_rate * 100, prefix_tokens, model_info["cache_read"]))
    cost_total = cost_input_full + cost_output - cache_saving

    # Top leaks: layers ranked by tokens.
    ranked = sorted(per_layer.items(), key=lambda kv: kv[1]["tokens"], reverse=True)
    total_tokens = total_input + total_output

    # Cache hygiene: dynamic values inside the stable prefix.
    hygiene = []
    prefix_text = "\n".join(
        m.get("content", "") for m in messages
        if layer_of(m) in ("system_prompt", "tool_definitions"))
    for name, pattern in DYNAMIC_PATTERNS.items():
        found = pattern.findall(prefix_text)
        if found:
            hygiene.append({
                "pattern": name,
                "occurrences": len(found),
                "example": str(found[0])[:80],
                "effect": "A value that changes every request before the cache "
                          "breakpoint makes the prefix non-identical, so the "
                          "cache misses. Move it after the breakpoint or "
                          "out of the prefix.",
            })

    # Loop findings: the same tool call (name + first 500 chars of
    # content) appearing 3+ times.
    loops = []
    for key, count in tool_call_counts.most_common():
        if count >= 3:
            loops.append({
                "tool": tool_call_examples[key]["name"],
                "repeats": count,
                "preview": tool_call_examples[key]["preview"],
                "effect": "Identical tool call repeated %d times — each repeat "
                          "re-sends its result on every following turn "
                          "(O(n^2) cost). A loop guard must stop this."
                          % count,
            })

    if method == "estimated":
        notes.append(
            "Token counts are ESTIMATED (chars/4) for model %s — no local "
            "tokenizer exists for this provider. Use the provider count "
            "endpoint for measured numbers. Costs derived from estimated "
            "counts are estimates too." % model)

    return {
        "model": model,
        "provider": model_info["provider"],
        "price_snapshot_date": snapshot,
        "method": method,
        "messages": len(messages),
        "total_tokens": total_tokens,
        "total_input_tokens": total_input,
        "total_output_tokens": total_output,
        "cost_usd": round(cost_total, 6),
        "cost_input_usd": round(cost_input_full - cache_saving, 6),
        "cost_output_usd": round(cost_output, 6),
        "input_rate_per_1m": model_info["input"],
        "output_rate_per_1m": model_info["output"],
        "per_layer": {
            layer: {
                "tokens": v["tokens"],
                "messages": v["messages"],
                "share_pct": round(100.0 * v["tokens"] / total_tokens, 1)
                if total_tokens else 0.0,
                "cost_usd": round(
                    v["tokens"] * (output_rate if layer == "output" else input_rate), 6),
            } for layer, v in per_layer.items()
        },
        "top_leaks": [
            {"layer": layer, "tokens": v["tokens"],
             "share_pct": round(100.0 * v["tokens"] / total_tokens, 1)
             if total_tokens else 0.0}
            for layer, v in ranked[:3] if v["tokens"] > 0
        ],
        "cache_hygiene": hygiene,
        "repeated_tool_calls": loops,
        "notes": notes,
    }


def verdict(report, budget_tokens=None, budget_usd=None):
    """GO / CONDITIONAL GO / NO-GO per SKILL.md §T-audit.

    NO-GO: a repeated identical tool call (loop) was found, or a
    budget is breached. CONDITIONAL GO: cache-hygiene problems found,
    or counts are estimated (measurement not verified). Otherwise GO.
    """
    blockers = []
    if report["repeated_tool_calls"]:
        blockers.append("repeated identical tool call (%d repeats)" % (
            report["repeated_tool_calls"][0]["repeats"]))
    if budget_tokens is not None and report["total_tokens"] > budget_tokens:
        blockers.append("token budget breached: %d > %d" % (
            report["total_tokens"], budget_tokens))
    if budget_usd is not None and report["cost_usd"] > budget_usd:
        blockers.append("cost budget breached: $%.6f > $%.6f" % (
            report["cost_usd"], budget_usd))
    if blockers:
        return "NO-GO", blockers
    conditional = []
    if report["cache_hygiene"]:
        conditional.append("cache-prefix hygiene: %d dynamic pattern(s) in the prefix" % (
            len(report["cache_hygiene"])))
    if report["method"] == "estimated":
        conditional.append("token counts are estimated, not measured")
    if conditional:
        return "CONDITIONAL GO", conditional
    return "GO", []


def render_human(report, blockers_or_notes):
    lines = []
    lines.append("Context audit — model %s (%s), prices snapshot %s" % (
        report["model"], report["provider"], report["price_snapshot_date"]))
    lines.append("Method: %s" % report["method"].upper())
    lines.append("Messages: %d | Total tokens: %d (input %d, output %d)" % (
        report["messages"], report["total_tokens"],
        report["total_input_tokens"], report["total_output_tokens"]))
    lines.append("Cost (list prices, snapshot %s): $%.6f (input $%.6f, output $%.6f)" % (
        report["price_snapshot_date"], report["cost_usd"],
        report["cost_input_usd"], report["cost_output_usd"]))
    lines.append("")
    lines.append("| Layer | Tokens | Share | Cost (USD) |")
    lines.append("|---|---|---|---|")
    for layer in LAYERS:
        v = report["per_layer"][layer]
        lines.append("| %s | %d | %.1f%% | $%.6f |" % (
            layer, v["tokens"], v["share_pct"], v["cost_usd"]))
    lines.append("")
    lines.append("Top leaks:")
    for leak in report["top_leaks"]:
        lines.append("- %s: %d tokens (%.1f%%)" % (
            leak["layer"], leak["tokens"], leak["share_pct"]))
    if report["cache_hygiene"]:
        lines.append("")
        lines.append("Cache-prefix hygiene problems:")
        for h in report["cache_hygiene"]:
            lines.append("- %s x%d, e.g. %s — %s" % (
                h["pattern"], h["occurrences"], h["example"], h["effect"]))
    if report["repeated_tool_calls"]:
        lines.append("")
        lines.append("Repeated tool calls (loop risk):")
        for loop in report["repeated_tool_calls"]:
            lines.append("- %s x%d: %s" % (
                loop["tool"], loop["repeats"], loop["preview"]))
    if report["notes"]:
        lines.append("")
        for note in report["notes"]:
            lines.append("Note: %s" % note)
    lines.append("")
    lines.append("Verdict: %s" % blockers_or_notes[0])
    for item in blockers_or_notes[1]:
        lines.append("- %s" % item)
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Audit token usage of a transcript.")
    parser.add_argument("--file", required=True, help="Transcript JSONL file.")
    parser.add_argument("--model", default="gpt-5", help="Model for pricing/counting.")
    parser.add_argument("--json", action="store_true", help="Emit JSON.")
    parser.add_argument("--budget-tokens", type=int, default=None)
    parser.add_argument("--budget-usd", type=float, default=None)
    parser.add_argument("--cache-hit-rate", type=float, default=None,
                        help="0..1, fraction of the stable prefix served from cache.")
    args = parser.parse_args(argv)

    try:
        prices = load_prices()
        messages = load_transcript(args.file)
        report = analyze(messages, args.model, prices, args.cache_hit_rate)
    except (OSError, ValueError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2

    verdict_text, items = verdict(report, args.budget_tokens, args.budget_usd)
    report["verdict"] = verdict_text
    report["verdict_reasons"] = items
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(render_human(report, (verdict_text, items)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
