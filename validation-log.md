# Validation log — live-context-optimizer skill

Build date: 30 Nov 2026. Environment: Python 3.12.3, tiktoken 0.14.0
(installed for this build with `pip install --break-system-packages
tiktoken`; the scripts fall back to a labelled chars/4 estimate when
tiktoken is absent — they never silently fake a measurement).

## What was run (all commands executed, not claimed)

1. `python3 -m py_compile` on all 5 Python files
   (`scripts/token_counter.py`, `scripts/context_analyzer.py`,
   `scripts/fidelity_probe.py`, `examples/generate-demo.py`,
   `examples/run-demo.py`) — **0 errors**.
2. `python3 scripts/token_counter.py --model gpt-5 --text "Hello world,
   this is a test."` — **8 tokens, MEASURED** (tiktoken `o200k_base`).
3. `python3 scripts/token_counter.py --model claude-sonnet-5.5` (same
   text) — **7 tokens, ESTIMATED** (chars/4) + stderr warning + the
   `POST /v1/messages/count_tokens` endpoint named. The script refuses
   to present a tiktoken count as a Claude measurement.
4. `python3 examples/run-demo.py` (full harness: regenerate fixture →
   audit broken → rule-based prune → audit fixed → fidelity probes →
   write reports + `demo-results.json`) — **exit 0, fidelity PASS**.

## Real numbers (model GPT-5, tiktoken o200k_base, price snapshot 2026-11-30)

| | Tokens (measured) | Cost (list prices) | Verdict |
|---|---|---|---|
| Before (broken, 32 messages) | 13,989 (input 11,921, output 2,068) | $0.035581 | NO-GO |
| After (pruned, 32 messages) | 1,549 (input 825, output 634) | $0.007371 | CONDITIONAL GO |
| Change on THIS transcript | −12,530 tokens (−89.6%) | −$0.028210 | — |

Per layer, before → after: system_prompt 198 → 198 (untouched, by
rule P-01); tool_definitions 220 → 220 (untouched); history 105 → 105
(short user messages kept verbatim); tool_result 11,398 → 302
(81.5% of all tokens before — three identical 150-row results);
output 2,068 → 634.

Fidelity: **6/6 probes PASS** (context-preservation check):
`49900`, `app/Http/Controllers/StripeWebhookController.php`,
`integer cents`, `invoices-2026-11.csv`, `120000`, `25`.

Analyzer checks verified live on the demo:
- Broken: repeated tool call flagged (run_query x3) + cache hygiene
  flagged (timestamp x1, UUID x1 in the system prompt) → NO-GO.
- Fixed: no repeated tool call (loop detector ignores already-pruned
  digests) + hygiene still flagged → CONDITIONAL GO.
- Guard check verified: `--budget-tokens 10000 --budget-usd 0.02` on
  the broken transcript → NO-GO with both breaches listed
  (13,989 > 10,000; $0.035581 > $0.020000); on the fixed transcript →
  CONDITIONAL GO (within budget, hygiene open).
- Claude path verified: `--model claude-sonnet-5.5` returns method
  `estimated`, 9,121 tokens (chars/4), verdict CONDITIONAL GO
  ("token counts are estimated, not measured").

## Reading the numbers honestly

- The −89.6% / −$0.028210 is a property of a **deliberately bloated
  demo** (three identical 150-row tool results are 81.5% of all
  tokens). It is not what any other workload will get, and every place
  that quotes it also states its conditions (demo transcript, GPT-5,
  snapshot 2026-11-30, rule-based prune, n=1 deterministic run).
- The recurring figure is the **input** reduction: 11,921 → 825
  (−11,096, −93.1%), i.e. **$0.013870 per future turn** at the input
  rate — on every future turn the history is re-sent as input. The
  $0.028210 total prices the whole transcript as one request (past
  assistant turns at the output rate); output already generated is
  sunk and cannot be un-billed.
- Small honest non-result found while building: summarizing short user
  messages (≤150 chars) costs more tokens than it saves — the summary
  wrapper alone outweighed the message (history layer grew 105 → 256
  in the first harness run). The pruner now keeps short user messages
  verbatim; the rule is recorded in `references/measurement.md` (P-03).

## Not validated locally

- **Live-LLM fidelity check** — needs a model API key; not run. The
  demo's fidelity result is the offline context-preservation check
  (fact strings present in transcript text). It proves facts survived
  the prune; it does not prove a model would answer the same way.
- **Claude/Gemini measured counts** — no API key. The scripts return
  labelled chars/4 estimates and name the free count endpoints
  (`POST /v1/messages/count_tokens`, Gemini `countTokens`).
- **Cache hit rates on any provider** — no live provider calls. The
  −90% cache-read rate is a tariff fact; real hit rates are reported
  from the research, not measured here.
- **Live prices after 30 Nov 2026** — prices are the 2026-11-30
  snapshot from the research report §2.1. Gemini 4 Carbon's $2→$4 /
  $10→$20 change takes effect 1 Dec 2026 and is recorded in
  `scripts/prices.json`, not verified live.
- **Real billed savings** — all costs are list-price estimates from
  counted tokens, not invoices. No real project was run through the
  skill; the demo transcript is synthetic (all content invented by
  `examples/generate-demo.py`).

## Corrections to the research report found while building

1. **Internal inconsistency (§2.1 vs §2.7): the report lists GPT-5 as
   "Deprecated" while citing cache-write rules for "GPT-5.6+" in the
   same section.** The skill keeps both statements as written and
   attributes them (see `references/token-mechanics.md` and the note
   in `scripts/prices.json`); it does not resolve which GPT-5.x
   generation is current. Do not quote "GPT-5 deprecated" as a
   standalone fact without the GPT-5.6+ caveat.
2. **Internal inconsistency (§2.1 vs §2.7): "Claude 4.7+ tokenizer
   produces ~30% more tokens" is stated alongside a price table of
   5.5 models.** The 30% figure is not verified for the 5.5 models and
   the skill labels it as such in `references/measurement.md`. Do not
   apply the 30% to Sonnet/Opus/Haiku 5.5 counts.
3. **GPT-6.2 Sol has no context window in the report (§2.1 gives
   prices only).** `scripts/prices.json` records its context window
   as null with a note, rather than inventing one. The skill never
   prices a GPT-6.2 Sol context-window check.
4. **Prices were NOT re-verified against live provider pages in this
   build.** They are taken as the 2026-11-30 snapshot from the report
   (§2.1, "read from official provider pricing pages on 2026-11-30")
   and labelled snapshot/list prices everywhere. A live re-check is
   mandatory at submit time (report §8.10: the category moves fast;
   re-check the name `live-context-optimizer` too — fallback
   `session-context-optimizer`).
5. **Report §8.7 items (Xiao et al., Kang et al., NoLiMa, Gartner
   5–30x, Anthropic 4x/15x) remain unverified** — the skill cites Xiao
   and Kang only as **[anecdotal]** (secondary summary, primary papers
   not opened) and does not cite the others as fact at all.
