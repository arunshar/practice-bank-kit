# b116: Spoken machine learning fundamentals quiz

**Kind:** ml-fundamentals | **Topic:** deep learning basics | **Roles:** MLE, Research Scientist | **Level:** untagged | **Round:** online assessment (written form), phone screen, onsite coding, onsite deep dive (15 to 30 min) | **Reported month:** Jan 2026 (written form), Aug to Nov 2026 (spoken form) | **Mentions:** 14 | **Difficulty:** medium

**Source:** a reported ByteDance interview (Aug to Nov 2026 for the spoken form, Jan 2026 for the written form).

## Problem

The interviewer asks short machine learning questions aloud, and you answer aloud. You write no code. The set changes between interviews, but the questions below are the ones that return. Answer each one in about a minute, give the key formula, and be ready for one deeper question.

1. **Dropout:** What does dropout do, and what does the rate mean? How do you correct the activations at inference, and why does the method regularize?
2. **Overfitting:** Which methods reduce overfitting? Which of them belong to deep learning and have no direct use in classical models?
3. **Normalization:** How do batch norm and layer norm differ? Which statistics does each one use in training and in inference? What do current LLMs use, and why?
4. **Losses:** What is cross-entropy, and how do you derive the binary form from scratch? Where does KL divergence fit? Why does cross-entropy beat MSE for classification?
5. **Metrics:** How do you compute F1? What does ROC AUC measure, when does it mislead, and how does PR-AUC differ?
6. **Transformer details:** Why are attention scores divided by $\sqrt{d_k}$? What does the feed-forward layer do? How do the KV cache, RoPE and FlashAttention work?
7. **Faster inference:** How is multi-head attention served in production, and how would you make an LLM faster? Cover cache reuse, paged memory, continuous batching, quantization, and latency against throughput.
8. **RL after pretraining:** Where does RL fit in LLM post-training? When do you choose PPO, DPO or GRPO? How does GRPO work by itself?
9. **Model families (Research Scientist):** Which technical reports have you read, and what did each generation improve? How well do you know multimodal models?
10. **Multimodal training:** How would you train embeddings that find a video from a caption? Which metric balances recall against latency?
11. **Classical models:** Why does XGBoost usually overfit less than one decision tree? Explain the learning rate, subsampling and the depth limit.
12. **Recommendation math:** How do you justify the architecture, the loss and the training choices of a recommender? Derive the log-Q correction, and explain why MSE is a weak default for classification.

The quiz also has a written form inside an online assessment. It is listed under Variants.

## Examples

The reports give no example. The data below was written for this bank so that you can practice the spoken arithmetic.

**Example 1, confusion matrix:**

| | Predicted positive | Predicted negative |
|---|---|---|
| Actual positive | 40 | 20 |
| Actual negative | 10 | 930 |

Expected output: precision 0.800, recall 0.667, F1 0.727, accuracy 0.970.

**Example 2, ranking metrics:** The positive scores are 0.9, 0.6 and 0.4. The negative scores are 0.7, 0.3, 0.2 and 0.1.

Expected output: ROC AUC 0.833, average precision 0.806.

**Example 3, dropout:** An activation has the value 2.0 and the drop probability is 0.2.

Expected output: standard dropout multiplies by 0.8 at inference and returns 1.6. Inverted dropout returns 2.5 for a kept unit in training and 2.0 at inference.

**Example 4, attention shapes:** The model has `d_model=512`, `n_heads=8`, batch size $B$ and sequence length $T$.

Expected output: each head has size 64, Q, K and V have shape `(B, 8, T, 64)`, the scores have shape `(B, 8, T, T)`, and the output has shape `(B, T, 512)`.

**Example 5, choosing a confusion matrix (written form):** Choose the matrix with recall above 90% and false positive rate below 10%.

| Option | TP | FN | FP | TN |
|---|---|---|---|---|
| A | 95 | 5 | 120 | 880 |
| B | 88 | 12 | 50 | 950 |
| C | 93 | 7 | 80 | 920 |
| D | 180 | 20 | 90 | 810 |

Expected output: only C passes, with recall 0.930 and false positive rate 0.080.

**Example 6, forward pass by hand (written form):** The input is $x = (1, 2)$. No layer has a bias. The first two layers are linear and the third is a sigmoid.

| Weight | Value (rows) |
|---|---|
| $W_1$ | `[[0.5, -0.2], [0.3, 0.4]]` |
| $W_2$ | `[[1.0, -0.5], [0.2, 0.6]]` |
| $W_3$ | `[[0.8, 1.5]]` |

Expected output: 0.659, rounded to three decimals.

## Constraints

- The quiz is spoken, and you write no code.
- The usual length is 15 to 30 minutes, and one listing shows a 30 minute slot.
- Clear delivery counts more than depth, so plan one short paragraph for each topic.
- You should be able to do the arithmetic and the derivations without notes.
- The written form sits inside a 10 question, 70 minute CodeSignal assessment. Plan at most 5 minutes for each multiple-choice item.

## Variants

- **USDS risk screen:** The interviewer asked for a metric under extreme class imbalance and led the candidate from AUC to PR-AUC. The next questions compared precision with recall. The last one asked which of the two matters more for fake-account risk, compared with medicine or finance.
- **Repeated format:** Some loops place resume discussion, fundamentals, behavioral questions and coding in every round. A second interviewer can therefore ask the same topics again.
- **GRPO alone:** GRPO can be asked as a separate question.
- **Research Scientist version:** This version adds technical reports, model generations and multimodal models.
- **Recommendation version:** This version adds the log-Q derivation and the argument against MSE.
- **Written assessment form:** A single report from Jan 2026 places this quiz in questions 1 to 7 of a 10 question, 70 minute CodeSignal assessment for MLE and Research Scientist interns. The source tags it as hard. Questions 8 to 10 are coding tasks (b132, b087 and b086), and you should do the two from-scratch tasks (b087, b086) early. The seven quiz items are these.
  1. **Confusion matrix choice:** Pick the matrix with recall above 90% and false positive rate below 10%.
  2. **Ensembles (multi-select):** Say when ensemble learning helps and when it hurts. Consider interpretability, training cost, overfitting and data that mixes linear and nonlinear structure.
  3. **Impurity functions:** Select the valid impurity measures for a decision tree. The named options include entropy, Gini and classification error.
  4. **Diverging loss (multi-select):** Pick the valid explanations. The named options include regularization that is too strong or too weak and a step size that is too large.
  5. **Fit plot:** Diagnose overfitting from a plot of training fit against validation fit, and select the ways to reduce it.
  6. **Boosting against random forest:** Identify the true statements when you need a baseline that trains fast.
  7. **Forward pass by hand:** A three-layer network has linear, linear and sigmoid activations. Compute its output from the given weights to three decimals.

## Follow-ups

1. What is the exact scaling rule for dropout at inference, and how does inverted dropout change it?
2. Why does each overfitting remedy that you named work?
3. How does your metric connect to the cost of an error in this business?
4. Can you compute precision, recall and F1 from a small confusion matrix without notes?
5. Can you derive binary cross-entropy from a Bernoulli likelihood?
6. What are the tensor shapes and the causal mask when `d_model=512` and `n_heads=8`, and what changes at each step with a KV cache?
7. How does GRPO differ from PPO, in one minute?
8. Written form: What are recall and false positive rate for each confusion matrix, and which cells does each one use?
9. Written form: Why is classification error a poor splitting rule although it is a valid impurity measure?
10. Written form: Which changes would you make first when the training loss diverges?
11. Written form: Why can a network with two linear layers not do more than one linear layer?

Follow-ups 1 and 2 are reported as regular questions. Follow-ups 3 to 7 come from the practice advice in the source. Follow-ups 8 to 11 were written for this bank. Follow-ups 3 to 11 are likely next questions, and no report confirms them.

## Assumptions

1. **Dropout rate:** The rate $p$ is the probability of dropping a unit. This matches the inference factor $1-p$ in the reports. A few papers use $p$ for the keep probability, so say your definition first.
2. **Flash Attention:** The source writes this as two words. This entry reads it as FlashAttention, the exact and memory-efficient attention kernel.
3. **Classical models:** The term means linear models, SVMs, trees and boosted trees.
4. **Single decision tree:** The XGBoost question compares boosting with one tree that is grown deep without pruning.
5. **Fake-account answer:** The reports do not give the expected answer. `answer.md` states a choice and the reason for it.
6. **PR-AUC:** This entry computes it as average precision.
7. **Recall against latency:** The source does not name the metric. `answer.md` states a choice and the reason for it.
8. **Log-Q setting:** The setting is a two-tower retrieval model trained with in-batch negatives, where $Q$ is the sampling probability of an item.
9. **Model families:** The candidate can choose the reports. This entry prepares DeepSeek, Qwen, Llama and ByteDance Seed.
10. **Time per answer:** Each first answer lasts under one minute, and the interviewer then decides where to go deeper.
11. **Hidden options:** The report does not show the answer choices, the fit plot, the network weights or the input. Examples 5 and 6 use data written for this bank.
12. **Bias terms:** The forward pass in Example 6 has no bias. If the real question gives biases, add them before each activation.
13. **Fit plot:** This entry assumes the usual overfitting picture, where training error keeps falling and validation error turns upward.
14. **Diverging loss:** This entry reads divergence as a training loss that grows or becomes NaN. It does not mean a growing gap between training and validation loss.
15. **Multi-select:** The report does not confirm the marked answers. The choices in the answer bank follow standard theory.
