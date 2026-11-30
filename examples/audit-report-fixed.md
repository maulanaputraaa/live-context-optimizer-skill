# Audit report — demo conversation (pruned)

- Transcript: `demo-conversation-fixed.jsonl`
- Model: gpt-5 (OpenAI)
- Price snapshot date: 2026-11-30 — list prices, not live rates
- Counting method: MEASURED
- Messages: 32 | Total tokens: 1459 (input 825, output 634)
- Cost (list prices, snapshot 2026-11-30): $0.007371 (input $0.001031, output $0.006340)

| Layer | Tokens | Share | Cost (USD) |
|---|---|---|---|
| system_prompt | 198 | 13.6% | $0.000247 |
| tool_definitions | 220 | 15.1% | $0.000275 |
| history | 105 | 7.2% | $0.000131 |
| tool_result | 302 | 20.7% | $0.000378 |
| output | 634 | 43.5% | $0.006340 |

Top leaks:
- output: 634 tokens (43.5%)
- tool_result: 302 tokens (20.7%)
- tool_definitions: 220 tokens (15.1%)

Cache-prefix hygiene problems:
- timestamp x1, e.g. `2026-11-30T10:00:00`
- uuid x1, e.g. `9f2c4a1e-77b1-4a3d-9c2e-1a2b3c4d5e6f`

## Before / after (this transcript, gpt-5, snapshot 2026-11-30)

| | Tokens (measured) | Cost (USD) |
|---|---|---|
| Before | 13989 | $0.035581 |
| After | 1459 | $0.007371 |
| Change | 12530 tokens | $0.028210 |

Change stated with its conditions: measured on the demo transcript, model gpt-5, snapshot 2026-11-30, rule-based prune, n=1 deterministic run. No savings are guaranteed.

Reading the numbers honestly: input tokens fell 11921 → 825 (-11096, -93.1%). That is the recurring figure — on every future turn the history is re-sent as input, so the saving per future turn is $0.013870 at the input rate. The $0.028210 total above also counts past assistant turns at the output rate; output already generated is sunk and cannot be un-billed.

## Prunes applied

- turn 1 user: kept verbatim (30 chars, too short to summarize)
- turn 1 assistant: 54 chars -> summary (44 chars)
- turn 1 tool list_files: 3607 chars -> digest (165 chars)
- turn 2 user: kept verbatim (23 chars, too short to summarize)
- turn 2 assistant: 54 chars -> summary (44 chars)
- turn 2 tool read_file: 4639 chars -> digest (164 chars)
- turn 3 user: kept verbatim (51 chars, too short to summarize)
- turn 3 assistant: 41 chars -> summary (44 chars)
- turn 3 tool run_query: 5417 chars -> digest (164 chars)
- turn 4 user: kept verbatim (37 chars, too short to summarize)
- turn 4 assistant: 30 chars -> summary (44 chars)
- turn 4 tool run_query: 5417 chars -> digest (164 chars)
- turn 5 user: kept verbatim (31 chars, too short to summarize)
- turn 5 assistant: 37 chars -> summary (44 chars)
- turn 5 tool run_query: 5417 chars -> digest (164 chars)
- turn 6 user: kept verbatim (28 chars, too short to summarize)
- turn 6 assistant: 8729 chars -> summary (1627 chars)
- turn 7 user: kept verbatim (47 chars, too short to summarize)
- turn 7 assistant: 357 chars -> summary (373 chars)

## Decision block

```
Overall: CONDITIONAL GO
Measured before: 13989 tokens / $0.035581
Measured after: 1459 tokens / $0.007371
Fidelity check: PASS (6/6 probes PASS, context-preservation check)
Unresolved blockers: cache-prefix hygiene: 2 dynamic pattern(s) in the prefix
Required checks not verified: live-LLM fidelity check (no API key in this environment)
Approved exceptions: none
```

No savings are guaranteed. Any change figure above is measured on this workload, this model, this provider, on this date, with the method stated — it is not a promise for any other workload.
