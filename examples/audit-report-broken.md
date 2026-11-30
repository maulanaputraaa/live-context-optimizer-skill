# Audit report — demo conversation (broken)

- Transcript: `demo-conversation-broken.jsonl`
- Model: gpt-5 (OpenAI)
- Price snapshot date: 2026-11-30 — list prices, not live rates
- Counting method: MEASURED
- Messages: 32 | Total tokens: 13989 (input 11921, output 2068)
- Cost (list prices, snapshot 2026-11-30): $0.035581 (input $0.014901, output $0.020680)

| Layer | Tokens | Share | Cost (USD) |
|---|---|---|---|
| system_prompt | 198 | 1.4% | $0.000247 |
| tool_definitions | 220 | 1.6% | $0.000275 |
| history | 105 | 0.8% | $0.000131 |
| tool_result | 11398 | 81.5% | $0.014248 |
| output | 2068 | 14.8% | $0.020680 |

Top leaks:
- tool_result: 11398 tokens (81.5%)
- output: 2068 tokens (14.8%)
- tool_definitions: 220 tokens (1.6%)

Cache-prefix hygiene problems:
- timestamp x1, e.g. `2026-11-30T10:00:00`
- uuid x1, e.g. `9f2c4a1e-77b1-4a3d-9c2e-1a2b3c4d5e6f`

Repeated tool calls (loop risk):
- run_query x3: Query OK, 150 rows shown of 120000 total. id,number,total_cents,status,created_at 1001,INV-1001,1000,paid,2026-11-01 100

## Decision block

```
Overall: NO-GO
Measured before: 13989 tokens / $0.035581
Measured after: n/a (T-audit only)
Fidelity check: see demo-results.json (T-prune only)
Unresolved blockers: repeated identical tool call (3 repeats)
Required checks not verified: live-LLM fidelity check; Claude/Gemini count endpoints
Approved exceptions: none
```

No savings are guaranteed. Any change figure above is measured on this workload, this model, this provider, on this date, with the method stated — it is not a promise for any other workload.
