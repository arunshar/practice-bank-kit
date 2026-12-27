# a172: RLHF training: PPO, GRPO and GSPO

**Metadata:** kind ml-fundamentals | topic generative models, including diffusion | roles Research Scientist and Machine Learning Engineer | level Applied Scientist | round science deep dive, 30 minutes | reported month not given | mentions 3 | difficulty hard | frequency low

**Source:** a reported Amazon interview (month not given). Only a short summary was available, so the exact wording of the interviewer's questions is unknown.

## Problem

You are in a 30-minute science deep dive for an Applied Scientist role. The topic is how reinforcement learning is used to train a language model from human feedback (RLHF). The interviewer wants three things from you.

1. Write the PPO objective and explain each part of it.
2. Explain GRPO and GSPO, the two methods that score each answer against a group of answers to the same prompt.
3. Compare the three methods in practice, and say which differences would decide your choice on a real project.

You should expect to write formulas and to defend each term. This is a discussion with math, and no code is requested.

## Examples

The source shows no examples.

## Constraints

- The round lasts 30 minutes.
- The source tags the question as machine learning knowledge and mathematical reasoning.
- The source states no model size, reward type, compute budget or notation.

## Variants

The source reports no variants of this question. A related report, a048 (grpo_reward_notebook), covers GRPO rewards as a NumPy notebook exercise.

## Follow-ups

The source reports no follow-ups. The list below is practice material written for this bank, and answer.md covers each item.

1. Which direction of the KL divergence does RLHF penalize, and where does each method put the penalty?
2. What happens to the GRPO advantage when every answer in the group gets the same reward?
3. How does dividing by the group standard deviation change the weight of each prompt under GRPO?
4. Why can token-level ratios become unstable for mixture-of-experts models?
5. Is the GSPO ratio a true importance weight?
6. How do the three methods compare on the very first gradient step after sampling?
7. When would you choose DPO and skip online reinforcement learning?
8. The reward rises while human ratings fall. What do you check?

## Assumptions

- **Meaning of GRPO:** GRPO is Group Relative Policy Optimization, the method that replaces the PPO critic with statistics of a sampled group.
- **Meaning of GSPO:** GSPO is Group Sequence Policy Optimization, the method that moves the importance ratio and the clipping from the token to the whole sequence.
- **Setting:** The policy is an autoregressive language model that starts from a supervised fine-tuned checkpoint.
- **Reward:** One scalar reward arrives at the end of each answer unless a section says otherwise. It comes from a learned reward model or from a programmatic verifier.
- **Discount:** The discount factor is $\gamma = 1$, because answers are finite and the reward comes at the end.
- **Standard deviation:** Group statistics use the population standard deviation, which matches the practice baseline in a048. Some libraries use the sample version, which only rescales the advantage.
- **Scope:** The answer covers the reward model, the KL penalty and DPO briefly, because a comparison of the three methods depends on them.
- **Depth:** The candidate writes the objectives from memory and explains them, but does not prove the policy gradient theorem.
