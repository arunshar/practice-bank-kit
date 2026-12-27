# a162: Production chatbot training and deployment

**Metadata:** kind ml-system-design | topic ML system design | role Machine Learning, listed as Applied Scientist on the AGI team, full time, PhD | level untagged | onsite round 2 of 3 (ML design) | reported Sep 2026 | mentions 1 | difficulty untagged | detail partly reported

**Source:** a reported Amazon interview (Sep 2026). The other two rounds were coding rounds. They covered grouped-query attention with a KV cache (a058) and a GRPO notebook (a048). The candidate reported a pass and found the loop not very hard. The post is from Sep 2026, and its tag places the interview between January and March 2026.

## Problem

**What was reported:** Design a chatbot. Explain how you would create the training data, how you would design the rewards and what you would consider for deployment. The report gives no more detail than this.

**Scope added by the source page:** The page expanded the short prompt so that it can be practiced. The chatbot serves real users, holds conversations of many turns, and gets better over time from user feedback and new training runs. Give an end-to-end design and explain the main technical and product trade-offs.

1. **Training data:**
   - Say how you gather and clean the data for three stages. These are pretraining, supervised fine-tuning (SFT) and preference training.
   - Say what you do about personal information, sensitive content, weak examples, duplicates and contamination.
   - Say how you build prompts, responses and preference pairs when a conversation has many turns.
2. **Rewards and alignment:**
   - Define what makes a response good.
   - Design signals for helpfulness, factuality, safety, consistent style and user satisfaction.
   - Combine labels from people, feedback from users and automatic evaluation.
   - Limit reward hacking, the preference for long answers, needless refusals and the amplification of user bias.
3. **Training and offline evaluation:**
   - Walk through the path from SFT to preference optimization or reinforcement learning (RL).
   - Measure answer quality, safety, hallucination, consistency across turns, latency and cost.
   - Explain what you would do when offline metrics rise and online satisfaction falls.
4. **Deployment and serving:**
   - Design the online path with model serving, context management, optional retrieval, safety enforcement and logging.
   - Explain the trade-offs among quality, latency, throughput and GPU cost.
   - Describe the canary release, A/B tests, rollback, monitoring and the loop that turns usage into new data.

## Examples

The source shows no examples.

## Constraints

- The chatbot must support conversations of many turns.
- It must keep improving through feedback and repeated training.
- The source gives no traffic, latency target, model size, budget, language list or product domain. State your assumptions before you design.
- Reported onsite rounds at Amazon last about 55 minutes, and behavioral questions often take 20 to 30 of them. Plan for about 30 minutes of design.

## Variants

The source reports no variants of this prompt. The trend guide lists the same question with the keywords chatbot and evaluation, so expect the interviewer to press on evaluation. The entry a163 holds a lighter design for customer support, and a160 covers LLM serving alone.

## Follow-ups

**From the source page:**

1. Offline metrics improve, but online satisfaction drops. How do you investigate?

**Written for this bank as practice:** The source does not report these questions. The file answer.md answers each one.

2. Would you use DPO, PPO or GRPO, and why?
3. How do you notice that the model is gaming a learned reward?
4. The new model wins the human comparison, but its answers are 40% longer. Do you ship it?
5. Can you train directly on thumbs-up and thumbs-down clicks?
6. A user asks you to delete their data after it entered a training set. What happens?
7. You must cut the serving cost by half. What do you change first?
8. A retrieved page contains hidden instructions for the model. What stops them?
9. The conversation grows past the context budget. What do you keep?
10. How do you add a new language?

## Assumptions

These choices belong to this bank. The source leaves every one of them open.

| Open point | Choice |
|---|---|
| Product | It is a general assistant for consumers, with text only and one main language at launch. |
| Base model | We start from a licensed or internal pretrained model. The scale section shows why. |
| Pretraining data | We still describe how to build it, because the prompt asks. We use it for a small continued-pretraining run. |
| Traffic | There are 1 million daily users, 2 conversations per user per day and 6 turns per conversation. |
| Peak factor | The peak is 3 times the daily average. |
| Tokens per turn | The input averages 2,000 tokens with history, and the output averages 300 tokens. |
| Latency | The p95 time to first visible text is 1.5 seconds. Text then streams at 40 tokens per second or faster. |
| Models served | A large model has 70 billion parameters and a small one has 8 billion. A router chooses between them. |
| Retrieval | It is on only for questions that need fresh or citable facts. |
| Actions | The chatbot answers in text. It cannot buy, send or delete anything at launch. |
| Consent | Only conversations from users who opted in may enter human review or training. |
| Retention | Chats stay for 30 days by default, and users can delete them sooner. |
| Training rhythm | Preference training runs about once a month. Safety filters and prompts can change on any day. |
| Main online metric | It is the share of users whose sampled conversation was resolved. A calibrated judge scores it, and people audit the judge. |
