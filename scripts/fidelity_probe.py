#!/usr/bin/env python3
"""Fidelity probe runner — T-prune mode of live-context-optimizer.

A prune that loses facts is a failed prune. This runner checks that
every probe fact present in the ORIGINAL context is still present in
the PRUNED context.

What it actually does (read this before quoting its result): it is a
CONTEXT-PRESERVATION check, not a live model run. For each probe it
checks whether the expected fact string (a number, a decision, a file
path — verbatim) occurs in the transcript text. It does NOT call an
LLM. A live-LLM fidelity check — ask the same question to the model
with the original context and with the pruned context and compare the
answers — is the stronger check; it needs a model API key and is
documented in references/measurement.md. It was NOT run locally for
the demo (no API key in this environment); the demo's fidelity result
is the context-preservation check below, and the reports say so.

Probe file format (JSON):
    {"probes": [
        {"id": "P-01", "question": "...",
         "expected_fact": "49900",
         "fact_kind": "number|decision|path|text"}
    ]}

Usage:
    python3 fidelity_probe.py --probes probes.json \
        --original demo-conversation-broken.jsonl \
        --pruned demo-conversation-fixed.jsonl [--json]

Exit codes: 0 all probes PASS, 1 at least one probe FAIL (the prune
must be reverted), 2 usage error / unreadable input.
"""

import argparse
import json
import sys


def transcript_text(path):
    parts = []
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            msg = json.loads(line)
            parts.append(msg.get("content", ""))
    return "\n".join(parts)


def run_probes(probes_path, original_path, pruned_path):
    with open(probes_path, "r", encoding="utf-8") as fh:
        probes_doc = json.load(fh)
    probes = probes_doc["probes"]
    original = transcript_text(original_path)
    pruned = transcript_text(pruned_path)
    results = []
    for probe in probes:
        fact = probe["expected_fact"]
        in_original = fact in original
        in_pruned = fact in pruned
        if not in_original:
            status = "FAIL"
            detail = ("expected fact %r is not in the ORIGINAL context — "
                      "the probe is broken, not the prune" % fact)
        elif in_pruned:
            status = "PASS"
            detail = "fact %r present before and after the prune" % fact
        else:
            status = "FAIL"
            detail = ("fact %r present in the original but MISSING after "
                      "the prune — REVERT the prune" % fact)
        results.append({
            "id": probe["id"],
            "question": probe["question"],
            "expected_fact": fact,
            "fact_kind": probe.get("fact_kind", "text"),
            "in_original": in_original,
            "in_pruned": in_pruned,
            "result": status,
            "detail": detail,
        })
    passed = sum(1 for r in results if r["result"] == "PASS")
    return {
        "method": "context-preservation check (fact string present in "
                  "transcript text). NOT a live-LLM answer comparison — "
                  "see references/measurement.md for the live variant.",
        "probes_run": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "overall": "PASS" if passed == len(results) else "FAIL",
        "results": results,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run fidelity probes on original vs pruned context.")
    parser.add_argument("--probes", required=True)
    parser.add_argument("--original", required=True)
    parser.add_argument("--pruned", required=True)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    try:
        report = run_probes(args.probes, args.original, args.pruned)
    except (OSError, ValueError, KeyError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print("Fidelity check: %s (%d/%d probes PASS)" % (
            report["overall"], report["passed"], report["probes_run"]))
        print("Method: %s" % report["method"])
        for r in report["results"]:
            print("- %s [%s]: %s" % (r["id"], r["result"], r["detail"]))
        if report["overall"] == "FAIL":
            print("ACTION: revert the prune — a prune that loses facts is a failed prune.")
    return 0 if report["overall"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
