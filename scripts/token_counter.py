#!/usr/bin/env python3
"""Token counter — the measurement primitive of live-context-optimizer.

Counts tokens in text (stdin, a file, or --text) with a REAL tokenizer
when one exists for the model family, and says so honestly when it cannot.

Rules (from references/measurement.md):
- OpenAI-family models (gpt-5, gpt-4o, gpt-6.2-sol): tiktoken
  ``o200k_base`` — exact for text. Method reported as "measured".
- Claude models: there is NO official local tokenizer. This script
  REFUSES to report a tiktoken count as a measurement for Claude: it
  prints an estimate (chars / 4) labelled method "estimated" and tells
  the user to use the free POST /v1/messages/count_tokens endpoint.
  A tiktoken count for Claude undercounts by a median 14% (9% prose,
  16% Python, 27% JSON, worst 38% — research report §2.7).
- Gemini models: no local tokenizer either; same estimated path, and
  the free countTokens endpoint is the measured alternative.
- If tiktoken is not installed, OpenAI-family counts also fall back to
  chars / 4 and are labelled "estimated" — never "measured".

Usage:
    python3 token_counter.py --model gpt-5 --file transcript.txt
    python3 token_counter.py --model gpt-5 --text "hello world"
    echo "hello" | python3 token_counter.py --model gpt-5
    python3 token_counter.py --model gpt-5 --file a.txt --json
    python3 token_counter.py --model claude-sonnet-5.5 --file a.txt

Exit codes: 0 ok (including the honest-estimate path for Claude/Gemini),
2 usage error / unreadable input.
"""

import argparse
import json
import sys

# Model family -> (tokenizer, measured?) mapping.
MEASURED_ENCODINGS = {
    "gpt-5": "o200k_base",
    "gpt-4o": "o200k_base",
    "gpt-6.2-sol": "o200k_base",
}

COUNT_ENDPOINTS = {
    "claude-sonnet-5.5": "POST /v1/messages/count_tokens (free, Anthropic)",
    "claude-opus-5.5": "POST /v1/messages/count_tokens (free, Anthropic)",
    "claude-haiku-5.5": "POST /v1/messages/count_tokens (free, Anthropic)",
    "claude-fable-5.2": "POST /v1/messages/count_tokens (free, Anthropic)",
    "gemini-4-carbon": "countTokens endpoint (free, Google, 3000 req/min)",
    "gemini-3.1-pro": "countTokens endpoint (free, Google, 3000 req/min)",
}

CLAUDE_MODELS = {m for m in COUNT_ENDPOINTS if m.startswith("claude-")}


def estimate_chars_div_4(text):
    """Rough estimate only. Always labelled 'estimated', never 'measured'."""
    return max(1, len(text) // 4) if text else 0


def count_measured(text, encoding_name):
    """Real tokenizer count. Raises RuntimeError if tiktoken is missing."""
    try:
        import tiktoken
    except ImportError as exc:
        raise RuntimeError(
            "tiktoken is not installed; cannot produce a MEASURED count. "
            "Install it (pip install tiktoken) or accept an 'estimated' "
            "chars/4 number instead."
        ) from exc
    enc = tiktoken.get_encoding(encoding_name)
    return len(enc.encode(text))


def count_text(text, model):
    """Return (tokens, method, note). method is 'measured' or 'estimated'."""
    if model in MEASURED_ENCODINGS:
        try:
            tokens = count_measured(text, MEASURED_ENCODINGS[model])
            return tokens, "measured", (
                "tiktoken %s (exact for text)" % MEASURED_ENCODINGS[model]
            )
        except RuntimeError as exc:
            return estimate_chars_div_4(text), "estimated", (
                "tiktoken unavailable (%s); chars/4 fallback — ESTIMATED, "
                "not measured" % exc
            )
    if model in CLAUDE_MODELS:
        return estimate_chars_div_4(text), "estimated", (
            "NO local tokenizer exists for Claude — tiktoken must NOT be "
            "used (median undercount 14%%). Use %s for a measured count. "
            "This number is chars/4, ESTIMATED only."
            % COUNT_ENDPOINTS[model]
        )
    if model in COUNT_ENDPOINTS:
        return estimate_chars_div_4(text), "estimated", (
            "No local tokenizer for Gemini. Use %s for a measured count. "
            "This number is chars/4, ESTIMATED only." % COUNT_ENDPOINTS[model]
        )
    return estimate_chars_div_4(text), "estimated", (
        "Unknown model '%s'; chars/4 fallback — ESTIMATED only." % model
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description="Count tokens (measured when possible).")
    parser.add_argument("--model", default="gpt-5",
                        help="Model the count is for (default: gpt-5).")
    parser.add_argument("--file", help="File to count.")
    parser.add_argument("--text", help="Literal text to count.")
    parser.add_argument("--json", action="store_true", help="Emit JSON.")
    args = parser.parse_args(argv)

    if args.file:
        try:
            with open(args.file, "r", encoding="utf-8") as fh:
                text = fh.read()
        except OSError as exc:
            print("error: cannot read %s: %s" % (args.file, exc), file=sys.stderr)
            return 2
    elif args.text is not None:
        text = args.text
    else:
        text = sys.stdin.read()

    tokens, method, note = count_text(text, args.model)
    result = {
        "model": args.model,
        "tokens": tokens,
        "method": method,
        "chars": len(text),
        "note": note,
    }
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("model:  %s" % args.model)
        print("tokens: %d (%s)" % (tokens, method.upper()))
        print("chars:  %d" % len(text))
        print("note:   %s" % note)
        if method == "estimated":
            print("WARNING: this number is an ESTIMATE — do not report it as a measurement.",
                  file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
