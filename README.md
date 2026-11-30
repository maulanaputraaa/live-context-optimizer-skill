# live-context-optimizer

An AI agent skill for finding where a conversation's tokens actually go
— and pruning the live conversation without losing facts. Three modes
in one skill:

1. **T-audit** — count tokens with a real tokenizer (tiktoken for
   OpenAI-family; provider count endpoints for Claude/Gemini — never
   tiktoken for Claude), attribute them per layer (system prompt, tool
   definitions, history, tool results, output), price them at list
   rates with a snapshot date, and rank the top 3 leaks with the number
   behind each.
2. **T-prune** — selectively summarize/prune old turns and bloated tool
   output (last-5 + summary, per Lodha et al.), keep decisions/numbers/
   facts verbatim, then **prove** it with a fidelity check: the same
   probe questions must return the same facts before/after, or the
   prune is reverted.
3. **T-guard** — per-task/per-session token and cost budgets as hard
   stops, a loop guard (max steps + repeated identical tool call =
   BLOCK), cache-prefix hygiene, and cross-provider routing from real
   list prices with the quality trade-off stated.

Hard rule for every mode: **no fix ships without measured before/after
numbers.** Unmeasured = "Not Verified", never "Passed". A prune that
loses facts is a failed prune.

## Pricing — freemium

- **Lite (free):** the audit — `scripts/token_counter.py` and
  `scripts/context_analyzer.py`, the audit template, and the pricing /
  mechanics references. Measure where your tokens go, free.
- **Full ($7 one-time):** everything in Lite, plus T-prune
  (`examples/run-demo.py` harness + fidelity probe runner
  `scripts/fidelity_probe.py`), T-guard (budget/loop-guard config +
  cache-hygiene audit + routing tables), the pruning-evidence and
  competitor references, and the worked broken/fixed demo with real
  measured numbers.

$7 is the cluster's modal point for token/cost skills on Agensi (AI
Prompt Auditor $7, AI Cost Optimizer $7, Token Saver $6.99) and matches
the author's skill #3 at the same price.

**No savings are guaranteed.** The demo's change figure below was
measured on one synthetic transcript, one model, one provider, on
30 Nov 2026, with the method stated. It is not a promise for any other
workload. Any "% saved" this skill reports is always written with its
full conditions (workload + model + provider + date + n runs) — never
as a bare claim.

## What was validated (30 Nov 2026)

Validated on this machine — Python 3.12.3, tiktoken 0.14.0
(`o200k_base`), model GPT-5, price snapshot 2026-11-30:

- **Demo harness** (`examples/run-demo.py`, deterministic rule-based
  prune, n=1 run): broken transcript **13,989 tokens** (input 11,921,
  output 2,068), **$0.035581**, verdict **NO-GO** (the same database
  query run 3 times, each re-sending an identical 150-row result);
  pruned transcript **1,459 tokens** (input 825, output 634),
  **$0.007371**, verdict **CONDITIONAL GO** (cache-prefix hygiene still
  open — the prune does not fix the timestamp/UUID in the system
  prompt; that is T-guard work). Change on **this transcript**:
  **−12,530 tokens (−89.6%), −$0.028210.**
- **Reading the numbers honestly:** input tokens fell 11,921 → 825
  (−11,096, −93.1%). That is the recurring figure — on every future
  turn the history is re-sent as input, so the saving per future turn
  is **$0.013870** at the input rate. The $0.028210 total also counts
  past assistant turns at the output rate; output already generated is
  sunk and cannot be un-billed. The −89.6% is a property of a
  deliberately bloated demo (three identical 150-row tool results =
  81.5% of all tokens); it is not what any other workload will get.
  Per layer: tool_result 11,398 → 302 tokens; output 2,068 → 634;
  system_prompt + tool_definitions untouched (198 + 220 tokens).
- **Fidelity: 6/6 probes PASS** (context-preservation check:
  `49900`, `app/Http/Controllers/StripeWebhookController.php`,
  `integer cents`, `invoices-2026-11.csv`, `120000`, `25` — all present
  before and after the prune).
- **Token counter:** `token_counter.py` verified — GPT-5 "Hello world,
  this is a test." = 8 tokens MEASURED (tiktoken); the same text for
  Claude Sonnet 5.5 returns 7 tokens labelled ESTIMATED with the
  `count_tokens` endpoint named and a stderr warning. It refuses to
  present a tiktoken count as a Claude measurement.
- **Analyzer checks fire correctly:** the broken transcript flags the
  repeated tool call (run_query x3) and two cache-hygiene problems
  (timestamp + UUID in the system prompt); the pruned transcript flags
  neither repeat and keeps the hygiene finding (correct — pruning does
  not fix the prefix). The analyzer's loop detector ignores
  already-pruned digests, so a repeated digest is not misread as a loop.
- **Small honest non-result found while building:** summarizing short
  user messages (≤150 chars) costs more tokens than it saves — the
  summary wrapper alone outweighed the message. The pruner now keeps
  short user messages verbatim; the rule is in `references/measurement.md`
  (P-03).

## What was NOT validated locally

- **Live-LLM fidelity check** — needs a model API key; not run. The
  demo's fidelity result is the offline context-preservation check
  (fact strings present in the transcript text). It proves facts
  survived the prune; it does not prove a model would answer the same
  way. The live variant is documented in `references/measurement.md`.
- **Claude/Gemini measured counts** — no API key in this environment.
  The scripts return chars/4 estimates for those models, labelled
  ESTIMATED, and name the free count endpoint. Never quote those
  numbers as measurements.
- **Cache hit rates on any provider** — no live provider calls were
  made. The −90% cache-read rate is a tariff fact; real hit rates
  (7% vs 84% by prompt placement) are reported from the research, not
  measured here.
- **Live prices after 30 Nov 2026** — prices are the 2026-11-30
  snapshot from the research report §2.1. Gemini 4 Carbon's $2→$4 /
  $10→$20 change takes effect 1 Dec 2026 (the day after the snapshot)
  and is recorded in `scripts/prices.json`, not verified live.
- **Real billed savings** — all costs are list-price estimates from
  counted tokens, not invoices. No real project was run through the
  skill; the demo transcript is synthetic (all content invented).

## Layout

```
live-context-optimizer-skill/
  README.md                     # this file
  SKILL.md                      # the skill (three modes, rules A-01..A-08, P-01..P-07, G-01..G-06)
  LICENSE                       # MIT
  validation-log.md             # what was run, real numbers, what was not validated, corrections
  references/
    token-mechanics.md          # pricing tables, context windows, caching, thinking tokens, tool/file costs
    pruning-evidence.md         # Lodha, CompactionBench/APEC, Context Rot, Liu et al., with limits
    measurement.md              # how to count, price, prune, and run the fidelity check
    comparison.md               # competitor comparison (what this skill adds)
    resources.md                # official docs, papers, tools
  scripts/
    prices.json                 # price snapshot 2026-11-30 (list prices, not live rates)
    token_counter.py            # real tokenizer when one exists; honest estimate otherwise
    context_analyzer.py         # per-layer attribution + cost + loop/cache checks
    fidelity_probe.py           # fact-preservation check on original vs pruned context
  examples/
    demo-conversation-broken.jsonl   # deliberately bloated demo session (fails the audit)
    demo-conversation-fixed.jsonl    # pruned demo session (harness output)
    generate-demo.py            # deterministic demo generator (all demo content is invented)
    run-demo.py                 # audit -> prune -> audit -> fidelity -> reports
    fidelity-probes.json        # 6 probes, one expected fact each
    audit-report-broken.md      # NO-GO, real harness output
    audit-report-fixed.md       # CONDITIONAL GO, real harness output
    demo-results.json           # raw before/after numbers (machine-readable)
  templates/
    token-audit-report.md       # audit report template (layer table + decision block)
  evals/
    evals.json                  # behavioural evals (real counts, fidelity, no bare % claim, verdicts)
```

## How to use

1. Read `SKILL.md` — it is the whole skill. The references are detail,
   not required reading.
2. Count tokens in anything:
   `python3 scripts/token_counter.py --model gpt-5 --file transcript.txt`
   (use `--model claude-sonnet-5.5` to see the honest-estimate path).
3. Audit a transcript (JSONL, one message per line):
   `python3 scripts/context_analyzer.py --file session.jsonl --model gpt-5`
   Add `--budget-tokens 20000 --budget-usd 0.05` for a guard verdict,
   `--cache-hit-rate 0.8` to price a cache assumption (stated in the report).
4. Run the demo end to end: `python3 examples/run-demo.py`
   (regenerates the broken fixture, audits, prunes, re-audits, runs the
   fidelity probes, writes the reports + `demo-results.json`).
   Exit 0 = fidelity PASS; exit 1 = fidelity FAIL (revert the prune).
5. Copy `templates/token-audit-report.md` for every audit/prune/guard run.

## Status labels used throughout

- **[verified]** — read in a named source, or run on this machine (stated where).
- **[anecdotal]** — a single author's claim or a secondary summary; primary source not opened.
- **[not proven]** — a popular claim with no public methodology; do not quote as fact.
- **[vendor]** — the vendor's own claim, not independently verified.

## Related skills by the same author

- `ship-safe-gate` — pre-launch GO/NO-GO gate (secrets, auth, Stripe webhooks, backups, rollback).
- `safe-migration-slow-query-fixer` — migration safety gate + N+1/slow-query fixer with measured before/after.
- `framework-test-generator` — test generator with mutation-score gates ($7).
