# Resources — official docs, papers, tools

Full source list is in the research report (30 Nov 2026):
`~/workspace/research_notes/ai-token-usage-research-20261130-2047/report.md`.
This file is the short working list for the skill user.

## Official provider docs (opened 30 Nov 2026)

- Anthropic pricing — https://docs.anthropic.com/en/docs/about-claude/pricing
- Anthropic prompt caching — https://docs.anthropic.com/en/docs/build-with-claude/prompt-caching
- Anthropic context windows — https://docs.anthropic.com/en/docs/build-with-claude/context-windows
- Anthropic tool use — https://docs.anthropic.com/en/docs/build-with-claude/tool-use
- OpenAI pricing — https://platform.openai.com/docs/pricing
- OpenAI GPT-5 model page — https://platform.openai.com/docs/models/gpt-5
- OpenAI GPT-4o model page — https://platform.openai.com/docs/models/gpt-4o
- OpenAI prompt caching guide — https://platform.openai.com/docs/guides/prompt-caching
- Google Gemini pricing — https://ai.google.dev/gemini-api/docs/pricing
- Google Gemini caching — https://ai.google.dev/gemini-api/docs/caching

## Count endpoints (the measured method for Claude/Gemini)

- Anthropic: `POST /v1/messages/count_tokens` (free).
- Google: `countTokens` endpoint (free, 3,000 req/min).
- OpenAI: tiktoken offline, `o200k_base` for GPT-5/4o.

## Papers / preprints (independent)

- Lodha et al., "Less Context, Better Agents", arXiv:2606.10209 — https://arxiv.org/html/2606.10209
- Liu et al., "Lost in the Middle", TACL 2024, arXiv:2307.03172 — https://arxiv.org/abs/2307.03172
- Li et al., "In Defense of RAG in the Era of Long-Context LLMs", arXiv:2407.16833, EMNLP 2024
- CompactionBench (Microsoft Research preprint, Oct 2026) — https://www.microsoft.com/en-us/research/wp-content/uploads/2026/10/CompactionBench_preprint.pdf
- "Beyond Token Savings" (UT Austin, arXiv:2609.32961) — https://arxiv.org/html/2609.32961
- MinimalLM, arXiv:2611.04107 — https://arxiv.org/html/2611.04107v1
- Dynamic Template Selection, arXiv:2511.20683 — https://arxiv.org/pdf/2511.20683
- Devoto et al., arXiv:2611.34147 (NVIDIA self-compaction)
- Anthropic, "Effective context engineering for AI agents", 29 Sep 2025
- Anthropic, "Introducing Contextual Retrieval", 19 Sep 2024 — https://www.anthropic.com/news/contextual-retrieval

## Industry / benchmarks / case studies

- Chroma, "Context Rot" (Jul 2025) — via https://upsolve.ai/blog/context-rot
- Uber AI budget (Forbes 17 May 2026; Fortune 26 May 2026)
- LangChain Switchyard (11 Aug 2026)
- Pygg benchmark N2 (12 Nov 2026) — https://github.com/nambean/Pygg/blob/main/benchmark/reports/2026-11-12-n2-savings.md
- OpenSmartRoute (10 Sep 2026) — https://www.opensmartroute.ai/benchmark

## Tools (measure, do not save — except where noted)

- ccusage, CodeBurn — session cost measurement (list-price estimates, not invoices).
- LangSmith, Langfuse, Helicone, Portkey, Cekura, AgentWatch — cost
  recording per call/session/user and alerting; Cekura and AgentWatch
  enforce budgets (auto-kill runs at cap).
- LiteLLM — gateway + spend tracking.
- tiktoken — OpenAI-family token counting (offline, exact for text).

## Competitors on Agensi (checked live 30 Nov 2026)

- agensi.io/skills/cut-agent-token-costs-caching-routing-budget-guards ($3) · token-saver-ai-token ($6.99) · token-guard-caching-autonomy-optimizer ($39) · context-budget-engineer ($15) · caveman-mode ($10) · get-short-answers-that-keep-every-fact ($9) · ai-prompt-auditor ($7) · prompt-slimmer ($0) · agent-token-budget-manager ($0) · ojas ($0) · agent-context-engineer ($0) · slim-context ($0) · context-slice ($0) · jev pilot ($0)
- agensi.io/skills/agents-md-token-auditor · claude-code-token-audit ($1.99) · claude-code-session-audit · mcp-server-audit ($0) · mcp-token-diet
- Agensi learn/docs: agensi.io/learn/how-to-sell-skills-on-agensi · agensi.io/docs/money-back-guarantee · agensi.io/terms (§5.5 — the money-back guarantee is judged against the listing page)
