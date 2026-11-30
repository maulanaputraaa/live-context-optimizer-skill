# Token audit report

Copy this template for every T-audit / T-prune / T-guard run. Fill every
number from `scripts/context_analyzer.py` output — never from memory,
never from a chars/4 estimate presented as a measurement.

## Scope

- Transcript / session: <file or session id — content is never pasted here>
- Model: <model> (provider: <provider>)
- Price snapshot date: <date, e.g. 2026-11-30> — list prices, not live rates
- Counting method: measured (tiktoken o200k_base / provider count endpoint) / estimated (chars/4)
- Date of audit: <date>
- Mode: T-audit / T-prune / T-guard

## Audit table

| Layer | Tokens (measured) | Cost (list price, snapshot date) | Share | Top leak |
|---|---|---|---|---|
| system_prompt | | | | |
| tool_definitions | | | | |
| history | | | | |
| tool_result | | | | |
| output | | | | |
| **Total** | | | 100% | |

Top 3 leaks (ranked by tokens, with the number behind each):

1. <layer> — <tokens> tokens (<share>%): <what is in it, in one line>
2. <layer> — <tokens> tokens (<share>%): <what is in it, in one line>
3. <layer> — <tokens> tokens (<share>%): <what is in it, in one line>

## Cache hygiene

- Dynamic values in the stable prefix: <none / list: timestamp xN, UUID xN, request-id xN>
- Fix: <move dynamic values after the breakpoint / out of the prefix>

## Loop / budget guard (T-guard)

- Max steps: <n> — steps used so far: <n>
- Repeated identical tool call: <none / tool name xN — BLOCK if ≥3>
- Token budget: <n> — used: <n> — status: within / BREACHED
- Cost budget: $<n> — used: $<n> — status: within / BREACHED

## T-prune — before / after (only for T-prune runs)

| | Tokens (measured) | Cost (list price, snapshot date) |
|---|---|---|
| Before | | |
| After | | |
| Change | <tokens and $ — with the workload + model + provider + date attached; never a bare %> | |

Prunes applied (one line each — every dropped/summarized block is listed):

- <turn/tool result — what was kept verbatim (decisions, numbers, paths)>
- <turn/tool result — what was kept verbatim>

Fidelity check: PASS / FAIL (probe questions + results — attach
`scripts/fidelity_probe.py` output; method: context-preservation
check / live-LLM check, model + date + n runs if live).

If fidelity FAIL: the prune is REVERTED. Do not report the after-numbers
as a saving.

## Decision block

```
Overall: GO / CONDITIONAL GO / NO-GO
Measured before: ___ tokens / $___  |  Measured after: ___ tokens / $___
Fidelity check: PASS / FAIL (probe questions + results)
Unresolved blockers: <list>
Required checks not verified: <list>
Approved exceptions (scope / rationale / approver / expiry): <list>
```

GO means every check passed with evidence and no exception is open.
CONDITIONAL GO means no check failed, and every REVIEW and Not Verified
item has a named owner, a scope limit, a deadline, and (for Not
Verified BLOCK checks) an approved exception. NO-GO means any BLOCK
failed, or a Not Verified BLOCK check has no approved exception.

## Honesty footer (keep this on every report)

No savings are guaranteed. Any change figure above is measured on
this workload, this model, this provider, on this date, with the
method stated — it is not a promise for any other workload.
