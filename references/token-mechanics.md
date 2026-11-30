# Token mechanics — where the tokens go

Source: research report §2 (read from official provider docs on 2026-11-30).
Prices are a **snapshot dated 2026-11-30** — list prices, not live rates.
Re-check before quoting to a user. Machine-readable copy:
`scripts/prices.json`.

Labels: **[verified]** = read in a named official source on 2026-11-30;
**[not verified]** = the report flags it as unverified — do not cite as fact.

## Prices (USD per 1M tokens, snapshot 2026-11-30) [verified]

| Model | Input | Output | Cache read |
|---|---|---|---|
| Claude Sonnet 5.5 | $2 | $10 | $0.10 (0.05x) |
| Claude Opus 5.5 | $4 | $20 | $0.20 (0.05x) |
| Claude Haiku 5.5 (≤100k tokens) | $0.10 | $0.50 | $0.01 |
| Claude Fable 5.2 | $8 | $40 | $0.20 (0.025x) |
| GPT-5 (report lists as Deprecated) | $1.25 | $10 | $0.125 |
| GPT-4o (report lists as Deprecated) | $2.50 | $10 | $1.25 |
| GPT-6.2 Sol | $2 | $10 | $0.10 |
| Gemini 4 Carbon | $2 → **$4 from 1 Dec 2026** | $10 → **$20 from 1 Dec 2026** | $0.10 → $0.20 |
| Gemini 3.1 Pro (≤200k) | $2 | $12 | $0.20 |

Output:input ratio is consistently **5x** at Anthropic/Google, 4–8x at
OpenAI. Cache write: Anthropic 1.25x (5 min) / 2x (1 h); OpenAI 1.25x
(30 min) / 2.5x (12 h) for GPT-5.6+; Google implicit caching has no
write charge. No official provider document states *why* output costs
more — the 5x ratio is a tariff fact, not a provider explanation.

## Context windows [verified, except where noted]

| Model | Context window | Max output |
|---|---|---|
| Claude 5.5 / Opus 5 / Sonnet 5 / Fable 5.x | 1,000,000 | 128,000 |
| Claude Sonnet 4.5, Haiku 4.5 | 200,000 | 64,000 |
| GPT-5 | 400,000 | 128,000 |
| GPT-4o | 128,000 | 16,384 |
| Gemini 3.1 Pro / Gemini 4 | 1,048,576 / 1,000,000 | 65,535 |

Everything in the request counts toward the window: system prompt,
every message (including tool results, images, documents), tool
definitions, and the generated output including thinking. **Cached
prefixes still occupy the window** — caching changes what you pay, not
whether tokens count. When full: Anthropic input over the window →
HTTP 400 "prompt is too long"; generation hitting the limit (Claude
4.5+) stops with `stop_reason: "model_context_window_exceeded"`.
Official remedies: server-side compaction (beta, Claude 4.6+) +
context editing. OpenAI: HTTP 400 `context_length_exceeded`
(secondary source; official guide not opened directly). Gemini
overflow behaviour: **[not verified]** — not found in the docs opened.

## Prompt caching [verified]

- Anthropic: automatic or explicit breakpoints, min 512 tokens (5.x
  models) / 1,024 (older), max 4 breakpoints, cache read 0.1x (0.05x
  Sonnet/Opus 5.5, 0.025x Fable 5.x), TTL 5 min default or 1 h.
- OpenAI: on by default for supported models, min 1,024 tokens
  (GPT-5.6+), read 0.1x (up to 95% off), TTL ~30 min / 12 h.
- Google: implicit caching on by default for Gemini 2.5+, min 4,096
  tokens (Gemini 4/3.x), read ~0.05x, no write charge.

Hard limits: a cache hit needs a **100% identical prefix** — one
changed byte before the breakpoint = miss; TTL is measured from the
request that wrote/read the cache and generation time eats TTL.
Break-even ≈ 2 cache hits for the 5-min TTL. Hit rate 7% vs 84%
depending on prompt placement (static first, dynamic last). **What
caching does NOT save:** output tokens — caching only discounts input.
Any estimate extrapolating the discount to output is wrong.

## Thinking / reasoning tokens — the invisible bill [verified]

All three providers bill thinking as **output** at full output rates,
and it counts toward the context window. On newer Claude models (Opus
4.5+, Sonnet 4.6+, Haiku 5.5, Fable/Mythos 5) the previous turn's
thinking block is carried into the next turn as input and **billed
again as input**. Gemini: "Output price (including thinking tokens)".
OpenAI: reasoning tokens are inside `output_tokens` (do not
double-count). Reasoning can be 2–10x the visible answer on hard
tasks — **[not verified]** (secondary source).

## Tool calls and files — the silent context inflators [verified]

- Tool definitions are billed as input on **every** request;
  `tool_use` blocks as output; `tool_result` blocks as input on the
  next request. Anthropic's tool-use system-prompt overhead: 286
  tokens (Opus/Sonnet/Haiku 5.5), 406 with `tool_choice: any/tool`;
  bash +325, text editor +974, computer toolset ~4,500, browser
  toolset ~6,600 tokens.
- Server tools: Anthropic web search $10/1,000 searches; OpenAI web
  search $10/1,000 calls, file search $2.50/1,000 calls + $0.10/GB/day
  storage, code interpreter $0.03–$1.92 per 20-min session; Google
  grounding $14/1,000 requests after 5,000 free/month (retrieved
  context NOT charged as input tokens — an exception vs
  Anthropic/OpenAI).
- Files are billed as input everywhere: Gemini text ~1 token/4 chars
  (1 MB English text ≈ 330,000 tokens — derived from the official
  ratio), images 258 tokens/tile, PDF 258 tokens/page, video 263
  tokens/sec, audio 32 tokens/sec; Anthropic web fetch ≈ 250
  tokens/kB (10 kB page ≈ 2,500 tokens; 500 kB PDF paper ≈ 125,000
  tokens). No provider publishes an official "tokens per MB" figure.

## The key fact: the API is stateless [verified]

Each turn's input is all previous history plus the new message, so
cost grows **quadratically O(n²)** with turns. Worked example
(researcher's own calculation, Sonnet 5.5, 1,000-token system prompt,
200-token user + 500-token answer per turn, no caching): turn 1 costs
$0.0074, turn 50 costs $0.076 (~10x), 50 turns total ≈ $2.07 — input
907,500 tokens vs output 25,000. This is why caching (discounts the
rate on history) and compaction (shrinks history itself) are the two
big levers.
