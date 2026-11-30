# Competitor comparison — what this skill adds

Sources: research report §5 (Agensi checked live 30 Nov 2026; free
competitors from public sources). Only facts from the report, with the
report's labels. Prices/uses are the 30 Nov 2026 snapshot.

Labels: **[verified]** = read in a named source on 2026-11-30;
**[vendor]** = the vendor's own claim, not independently verified;
**[anecdotal]** = a single independent test, small n.

## Agensi — token / cost / context skills (14 relevant)

| # | Name | Price | Uses (shown) | Reviews |
|---|---|---|---|---|
| 1 | Cut Agent Token Costs: Caching, Routing & Budget Guards | $3 | not shown* | 0 |
| 2 | Token Saver: Cost Reduction Skill for AI Agents | $6.99 | not shown | not shown |
| 3 | Token-Guard: Caching & Autonomy Optimizer | $39 | 1 | 0 |
| 4 | Context Budget Engineer | $15 | not shown | not shown |
| 5 | caveman mode | $10 | not shown | not shown |
| 6 | Get Short Answers That Keep Every Fact | $9 | 1 | 0 |
| 7 | AI Prompt Auditor | $7 | 2 | 0 |
| 8 | prompt slimmer | $0 | not shown | not shown |
| 9 | Agent Token Budget Manager | $0 | not shown | not shown |
| 10 | ojas | $0 | not shown | not shown |
| 11 | AI Context Engineering (agent-context-engineer) | $0 | not shown | not shown |
| 12 | Slim Context | $0 | 1 | 0 |
| 13 | context slice | $0 | 0 | 0 |
| 14 | jev pilot | $0 | 1 | 0 |

\*The "900+ uses" banner on Cut Agent Token Costs is **creator**
statistics, not this skill's uses — do not claim otherwise.
**Conclusion: no token-saver skill is popular on Agensi.** Highest
confirmed uses: 2. Every skill page that renders a review section
shows "No reviews yet". The category is crowded with listings and
empty of usage.

## Audit skills (found in a follow-up name check, 30 Nov 2026)

| Name | Price | What it does | Gap it fills / leaves |
|---|---|---|---|
| Agent Context Token Auditor (agents-md-token-auditor) | not shown | Per-section token breakdown of AGENTS.md/CLAUDE.md/.cursorrules; Always/On-Demand/Remove classification; before/after budgets at turn 10/20/30 (**projected**); estimates via chars/4 heuristic (±10%) | Audits **resident instruction files** only; projected, not measured |
| Claude Code Token Audit | $1.99 | Reads local Claude Code session logs; cost by model/subagent/tool, cache hit rate, repeated failing calls, context growth, compactions; ranked fixes; stdlib Python, no network | **Audits past sessions from logs — the closest to gap (1). Does NOT optimize live context; Claude Code only** |
| Claude Code Session Audit | not shown | Session audit from local transcripts; costs are "API-equivalent estimates, not a bill" | Same — audit of past sessions, estimates not bills, Claude Code only |
| MCP Server Audit | $0 | Inventories MCP servers by tool-definition token cost and actual usage; flags dead weight | MCP definitions only |
| MCP Token Diet | not shown | MCP inventory audit + lazy-loading gateway; **measured before/after bench** (−80% tool definitions, −61% total input on OpenCode 1.17.14, 2026-10-28, on-wire capture); notes OpenCode 1.19+ does this natively | MCP layer only; OpenCode-focused |

## What competitors do and don't do (patterns)

- Almost all claim big savings (30–90%) **with no verifiable
  measurement methodology** on the page; numbers come from illustrative
  examples or creator claims. Not one shows evidence from real billed
  usage / before-after from billed logs.
- Token Saver states explicitly: **"Does not modify session history."**
  Most competitors only touch resident files (CLAUDE.md/AGENTS.md),
  code files read, shell output, or answer style.
- Token-Guard ($39: 3 sub-skills + `token_guard.py`, claims up to 80%
  + hard-stop loop guard) — 1 use, 0 reviews; its "80%" and "~90%
  cache hit" are creator claims without methodology **[vendor]**.
- Context Budget Engineer ($15): worked example labelled **"Worked
  example — illustrative data"** (input p95 18,400 → 6,900 tokens,
  −62%); audit/architecture, not a live-running tool; no live
  measurement script, no runtime budget enforcement.
- prompt slimmer (free) is the only Agensi skill making **measurement
  + behaviour verification** its core — but only for **static prompts**,
  not live sessions.
- Agent Token Budget Manager (free) has per-phase attribution +
  cross-session learning — but budgets are **complexity estimates**,
  not measured tokens; it explicitly does not do external token
  compression.

## Free competitors outside Agensi

- **Caveman** (JuliusBrussee/caveman, ~119–124K stars) — creator
  claims ~65% output tokens **[vendor]**, but independent JetBrains
  test (6 Jul 2026, 82 tasks): only **8.5% fewer output tokens**, no
  detectable quality change; plain "Answer concisely." nearly matches
  it **[anecdotal]**.
- **RTK — Rust Token Killer** (~86K stars) — independent tests:
  JetBrains cost **7.6% HIGHER** (low effort); Quesma −5% to +5%
  depending on model **[anecdotal]**.
- **ccusage + CodeBurn** — the measurement standards; they measure but
  **do not save**. CodeBurn's dollar amounts are list-price estimates,
  not invoices.
- **Headroom** — the only free proxy that also compresses conversation
  history (creator claim 21–57% fewer input tokens **[vendor]**); no
  large independent test cited.
- **token-optimizer** (GitHub, free, MIT) — measures before/after
  explicitly (measure.py) — but only for Claude Code/Codex setup
  config, not general sessions.
- **TokenEconomizer** (Microsoft Research) — 18.4–30.9% lower mean cost
  on 5 agent–model combos on SWE-Bench (research result, not marketing
  claim).

## The gaps — what NO competitor does

1. **No one measures real (billed) savings before vs after.** Meters
   measure but don't save; savers save (allegedly) but don't measure.
   The closest partial exceptions audit past sessions, setup config,
   or static prompts — none optimizes a live session and re-measures it.
2. **No one optimizes the live running conversation selectively** —
   summarize/prune old turns that are no longer relevant, drop tool
   output already absorbed into conclusions, keep numbers/decisions,
   while running, without losing facts.
3. **No cross-provider optimization with real prices** — everyone is
   bound to one ecosystem (mostly Claude Code); none reads real API
   prices, compares per-task cost across providers, or routes to the
   cheapest provider at equal quality. No budget enforcement tied to
   real billing either.
4. **Fragmentation: every skill attacks 1 of 3 layers** (input /
   output / session). No single package attacks all three **with
   measurement**. Token-Guard comes closest but costs $39, has 1 use,
   0 reviews, and still no billed measurement.
5. **The skill itself adds tokens.** Every active SKILL.md loads
   context each request (Caveman ~1,160 input tokens per its own
   README). No competitor optimizes its own token cost / designs a
   skill that "pays for" its context cost.
6. **Non-coding is nearly empty.** All competitors assume a developer
   coding user. No token-saving skill for general conversation /
   writing / document analysis / research.

## Gap table — this skill vs the nearest competitors

| Capability | Claude Code Token Audit ($1.99) | Token-Guard ($39) | Token Saver ($6.99) | prompt slimmer ($0) | **This skill (target)** |
|---|---|---|---|---|---|
| Audit past sessions from logs | yes | partial | no | no | yes (T-audit, any JSONL transcript) |
| Measure with a real tokenizer | yes (stdlib) | not shown | not shown | yes (static prompts) | yes (tiktoken / count endpoints; chars/4 labelled estimated) |
| Optimize the LIVE conversation | no | compaction on threshold + approval | no ("does not modify session history") | no (static prompts) | yes (T-prune, last-5 + summary) |
| Fidelity check on the prune | no | no | no | yes (output equivalence, static) | yes (probe facts, revert on FAIL) |
| Budget / loop guard (hard stop) | no | yes | partial | no | yes (T-guard) |
| Cross-provider real-price routing | no (Claude only) | no | no | no | yes (snapshot price table, 9 models) |
| Cache-prefix hygiene audit | partial (hit rate) | yes | yes | no | yes (dynamic-value scan) |
| "No savings are guaranteed" | n/a | no (% claims) | no (% claims) | n/a | yes — no bare % claim anywhere |
