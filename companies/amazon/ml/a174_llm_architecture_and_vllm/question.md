# a174: LLM architecture and vLLM knowledge

**Kind:** ml-fundamentals | **Topic:** attention and Transformers | **Roles:** Software Engineer (AI infrastructure) | **Level:** not stated | **Round:** onsite, across the ML round and the system design round | **Reported:** Sep 2026 | **Mentions:** 1

**Source:** a reported Amazon interview (Sep 2026). The trend guide lists the same topic with one mention and one sample report, also from Sep 2026.

## Problem

This is an oral knowledge discussion, and the report gives only its topic. A candidate for an AI infrastructure role had an onsite with three coding rounds, one ML round and one system design round. The ML and design rounds were mostly questions about two subjects:

1. The first subject was how large language models are built.
2. The second subject was common knowledge about vLLM, the open-source engine for serving these models.

The trend guide files the topic under LLM architecture, vLLM and serving. Neither source lists the exact questions.

**Practice prompt (written for this bank, not reported):** Explain a modern decoder-only language model from input text to output token. Then explain how vLLM serves that model to many users at once. Say what limits memory, latency and throughput, and support each claim with a short calculation.

## Examples

The source shows no examples.

## Constraints

- The source states no numeric limits, model, hardware or time limit.
- The topic came up in two separate rounds, so one answer must work at the level of model math and the other at the level of a serving system.

## Variants

The source shows no variants.

## Follow-ups

The source shows no follow-ups. The follow-ups in `answer.md` are likely ones that were written for this bank.

## Assumptions

- **Exact questions:** The report does not list them. This entry covers the standard parts of a decoder-only model and the vLLM features that an infrastructure interviewer is most likely to probe.
- **Meaning of architecture:** The report speaks of large model structure. This entry reads that as decoder-only Transformer language models, including mixture-of-experts models.
- **Split between rounds:** The report does not say which question came in which round. This entry assumes that model structure fits the ML round and that vLLM and capacity planning fit the design round.
- **Coding:** The report mentions discussion only for these two rounds. This entry assumes that no code was required.
- **Level:** The report does not state a level. The answers aim at the depth expected of an engineer who would run the serving stack.
- **Month:** One listing gives Sep and Oct 2026. The source supports only Sep 2026, so this file uses that month.
- **Reference model:** The worked numbers use the public Llama 3 8B shape. It has 32 layers, width 4,096, 32 query heads, 8 key-value heads, feed-forward width 14,336 and a vocabulary of 128,256. The weights and the cache use 16-bit values.
- **vLLM version:** Flag names and defaults change between releases. The answers describe the V1 engine in general terms, so check the documentation of the installed version before quoting a default.
- **Related entries:** a169 covers the Transformer in depth, a160 covers the full serving system design, and a176 covers compute-bound and memory-bound layers.
