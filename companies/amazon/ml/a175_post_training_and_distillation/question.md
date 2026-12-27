# a175: LLM post-training and distillation methods

**Kind:** ml-fundamentals | **Topic:** generative models, including diffusion | **Roles:** RS | **Level:** PhD Research Intern | **Round:** round 2, open discussion with no coding | **Reported month:** untagged | **Mentions:** 1 (single report, 1 related discussion)

**Source:** a reported Amazon interview (month untagged). Only a short listing summary was available.

## Problem

You have a pretrained language model and you want to improve its behavior. The interviewer holds an open technical conversation about the ways to do this. You write no code.

Compare these families of methods:

1. Supervised fine-tuning (SFT) on example responses.
2. Preference learning, with DPO and similar methods as the main example.
3. Reinforcement learning (RL) on a reward signal.

Then compare two choices about where the training signal comes from:

4. The model can train on data that it generated itself, or on data from a stronger outside model.
5. Distillation can be on-policy or off-policy.

For every method, explain its strengths, its weaknesses and the situation that it fits. Then explain how the methods relate to each other.

## Examples

The source shows no examples.

## Constraints

- The round has no coding.
- The source gives no time limit, model size, data size or compute budget.
- The answer must cover strengths, weaknesses, fit and relationships. A list of definitions leaves out most of the question.

## Variants

The source reports no variants. Two neighboring bank entries cover nearby ground: a172 compares RLHF methods in more detail, and a171 covers LoRA and PEFT.

## Follow-ups

The source reports no follow-ups. The prompts below are practice prompts written for this bank, and they were not reported.

1. Show that SFT, RL with a KL penalty and distillation all minimize a KL divergence. Name the target and the direction in each case.
2. Derive the DPO loss from the KL-regularized reward objective.
3. Explain what happens when a model trains on its own samples with no filter.
4. A teacher is available only through a text API. Say which kinds of distillation remain possible.
5. You have 10,000 expert answers, a reliable automatic checker and a modest GPU budget. Propose a post-training plan.
6. The reward rises during RL while human ratings fall. Diagnose the cause and fix it.
7. Explain how a student could become better than its teacher.

## Assumptions

- **Scope:** The model is a pretrained autoregressive decoder, and all training happens after pretraining.
- **Meaning of preference learning:** It means learning from pairs that mark one response as better. DPO is the main case, and IPO, KTO, ORPO and SimPO are short comparisons.
- **Meaning of RL:** It means policy-gradient training on sampled responses, with PPO and GRPO as the main cases. The reward comes from a learned reward model or an automatic checker.
- **Meaning of on-policy:** The current student generates the sequences that it trains on. Training is off-policy when the sequences come from a teacher, a fixed dataset or an old student checkpoint.
- **Meaning of self-generated data:** The model being trained, or a recent checkpoint of it, writes the responses. A filter or checker may select among them.
- **Teacher access:** Two cases are treated separately. An open teacher exposes token probabilities, and a closed teacher exposes only text.
- **Permission:** The license or terms of an outside model must allow its outputs to be used for training. The answer raises this check before it recommends that route.
- **Depth:** The interviewer wants loss functions and short derivations, because this is a research role. Exact hyperparameters are out of scope.
- **Time:** The listing gives no duration for this item. Practice should use a 5-minute overview and then about 35 minutes of follow-ups.
- **Notation:** $x$ is the prompt, $y$ is the response, $\pi_\theta$ is the model in training, $\pi_{\text{ref}}$ is a frozen reference model and $\pi_T$ is the teacher.
