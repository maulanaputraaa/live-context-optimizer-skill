---
name: live-context-optimizer
description: Measure where an AI conversation's tokens actually go (real tokenizer, per-layer attribution, list-price cost), prune/summarize the live conversation with a fidelity check that proves no fact was lost, and enforce token/cost budgets, loop guards, cache hygiene, and cross-provider routing from real list prices. Use when tokens run out too fast, when a session's context keeps growing, or for a GO/NO-GO verdict on a conversation's token health with measured before/after numbers.
---

# live-context-optimizer

## Overview

This skill does one job, in three modes, with measured evidence: it
shows you, in measured numbers, where your tokens go — and it prunes
the live conversation with a fidelity check, so you can see the saving
on your own workload instead of trusting a percentage on a sales page.

**No savings are guaranteed.** Any change figure this skill reports is
measured on one workload, one model, one provider, on one date, with
the method stated. It is never a promise for any other workload.

Three modes. Run only the mode the user asked for:

1. **T-audit (default)** — measure where tokens go on a real
   conversation/session: count tokens with a real tokenizer (tiktoken
   for OpenAI-family; provider count endpoints for Claude/Gemini —
   never tiktoken for Claude), attribute by layer (system prompt, tool
   definitions, history turns, tool results, output, thinking), price
   it at the provider's list rates (snapshot date recorded; never
   claimed as live rates), and rank the top 3 leaks with the number
   behind each. Output: audit report with before-numbers only.
2. **T-prune** — optimize the live conversation: selectively
   summarize/prune old turns and bloated tool output (last-N + summary,
   per Lodha et al.), keep decisions/numbers/facts verbatim, then
   **prove** it with a fidelity check: the same questions/tasks answered
   from the pruned context vs the original must match (or the prune is
   reverted). Report measured tokens before/after + cost before/after +
   fidelity result. Never silently drop content — every prune is listed,
   and destructive prunes need approval.
3. **T-guard** — budget + cache-hygiene + routing: per-task/per-session
   token and cost budgets with a hard stop (loop guard: max steps,
   repeated identical tool call = BLOCK), cache-prefix hygiene audit
   (dynamic values before the breakpoint = cache miss; stable prefix
   first), and a routing table from real list prices (same task priced
   on 2–3 providers/models, with the quality trade-off stated, never
   "free"). Output: guard config + budget report.

Verdict system (same as Hermes's ship-safe-gate and
safe-migration-slow-query-fixer skills): per check PASS / REVIEW /
BLOCK / Not Verified; overall GO / CONDITIONAL GO / NO-GO.

## Hard rules

- **Measure, never estimate, for any number in a report.** Token counts
  come from a real tokenizer or a provider count endpoint; costs come
  from the provider's list prices with a snapshot date. A number without
  a method + date is "estimated" and labelled as such. Never present a
  heuristic (~4 chars/token) as a measurement.
- **No savings percentage without its conditions.** Any "% saved" is
  written as "measured on [workload + model + provider + date], n=__
  runs" — never as a bare claim, never on the listing page as a promise.
  The listing and README carry "No savings are guaranteed."
- **Fidelity first: a prune that loses facts is a failed prune.**
  Before/after, the same probe questions must return the same facts
  (numbers, decisions, file paths verbatim). If fidelity fails, revert
  the prune and report it.
- **Untested = "Not Verified", never "Passed".** A check you cannot run
  (no tokenizer, no provider endpoint, no session log) is Not Verified.
  For a BLOCK rule, Not Verified caps the verdict at CONDITIONAL GO —
  and only with a written exception (scope / rationale / approver /
  expiry). Without one it is NO-GO.
- **Never claim provider features as the skill's own.** Prompt caching,
  auto-compaction, `/compact` are the provider's/harness's — the skill
  measures and configures them, it does not pretend to be them. If the
  host already does something natively (e.g. OpenCode 1.19+ defers MCP
  definitions), say so and verify instead of installing a workaround.
- **Never print a secret or a prompt verbatim in a report.** Reports
  carry counts, names and ids — never prompt text, tool output, or
  credentials. Token counts are not secrets; conversation content is.
- **One fix at a time, smallest first.** Each optimization carries its
  own before/after numbers and its own fidelity check. Never rewrite
  the whole context because one leak was found.
- **Budgets are hard stops, not advice.** A loop guard that fires must
  stop the run (or hand it to a human with the exact step count and
  cost so far). A budget the model can talk its way past is not a guard.
- **Never use tiktoken for Claude.** There is no official local
  tokenizer for Claude; a tiktoken count undercounts by a median 14%
  (9% prose, 16% Python, 27% JSON, worst 38%). Use the free
  `POST /v1/messages/count_tokens` endpoint. `scripts/token_counter.py`
  refuses to report a tiktoken count as a measurement for Claude.

## When to Use

- The user says tokens / quota run out too fast, or asks where the
  tokens went.
- A session's context keeps growing and answers get slower or worse.
- The user asks for a token audit, a cost breakdown, or a GO/NO-GO
  verdict on a conversation's token health.
- The user asks to prune, compact, or summarize a running conversation
  without losing facts.
- The user asks for a token/cost budget, a loop guard, cache hygiene,
  or which model/provider is cheapest for a task.

## Before you start

1. **Get the transcript.** A conversation/session log in JSONL (one
   message per line: `role`, `layer`, `content`; see
   `scripts/context_analyzer.py` for the format). No transcript, no
   audit — that is Not Verified, not an estimate from memory.
2. **Confirm the model + provider.** Tokenizer, prices, cache rules,
   and context window all differ per provider. Record both in the
   report header.
3. **Record the price snapshot date.** Prices in this skill are the
   **2026-11-30 snapshot** (`scripts/prices.json`). They are list
   prices, not live rates. If the user has current rates, use those
   and record the new date.
4. **Get a baseline measurement before touching anything.** Run
   T-audit first. No baseline, no prune.

## Mode 1 — T-audit

Run `scripts/context_analyzer.py --file <transcript.jsonl> --model <model>`.

### The audit — checks A-01 → A-08

| ID | Check | Pass condition | Severity |
|---|---|---|---|
| A-01 | Token counts are measured | Counts from tiktoken (OpenAI-family) or a provider count endpoint (Claude/Gemini); method recorded per number | BLOCK if counts are chars/4 estimates presented as measurements |
| A-02 | Costs use a dated price snapshot | Every cost carries the snapshot date; no cost is presented as a live rate | REVIEW if the snapshot is older than 30 days |
| A-03 | Per-layer attribution complete | All five layers counted (system_prompt, tool_definitions, history, tool_result, output); no layer silently omitted | REVIEW if a layer is missing from the transcript |
| A-04 | Top 3 leaks ranked with numbers | Each leak names its layer + token count + share; no leak stated without its number | REVIEW |
| A-05 | Tool-result bloat identified | The largest tool results are named (tool name + tokens); repeats of the same result are flagged | REVIEW if a tool result over 2,000 tokens is unexamined |
| A-06 | Cache-prefix hygiene | No timestamp / UUID / request-id in the system prompt + tool definitions (the stable prefix) | REVIEW (BLOCK if the prefix changes every request and the session is cache-eligible) |
| A-07 | Loop / repeat detection | No identical tool call (same name + same arguments) 3+ times | BLOCK |
| A-08 | Budget status stated | Token + cost budget named (or "no budget set" recorded); breach = BLOCK | BLOCK if breached; REVIEW if no budget exists at all |

Output: one audit table per layer, then a decision block. Use
`templates/token-audit-report.md`.

## Mode 2 — T-prune

### The prune — rules P-01 → P-07

| ID | Rule | Pass condition | Severity |
|---|---|---|---|
| P-01 | Stable prefix untouched | System prompt + tool definitions byte-identical after the prune (or the cache saving dies with the prune — CompactionBench: sync compaction dropped cache hits 57.8%) | BLOCK |
| P-02 | Last-5 turns verbatim | The last 5 turns are kept whole; the window size is recorded (default 5, per Lodha et al. C3/C4) | BLOCK if a recent turn is summarized without a recorded reason |
| P-03 | Older turns summarized, not silently deleted | Each older turn becomes a summary keeping decisions, numbers, file paths, ids verbatim; short user messages (≤150 chars) kept verbatim — summarizing them costs more than it saves | REVIEW |
| P-04 | Tool results digested, conclusions kept | Tool results older than the window become a one-line digest (tool name, original size, kept conclusion); a conclusion that fed a decision is kept verbatim | BLOCK if a decision-feeding conclusion is dropped |
| P-05 | Every prune listed | The report names each dropped/summarized block | REVIEW |
| P-06 | Destructive prunes need approval | Delete-with-no-summary only with explicit user approval | BLOCK |
| P-07 | Fidelity check passes | Same probe questions return the same facts before/after (numbers, decisions, file paths verbatim); FAIL → revert the prune | BLOCK |

### Output contract — T-prune

```
Layer | Tokens (measured) | Cost (list price, snapshot date) | Share | Top leak
```

Decision block (use `templates/token-audit-report.md`):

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

**Reading the numbers honestly:** report the input-token change as the
recurring figure — on every future turn the history is re-sent as
input, so the saving per future turn is the input reduction priced at
the input rate. Output already generated is sunk and cannot be
un-billed; a before/after cost that prices the whole transcript as one
request (past assistant turns at the output rate) overstates the
recurring dollar saving. The demo reports state both figures and say
which is which.

## Mode 3 — T-guard

### The guard — rules G-01 → G-06

| ID | Rule | Pass condition | Severity |
|---|---|---|---|
| G-01 | Token budget is a hard stop | Per-task/per-session token cap set; breaching it stops the run (or hands to a human with exact step count + cost so far) | BLOCK if no cap, or if the cap can be talked past |
| G-02 | Cost budget is a hard stop | Per-task/per-session cost cap set at list prices, snapshot date recorded | BLOCK if no cap on a billed workload |
| G-03 | Loop guard: max steps | Max steps set (default 25, configurable, recorded); hitting it stops the run | BLOCK |
| G-04 | Loop guard: repeated tool call | Same tool call (name + arguments) 3+ times = BLOCK, run stops | BLOCK |
| G-05 | Cache hygiene enforced | Static content first, dynamic values last / out of the prefix; no timestamp/UUID/request-id before the breakpoint | REVIEW |
| G-06 | Routing from real prices | Same task priced on 2–3 providers/models from the snapshot table, with the quality trade-off stated (e.g. routing −74% cost, −6 points accuracy — LangChain Switchyard); router/judge cost counted; never "free" | REVIEW if a routing recommendation has no price table behind it |

### Routing table (snapshot 2026-11-30, list prices — see `references/token-mechanics.md`)

| Model | Input / 1M | Output / 1M | Cache read / 1M |
|---|---|---|---|
| Claude Sonnet 5.5 | $2 | $10 | $0.10 |
| Claude Opus 5.5 | $4 | $20 | $0.20 |
| Claude Haiku 5.5 (≤100k) | $0.10 | $0.50 | $0.01 |
| GPT-5 | $1.25 | $10 | $0.125 |
| GPT-6.2 Sol | $2 | $10 | $0.10 |
| Gemini 4 Carbon | $2 → **$4 from 1 Dec 2026** | $10 → **$20 from 1 Dec 2026** | $0.10 → $0.20 |
| Gemini 3.1 Pro (≤200k) | $2 | $12 | $0.20 |

Routing saves **price per token**, not token count. A 25x cheaper
input price (GPT-5 $1.25 vs GPT-5 nano $0.05 per the report §3.8
example scale) does not make a bad answer cheap — state the accuracy
trade-off every time.

## Default rules (decision rules)

- **The check is measured, not asserted.** A saving, a leak, or a
  budget status without a counted number and a dated price is Not
  Verified, never Passed.
- **A high saving on a bloated demo is not a promise.** The demo
  transcript is deliberately bloated (three identical 150-row tool
  results); its −89.6% is a property of that transcript, not of the
  skill. Report the demo's conditions every time its number is quoted.
- **Longer context often makes answers worse.** Chroma Context Rot:
  performance fell on all 18 models as input grew; a focused
  ~300-token prompt beat a full ~113,000-token prompt on every model.
  Pruning is not just cheaper — on the measured workloads it was also
  more accurate (Lodha: full history 71.0% → pruning+summary 91.6%).
  Still: measure on the user's workload; do not generalize.
- **Compaction can cost money.** Sync compaction cut the median prompt
  72.9% but dropped cache hits 57.8% and ate ~22% of the turn's time;
  a ~1/3-token policy can run 20–80% slower. Prune against a stable
  prefix, and measure time as well as tokens when a model call is in
  the loop.
- **Caching discounts input only.** Never extrapolate the −90%
  cache-read rate to the whole bill or to output. A miss plus the write
  premium can cost more than no caching.
- **Monitoring alone saves nothing.** It prevents explosions (loss
  avoidance); it does not cut baseline cost. No study measures
  "monitoring saves X%" — do not quote one.

## Out of scope for v1

Live billed-usage verification (invoices, not list-price estimates);
provider count-endpoint clients for Claude/Gemini (documented, not
shipped — the scripts name the endpoint and refuse to fake the count);
live-LLM fidelity runs (documented in `references/measurement.md`, need
an API key); non-text modalities (images, PDF, video, audio token
counts are table values in `references/token-mechanics.md`, not counted
by the scripts); and dashboard settings the agent cannot access. Those
are recorded as Not Verified, and the checklist is handed to a human.

## File map

Read the detail file for the topic — do not repeat its contents here.

| Topic | File |
|---|---|
| Pricing tables, context windows, caching rules, thinking-token billing, tool/file costs | `references/token-mechanics.md` |
| Pruning evidence: Lodha, CompactionBench/APEC, Context Rot, Liu et al., with limits | `references/pruning-evidence.md` |
| How to count, price, prune, and run the fidelity check | `references/measurement.md` |
| Competitor comparison (what this skill adds) | `references/comparison.md` |
| Official documentation, papers, tools | `references/resources.md` |
| Price snapshot (2026-11-30, machine-readable) | `scripts/prices.json` |
| Token counter (tiktoken measured; Claude/Gemini estimated + endpoint named) | `scripts/token_counter.py` |
| Context analyzer (per-layer attribution + cost + loop/cache checks) | `scripts/context_analyzer.py` |
| Fidelity probe runner (fact-preservation check) | `scripts/fidelity_probe.py` |
| Demo conversation, broken (bloated history, repeated tool results, verbose output, no budget) | `examples/demo-conversation-broken.jsonl` |
| Demo conversation, pruned (harness output) | `examples/demo-conversation-fixed.jsonl` |
| Demo generator (deterministic; all demo content is invented) | `examples/generate-demo.py` |
| Demo harness (audit → prune → audit → fidelity → reports) | `examples/run-demo.py` |
| Fidelity probes (6 probes, one expected fact each) | `examples/fidelity-probes.json` |
| Audit reports, broken + pruned (real harness output) | `examples/audit-report-broken.md`, `examples/audit-report-fixed.md` |
| Raw before/after numbers (machine-readable) | `examples/demo-results.json` |
| Audit report template | `templates/token-audit-report.md` |
| Behavioural evals | `evals/evals.json` |
| Validation log (what was run, real numbers, what was not validated) | `validation-log.md` |

## Validation status

The demo harness `examples/run-demo.py` **has been run on this
machine (30 Nov 2026)**: broken transcript 13,989 tokens
(input 11,921, output 2,068), $0.035581, verdict NO-GO (repeated
identical tool call x3); pruned transcript 1,459 tokens (input 825,
output 634), $0.007371, verdict CONDITIONAL GO (cache-prefix hygiene
still open — the prune does not fix the timestamp/UUID in the system
prompt; that is T-guard work). Change on this transcript: −12,440
tokens (−89.6%), −$0.028210, measured with tiktoken `o200k_base`,
model GPT-5, price snapshot 2026-11-30. Fidelity 6/6 probes PASS
(context-preservation check). Input tokens fell 11,921 → 825
(−11,096, −93.1%), so the recurring saving per future turn is
$0.013870 at the input rate. **Not validated locally:** the live-LLM
fidelity check (no API key); Claude/Gemini measured counts (no API
key — the scripts return labelled estimates for those models);
cache hit rates on any provider; live prices after 30 Nov 2026
(Gemini 4 Carbon's $2→$4 change takes effect 1 Dec 2026). Details:
`validation-log.md` and `README.md`.
