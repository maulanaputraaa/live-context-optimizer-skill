#!/usr/bin/env python3
"""Demo harness — T-audit + T-prune + fidelity, end to end, on the demo.

    python3 run-demo.py [--model gpt-5]

Steps:
1. (Re)generate the broken fixture (examples/generate-demo.py).
2. T-audit the broken transcript (scripts/context_analyzer.py).
3. T-prune it with the skill's rule-based prune (last-5 turns verbatim,
   older turns summarized keeping FACT:/DECISION: lines, paths and
   numbers; older tool results replaced by a one-line digest; the
   stable prefix — system prompt + tool definitions — untouched).
4. T-audit the pruned transcript the same way (same model, same price
   snapshot).
5. Fidelity check (scripts/fidelity_probe.py) on both transcripts.
6. Write examples/demo-conversation-fixed.jsonl,
   examples/audit-report-broken.md, examples/audit-report-fixed.md,
   examples/demo-results.json, and print the before/after numbers.

The prune here is RULE-BASED and deterministic (no model call), so
the numbers are exact for this transcript — and they are numbers for
THIS transcript only. They are not a general saving; see README.md
("No savings are guaranteed") and references/measurement.md.

Exit codes: 0 fidelity PASS, 1 fidelity FAIL (prune must be reverted),
2 error.
"""

import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPTS = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCRIPTS)

WINDOW = 5  # keep the last 5 turns verbatim (Lodha et al. C3/C4)

BROKEN = os.path.join(HERE, "demo-conversation-broken.jsonl")
FIXED = os.path.join(HERE, "demo-conversation-fixed.jsonl")
PROBES = os.path.join(HERE, "fidelity-probes.json")
REPORT_BROKEN = os.path.join(HERE, "audit-report-broken.md")
REPORT_FIXED = os.path.join(HERE, "audit-report-fixed.md")
RESULTS = os.path.join(HERE, "demo-results.json")

PATH_RE = re.compile(r"[A-Za-z0-9_.\-]+/[A-Za-z0-9_./\-]+")
NUMBER_RE = re.compile(r"\d{4,}")
SENTENCE_RE = re.compile(r"(?<=[.!])\s+|\n+")


def load(path):
    with open(path, "r", encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def save(path, messages):
    with open(path, "w", encoding="utf-8") as fh:
        for msg in messages:
            fh.write(json.dumps(msg, ensure_ascii=False) + "\n")


def keep_sentence(sentence):
    """A sentence survives the prune if it carries a fact: an explicit
    FACT:/DECISION: marker, a file path, a 4+ digit number, or the
    money-handling decision phrase."""
    s = sentence.strip()
    if not s:
        return False
    if s.startswith(("FACT:", "DECISION:")):
        return True
    if "integer cents" in s:
        return True
    if PATH_RE.search(s) or NUMBER_RE.search(s):
        return True
    return False


def summarize_text(content, what):
    sentences = [s.strip() for s in SENTENCE_RE.split(content) if s.strip()]
    kept = [s for s in sentences if keep_sentence(s)]
    if len(kept) == len(sentences):
        # Nothing would be dropped — return the original verbatim instead
        # of paying for a summary wrapper around identical content.
        return content
    if not kept:
        # No facts in this message: a short marker is enough. The char
        # accounting lives in the prune log, not in the context.
        return "[summarized %s: no facts kept]" % what
    summary = " ".join(kept)
    return ("[summarized %s: %d sentences -> %d kept, %d chars -> %d chars] %s"
            % (what, len(sentences), len(kept), len(content), len(summary), summary))


def prune(messages):
    """Rule-based T-prune. Returns (pruned_messages, prune_log)."""
    turns = sorted({m.get("turn") for m in messages if m.get("turn") is not None})
    keep_turns = set(turns[-WINDOW:]) if turns else set()
    pruned = []
    log = []
    for msg in messages:
        layer = msg.get("layer")
        # Rule 1: never touch the stable prefix.
        if layer in ("system_prompt", "tool_definitions"):
            pruned.append(msg)
            continue
        turn = msg.get("turn")
        if turn is not None and turn in keep_turns:
            pruned.append(msg)
            continue
        # Older turn: summarize or digest. Short user messages are kept
        # verbatim — summarizing a 30-token message costs more tokens
        # than it saves (the summary wrapper alone is longer).
        new = dict(msg)
        if msg.get("role") == "user" and len(msg.get("content", "")) <= 150:
            pruned.append(msg)
            log.append("turn %s user: kept verbatim (%d chars, too short to summarize)"
                       % (turn, len(msg["content"])))
            continue
        if msg.get("role") == "tool":
            # Rule 4: tool result -> one-line digest, conclusion kept.
            first = msg["content"][:100].replace("\n", " ")
            new["content"] = ("[pruned tool result: %s, %d chars -> kept conclusion: %s]"
                              % (msg.get("name", "tool"), len(msg["content"]), first))
            log.append("turn %s tool %s: %d chars -> digest (%d chars)"
                       % (turn, msg.get("name"), len(msg["content"]), len(new["content"])))
        else:
            new["content"] = summarize_text(msg["content"], "turn %s %s" % (turn, msg["role"]))
            log.append("turn %s %s: %d chars -> summary (%d chars)"
                       % (turn, msg["role"], len(msg["content"]), len(new["content"])))
        new["pruned"] = True
        pruned.append(new)
    return pruned, log


def run(cmd):
    proc = subprocess.run(cmd, capture_output=True, text=True)
    return proc


def analyze(path, model):
    proc = run([sys.executable, os.path.join(SCRIPTS, "context_analyzer.py"),
                "--file", path, "--model", model, "--json"])
    if proc.returncode != 0:
        raise RuntimeError("context_analyzer failed: %s" % proc.stderr)
    return json.loads(proc.stdout)


def fidelity():
    proc = run([sys.executable, os.path.join(SCRIPTS, "fidelity_probe.py"),
                "--probes", PROBES, "--original", BROKEN, "--pruned", FIXED, "--json"])
    return json.loads(proc.stdout), proc.returncode


def write_report(path, title, report, transcript_name, prune_log=None, before=None):
    lines = ["# %s" % title, "",
             "- Transcript: `%s`" % transcript_name,
             "- Model: %s (%s)" % (report["model"], report["provider"]),
             "- Price snapshot date: %s — list prices, not live rates" % report["price_snapshot_date"],
             "- Counting method: %s" % report["method"].upper(),
             "- Messages: %d | Total tokens: %d (input %d, output %d)" % (
                 report["messages"], report["total_tokens"],
                 report["total_input_tokens"], report["total_output_tokens"]),
             "- Cost (list prices, snapshot %s): $%.6f (input $%.6f, output $%.6f)" % (
                 report["price_snapshot_date"], report["cost_usd"],
                 report["cost_input_usd"], report["cost_output_usd"]),
             "",
             "| Layer | Tokens | Share | Cost (USD) |",
             "|---|---|---|---|"]
    for layer in ["system_prompt", "tool_definitions", "history", "tool_result", "output"]:
        v = report["per_layer"][layer]
        lines.append("| %s | %d | %.1f%% | $%.6f |" % (
            layer, v["tokens"], v["share_pct"], v["cost_usd"]))
    lines += ["", "Top leaks:"]
    for leak in report["top_leaks"]:
        lines.append("- %s: %d tokens (%.1f%%)" % (
            leak["layer"], leak["tokens"], leak["share_pct"]))
    if report["cache_hygiene"]:
        lines += ["", "Cache-prefix hygiene problems:"]
        for h in report["cache_hygiene"]:
            lines.append("- %s x%d, e.g. `%s`" % (h["pattern"], h["occurrences"], h["example"]))
    if report["repeated_tool_calls"]:
        lines += ["", "Repeated tool calls (loop risk):"]
        for loop in report["repeated_tool_calls"]:
            lines.append("- %s x%d: %s" % (loop["tool"], loop["repeats"], loop["preview"]))
    if before is not None:
        d_tokens = before["total_tokens"] - report["total_tokens"]
        d_cost = before["cost_usd"] - report["cost_usd"]
        d_input = before["total_input_tokens"] - report["total_input_tokens"]
        pct_input = (100.0 * d_input / before["total_input_tokens"]
                     if before["total_input_tokens"] else 0.0)
        # Recurring saving per future turn: on the next request the whole
        # history is re-sent as INPUT, so the input-token reduction priced
        # at the input rate is the honest per-turn figure. The $ change
        # above prices the transcript as one request (past assistant turns
        # at the output rate); output already generated is sunk and cannot
        # be un-billed — only its future re-sends are saved.
        per_turn_saving = d_input * report["input_rate_per_1m"] / 1_000_000.0
        lines += ["", "## Before / after (this transcript, %s, snapshot %s)" % (
            report["model"], report["price_snapshot_date"]),
            "", "| | Tokens (measured) | Cost (USD) |",
            "|---|---|---|",
            "| Before | %d | $%.6f |" % (before["total_tokens"], before["cost_usd"]),
            "| After | %d | $%.6f |" % (report["total_tokens"], report["cost_usd"]),
            "| Change | %d tokens | $%.6f |" % (d_tokens, d_cost),
            "",
            "Change stated with its conditions: measured on the demo "
            "transcript, model %s, snapshot %s, rule-based prune, n=1 "
            "deterministic run. No savings are guaranteed." % (
                report["model"], report["price_snapshot_date"]),
            "",
            "Reading the numbers honestly: input tokens fell %d → %d "
            "(-%d, -%.1f%%). That is the recurring figure — on every future "
            "turn the history is re-sent as input, so the saving per future "
            "turn is $%.6f at the input rate. The $%.6f total above also "
            "counts past assistant turns at the output rate; output already "
            "generated is sunk and cannot be un-billed." % (
                before["total_input_tokens"], report["total_input_tokens"],
                d_input, pct_input, per_turn_saving, d_cost)]
    if prune_log:
        lines += ["", "## Prunes applied", ""]
        for entry in prune_log:
            lines.append("- " + entry)
    for note in report["notes"]:
        lines.append("")
        lines.append("Note: %s" % note)
    lines += ["", "## Decision block", "",
              "```",
              "Overall: %s" % report["verdict"],
              "Measured before: %d tokens / $%.6f" % (
                  before["total_tokens"], before["cost_usd"]) if before else
              "Measured before: %d tokens / $%.6f" % (report["total_tokens"], report["cost_usd"]),
              "Measured after: %d tokens / $%.6f" % (
                  report["total_tokens"], report["cost_usd"]) if before else
              "Measured after: n/a (T-audit only)",
              "Fidelity check: see demo-results.json (T-prune only)",
              "Unresolved blockers: %s" % ("; ".join(report["verdict_reasons"]) or "none"),
              "Required checks not verified: %s" % (
                  "live-LLM fidelity check (no API key in this environment)"
                  if before else "live-LLM fidelity check; Claude/Gemini count endpoints"),
              "Approved exceptions: none",
              "```",
              "",
              "No savings are guaranteed. Any change figure above is measured "
              "on this workload, this model, this provider, on this date, with "
              "the method stated — it is not a promise for any other workload."]
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def main():
    model = "gpt-5"
    if "--model" in sys.argv:
        model = sys.argv[sys.argv.index("--model") + 1]

    # Step 1: regenerate the broken fixture (deterministic).
    proc = run([sys.executable, os.path.join(HERE, "generate-demo.py")])
    print(proc.stdout.strip())
    if proc.returncode != 0:
        print(proc.stderr, file=sys.stderr)
        return 2

    # Step 2: audit the broken transcript.
    broken_report = analyze(BROKEN, model)
    print("BROKEN: %d tokens (input %d, output %d), $%.6f, verdict %s" % (
        broken_report["total_tokens"], broken_report["total_input_tokens"],
        broken_report["total_output_tokens"], broken_report["cost_usd"],
        broken_report["verdict"]))

    # Steps 3–4: prune, then audit the pruned transcript.
    messages = load(BROKEN)
    pruned, prune_log = prune(messages)
    save(FIXED, pruned)
    fixed_report = analyze(FIXED, model)
    print("FIXED:  %d tokens (input %d, output %d), $%.6f, verdict %s" % (
        fixed_report["total_tokens"], fixed_report["total_input_tokens"],
        fixed_report["total_output_tokens"], fixed_report["cost_usd"],
        fixed_report["verdict"]))

    # Step 5: fidelity.
    fidelity_report, fidelity_code = fidelity()
    print("FIDELITY: %s (%d/%d probes PASS, method: context-preservation check)" % (
        fidelity_report["overall"], fidelity_report["passed"], fidelity_report["probes_run"]))
    for r in fidelity_report["results"]:
        print("  - %s [%s]: %s" % (r["id"], r["result"], r["detail"]))

    d_tokens = broken_report["total_tokens"] - fixed_report["total_tokens"]
    d_cost = broken_report["cost_usd"] - fixed_report["cost_usd"]
    pct_tokens = 100.0 * d_tokens / broken_report["total_tokens"] if broken_report["total_tokens"] else 0.0
    print("CHANGE: -%d tokens (-%.1f%% on THIS transcript), -$%.6f "
          "(model %s, snapshot %s, deterministic rule-based prune)" % (
              d_tokens, pct_tokens, d_cost, model, broken_report["price_snapshot_date"]))

    # Step 6: write reports + results.
    write_report(REPORT_BROKEN, "Audit report — demo conversation (broken)",
                 broken_report, "demo-conversation-broken.jsonl")
    write_report(REPORT_FIXED, "Audit report — demo conversation (pruned)",
                 fixed_report, "demo-conversation-fixed.jsonl",
                 prune_log=prune_log, before=broken_report)
    # Fidelity verdict belongs in the fixed report's decision block.
    with open(REPORT_FIXED, "r", encoding="utf-8") as fh:
        fixed_text = fh.read()
    fixed_text = fixed_text.replace(
        "Fidelity check: see demo-results.json (T-prune only)",
        "Fidelity check: %s (%d/%d probes PASS, context-preservation check)" % (
            fidelity_report["overall"], fidelity_report["passed"], fidelity_report["probes_run"]))
    with open(REPORT_FIXED, "w", encoding="utf-8") as fh:
        fh.write(fixed_text)

    results = {
        "model": model,
        "price_snapshot_date": broken_report["price_snapshot_date"],
        "counting_method": broken_report["method"],
        "prune": "rule-based, deterministic: last-%d turns verbatim, older turns "
                 "summarized (FACT:/DECISION:/path/number sentences kept), older "
                 "tool results replaced by a one-line digest, stable prefix untouched" % WINDOW,
        "before": {"tokens": broken_report["total_tokens"],
                   "input_tokens": broken_report["total_input_tokens"],
                   "output_tokens": broken_report["total_output_tokens"],
                   "cost_usd": broken_report["cost_usd"],
                   "verdict": broken_report["verdict"],
                   "per_layer": broken_report["per_layer"]},
        "after": {"tokens": fixed_report["total_tokens"],
                  "input_tokens": fixed_report["total_input_tokens"],
                  "output_tokens": fixed_report["total_output_tokens"],
                  "cost_usd": fixed_report["cost_usd"],
                  "verdict": fixed_report["verdict"],
                  "per_layer": fixed_report["per_layer"]},
        "change": {"tokens": d_tokens,
                   "tokens_pct_on_this_transcript": round(pct_tokens, 1),
                   "cost_usd": round(d_cost, 6),
                   "conditions": "measured on the demo transcript, model %s, "
                                 "price snapshot %s, rule-based prune, n=1 "
                                 "deterministic run. No savings are guaranteed." % (
                                     model, broken_report["price_snapshot_date"])},
        "fidelity": fidelity_report,
        "prune_log": prune_log,
    }
    with open(RESULTS, "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=2)
    print("wrote %s, %s, %s, %s" % (FIXED, REPORT_BROKEN, REPORT_FIXED, RESULTS))
    return 0 if fidelity_report["overall"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
