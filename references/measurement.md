# Measurement — how to count, price, prune, and prove it

## Counting tokens

| Model family | Measured method | Never do this |
|---|---|---|
| OpenAI (GPT-5, GPT-4o) | **tiktoken** offline, `o200k_base` — exact for text | — |
| Claude | Free `POST /v1/messages/count_tokens` endpoint | **Do NOT use tiktoken for Claude.** Independent study: median undercount 14% — 9% prose, 16% Python, 27% JSON, worst 38% — causing 37 of 418 requests to fail the limit. |
| Gemini | Free `countTokens` endpoint (3,000 req/min) | — |
| Any model, no tokenizer available | chars / 4, labelled **estimated** | Present chars/4 as a measurement. It is a rough estimate. |

Ground truth is always the `usage` field in the API response.
`scripts/token_counter.py` implements exactly this table: OpenAI
counts come back `method: measured`; Claude/Gemini counts come back
`method: estimated` with the endpoint named. A report number without
a method + date is "estimated" and labelled as such.

Claude 4.7+ tokenizer note: the report states it produces ~30% more
tokens for the same text (official pricing page) — the model
generations in that sentence (4.7) do not match the 5.5 models in the
price table; treat the 30% figure as unverified for 5.5 models.
See `validation-log.md`.

## Pricing a transcript

1. Count per layer with the method above (`scripts/context_analyzer.py`).
2. Price input tokens at the model's input rate, output tokens
   (assistant messages) at the output rate, from `scripts/prices.json`.
3. Write the **snapshot date** next to every cost. Prices in this skill
   are the **2026-11-30 snapshot** from the research report §2.1 —
   list prices, not live rates. The user overrides them with current
   rates when they have them.
4. Cache-read pricing applies only to the cached prefix, and only with
   a stated hit-rate assumption (`--cache-hit-rate`). Output is never
   discounted by caching.

## Before/after method (T-prune)

- Same transcript, same model, same price snapshot for before and
  after. Report run-to-run variance where a live model is involved.
- n≥3 runs for any live-model measurement. The demo harness is
  deterministic (rule-based prune, no model call), so its numbers are
  exact for that transcript — and they are numbers **for that
  transcript only**, not a general saving.
- Never report a single run as "the" number when a model call is in
  the loop.

## The fidelity check

A prune that loses facts is a failed prune. Two levels:

1. **Context-preservation check (runs offline, in this skill).**
   `scripts/fidelity_probe.py` checks that every probe fact (a number,
   a decision, a file path — verbatim) present in the original context
   is still present in the pruned context. The demo's fidelity result
   is this check. It proves facts survived the prune; it does not
   prove a model would answer the same way.
2. **Live-LLM check (stronger, needs an API key — not run locally).**
   Ask the same probe questions to the model with the original context
   and with the pruned context, and compare the answers fact by fact
   (numbers, decisions, file paths verbatim). If any answer changes,
   revert the prune and report it. Record model, date, and n runs.
   Never claim the live check was run when only level 1 was.

Probe design: 4–8 questions, each with ONE expected fact string.
Facts must be the kind that matters if lost: amounts, decisions, file
paths, ids, dates. "The summary mentions invoices" is not a probe;
"`49900` cents" is.

## Prune procedure (T-prune, rule-based)

1. **Never touch the stable prefix.** System prompt + tool definitions
   stay byte-identical, or the cache hit rate dies with the prune
   (CompactionBench: sync compaction dropped cache hits 57.8%).
2. **Keep the last 5 turns verbatim** (Lodha et al. C3/C4: last-5 +
   summary). Default window is 5; the user may set another number,
   recorded in the report.
3. **Summarize older turns, do not delete them silently.** Each older
   turn becomes a summary that keeps, verbatim: decisions, numbers,
   file paths, ids. Everything else compresses to one line. Short user
   messages (≤150 chars) are kept verbatim — summarizing them costs
   more tokens than it saves (the demo harness found this: the summary
   wrapper alone outweighed the message).
4. **Tool results older than the window:** replace the payload with a
   one-line digest (tool name, original size, kept conclusion). A tool
   result whose conclusion fed a decision keeps that conclusion
   verbatim.
5. **List every prune.** The report names each dropped/summarized
   block. Destructive prunes (delete with no summary) need explicit
   user approval.
6. **Run the fidelity check.** FAIL → revert the prune, report it.
   Never ship a prune that fails fidelity.

## Guard procedure (T-guard)

- Budgets are hard stops: per-task/per-session token and cost caps.
  When a cap is hit the run stops (or hands to a human with the exact
  step count and cost so far). A budget the model can talk its way
  past is not a guard.
- Loop guard: max steps (default 25, configurable) + repeated
  identical tool call (same name + same arguments, 3+ times) = BLOCK.
  `scripts/context_analyzer.py` flags repeats ≥3.
- Cache hygiene: dynamic values (timestamps, UUIDs, request ids)
  before the cache breakpoint = cache miss. Static first, dynamic
  last. The analyzer flags timestamp/UUID/request-id patterns in the
  system prompt + tool definitions.
- Routing: same task priced on 2–3 providers/models from the snapshot
  table, with the quality trade-off stated (LangChain Switchyard:
  −74% cost, −6 points accuracy; Pygg: −88% per solved task, n=12,
  pass-rate intervals overlap). Never "free" — routing saves price
  per token, not token count, and the router/judge cost counts too.
