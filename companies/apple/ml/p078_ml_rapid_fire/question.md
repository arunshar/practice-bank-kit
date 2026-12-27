# p078: Rapid-fire ML fundamentals and model debugging

**Kind:** ml-fundamentals | **Topic:** classical ML and the bias-variance trade-off | **Roles:** MLE, SWE | **Level:** untagged (one variant is an internship) | **Round:** phone screen, onsite deep dive, onsite system design, or final round | **Reported month:** Sep 2026 (also Jun and May 2026) | **Mentions:** 3

**Source:** a reported Apple interview (Sep 2026). Difficulty and frequency are both tagged medium.

## Problem

The interviewer runs a spoken drill and asks many short questions in 45 minutes. No code is reported for this round. You must answer each question briefly and correctly, and then handle whatever comes next.

The questions come from six areas:

1. **Classification pipeline:** Walk through a classifier from raw data to production. Cover cleaning, features, the choice of model, training, offline evaluation, online evaluation and monitoring.
2. **Language models:** Explain the parts of a Transformer, supervised fine-tuning (SFT), direct preference optimization (DPO), prompting, agents, the Model Context Protocol (MCP), knowledge distillation and evaluation.
3. **Ads and ranking:** Explain click prediction as a binary problem, the difference between Deep and Cross Network (DCN) v1 and v2, what a bidder optimizes, how to design for cost per action (CPA), and A/B testing.
4. **Production debugging:** Diagnose a drop in online performance, a GPU that runs out of memory, bad embeddings, a metric that regresses, and data drift.
5. **Domain topics:** Discuss audio processing, image and video compression, multimodal embeddings and model optimization.
6. **Inference and deployment:** Explain what limits the latency and memory of a served language model, and how a KV cache, quantization and batching help. For multimodal and video roles, also explain the basics of training a vision encoder.

## Examples

The report shows no sample questions and no sample answers. It lists topics only. These practice prompts were written for this bank and are not reported wording:

- "Your click-through rate fell right after a deploy. What do you check, and in what order?"
- "Training crashes with an out-of-memory error. How do you find the cause?"
- "What does DPO optimize, and why would you run SFT first?"
- "What changed between DCN v1 and v2?"

## Constraints

- The round lasts 45 minutes and is spoken.
- The page tags it for four stages, so it can appear in a phone screen or in a final round.
- The topic mix depends on the team. Ads teams go deeper on area 3, and multimodal or video teams go deeper on areas 5 and 6.
- Each answer should link the model or metric to the data and to the product goal.

## Variants

- **ML-oriented software internship:** The interviewer first discusses the research on the resume and any experience with fine-tuning Qwen models. Questions on language models, classic ML, and math and statistics follow. The math part includes permutations and combinations. This was the second and final interview for a summer 2026 internship. It took place in 2025 and was published in September 2026, so it is not a new round.
- **Ads team:** The preparation notes point to calibration, labels that arrive late, auction objectives, and the gap between offline AUC and business metrics.
- **Multimodal or video team:** The drill adds the basics of training a vision encoder.

## Follow-ups

The report lists no follow-up questions. `answer.md` gives a likely next question for every concept, and each one was written for this bank. The two debugging stories to rehearse are a click-through rate that drops after a deploy and a training job that runs out of GPU memory.

## Assumptions

- **Exact questions are unknown:** The answer bank covers every named topic instead of guessing the wording.
- **Answer length:** The first answer to each prompt should take 20 to 30 seconds. Detail comes only when the interviewer asks.
- **"Domain adaptation" has two readings:** The source uses it as a heading for audio, compression and multimodal topics. This bank covers those topics and also the technical meaning, which is a model trained on one distribution and used on another.
- **"CPA design" means target-CPA bidding:** The advertiser states a target cost per conversion, and the system turns it into bids.
- **"Model optimization" means making a model smaller and faster:** Optimizer choice is covered under training.
- **Numbers in the answers are illustrative:** Model sizes, bandwidths and rates were chosen for easy mental math, and they do not describe any Apple system.
