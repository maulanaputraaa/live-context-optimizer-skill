# Pruning evidence — what actually works, with the numbers and their limits

Source: research report §3–§4. Labels: **[verified]** = read in a named
source; **[anecdotal]** = quoted from a secondary summary, primary
paper not opened — verify before citing publicly; **[not proven]** =
a popular claim with no public methodology — do not quote as fact.

## Lodha et al. — "Less Context, Better Agents" [verified]

arXiv:2606.10209, 8 Jun 2026, Microsoft Research (independent).
GPT-5 + MCP on Microsoft Dynamics 365 F&O, 50 hotel-expense
itemization tasks, avg 5 runs, cross-model check with Claude Sonnet 4.5.

| Config | Complete itemization | Total tokens | Time |
|---|---|---|---|
| C1: GPT-5 alone | 8.0% | 532,600 | 3.08 h |
| C2: Full history | 71.0% | 1,480,996 | 14.56 h |
| C3: Pruning last-5 tool calls | 79.0% | 535,274 (−63.9%) | 5.39 h |
| C4: Last-5 + auto-summary | **91.6%** | 553,374 (**−62.7%** vs C2) | 5.79 h (**−60.2%**) |

Quality **+20.6 points** vs full history; 99.64% of amounts itemized
correctly. The summary adds only ~18,000 tokens over C3 for +12.6
points. Cross-model: Claude Sonnet 4.5 went 88.0% → 94.5% with
pruning+summary. **Limitation (authors' own): one enterprise workflow,
one domain — not proof of universal generalization.** Do not present
−62.7% / +20.6 pts as what the user will get; present it as what one
measured workload got, and measure the user's own workload instead.

## CompactionBench / APEC [verified — preprint, not peer-reviewed]

Microsoft Research preprint, Oct 2026 (independent). Production
Copilot data: 13.5M sessions, 3.2M users, 760M LLM calls (Jun 2026).
Only **7.8% of sessions triggered compaction, but they accounted for
44.2% of total token consumption**. One compaction event cut the median
prompt **72.9%** (P25–P75: 58–81%; 6.1% of events cut ≥90%).

But synchronous default compaction **drops prefix-cache hit rate
57.8%** (median 99.0% → 27.0% after compaction) and a median
compaction consumes ~22% of that turn's execution time. The proposed
fix, **APEC** (asynchronous progressive compaction — summary prepared
in the background, attached to a stable prefix): vs synchronous
baseline, **−33.5% input tokens, −25.3% total cost, −9.6% end-to-end
time**, while improving task quality.

Lesson for this skill: prune against a **stable prefix** (keep the
system prompt + tool definitions byte-identical) or the cache saving
dies with the prune. T-prune never rewrites the system prompt.

## Chroma — "Context Rot" [verified via secondary sources]

Jul 2025, Hong, Troynikov & Huber. 18 frontier models, ~194,480 LLM
calls, GPT-4.1 judge validated (>99% agreement with humans).
Performance **fell on all 18 models** as input length grew with task
difficulty held constant. On LongMemEval, a "focused" ~300-token prompt
**significantly beat** a "full" ~113,000-token prompt on every model.
One distractor sentence already hurt; 4 made it worse. (Primary Chroma
source not opened directly; figures consistent across several
independent summaries.)

## Liu et al. — "Lost in the Middle" [verified]

TACL 2024, arXiv:2307.03172. U-curve — accuracy highest when relevant
info is at the start/end, falls significantly in the middle; in some
20–30-document settings the model did **worse than with no documents
at all** (closed-book 56.1% for GPT-3.5-Turbo).

## Other pruning numbers — secondary only [anecdotal]

- Xiao et al. (FSE 2026, arXiv:2509.23586): removing useless/redundant/
  expired trajectory info cut input tokens **39.9–59.7%** and total
  compute **21.1–35.9%** with no performance loss.
- Kang et al. (arXiv:2510.00615): peak tokens cut **26–54%** while
  *improving* success rate.
- Both quoted from a secondary summary (everydaydatascience.com);
  **primary papers not opened directly — verify before citing publicly.**

## Warnings — compaction does not always save money [verified]

- "Beyond Token Savings" (arXiv:2609.32961, 2026, UT Austin, ~35,000
  runs on SWE-bench Verified + Terminal-Bench): fewer tokens ≠
  faster/cheaper — on Terminal-Bench with Qwen, a policy using ~1/3
  the tokens took **20–80% longer** than an agent without compression
  (summarization calls + extra steps). Raising the trigger threshold
  10K → 20K lifted Qwen from 50.7% → 73.3% on a SWE-bench subset.
- NVIDIA/Devoto et al. (arXiv:2611.34147, 2026): self-compaction is
  highly model-dependent — Claude Opus 5.5 almost ignored the
  compaction tool (4% of tasks vs 42–53% on other models).
- RAG / Self-Route (Li et al., EMNLP 2024): RAG uses 17–38% of
  long-context tokens; Self-Route matches long-context quality with
  **61.40% of tokens (GPT-4o)** / **38.39% (Gemini)**. Retrieval
  overhead not counted; 2024 models.

## What is NOT proven [not proven]

- "Agentic runaway causes 64% of wasted tokens" — consultant claim,
  no public dataset/methodology.
- "Monitoring/observability saves 10–20% (or 30–50%)" — no study
  with public methodology; monitoring prevents explosions, it does
  not cut baseline cost.
- "Semantic caching saves 30–70%" — hit-rate arithmetic is true; real
  hit rates have no public dataset; stale-answer risk unmeasured.
- "'Answer briefly' cuts output 40–74% with no quality loss" — blog
  claim, no checkable benchmark. Papers show −47.6% (MinimalLM,
  arXiv:2611.04107) and −33.2% (template routing, arXiv:2511.20683)
  **with small quality drops**.
- "Compaction always saves money" — refuted by CompactionBench and
  Beyond Token Savings above; only APEC (async) proved −25.3%.
- "Prompt caching saves 90% of the bill" — misleading without
  qualification: −90% is the cache-read price on the cached input
  portion. Real total: −57% on a system-prompt-heavy workload; output
  not discounted; miss + write premium can cost more than no caching.
