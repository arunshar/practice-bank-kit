# q048: Explain the parts of a Transformer and what each one does

- **Kind:** ml-fundamentals
- **Topic:** attention and Transformers
- **Roles:** Machine Learning Engineer
- **Level:** The level is not stated for this form. The parent page cites a senior MLE onsite for its modeling slot.
- **Round:** onsite machine learning round, inside a 60 minute slot that starts with a ranking pipeline
- **Reported month:** The month is not stated for this form. The parent page was last asked in Oct 2026.
- **Mentions:** 1 (a lower bound, because it is one form of the game recommendation round)
- **Difficulty:** medium (our estimate, because the parent page is tagged hard)
- **Source:** a reported Roblox interview (Oct 2026)

## Problem

The round opens as a talk about a ranking pipeline for games. You choose a model for each stage and say how you train it. The interviewer then turns to the Transformer and asks about its inside. For every part, you must answer two questions:

1. **Construction:** How is the part built? Give the formula, the tensor shapes and the learned weights.
2. **Purpose:** What is the part for? Say what goes wrong when you remove it.

Prepare to explain and to code these five parts without notes:

1. Scaled dot-product attention
2. Multi-head attention
3. Positional encoding
4. Layer normalization
5. The feed-forward block

## Examples

The source gives no worked example. These small cases were made for this bank, and you can use them to check a formula by hand.

| # | Part | Input | Output |
|---|---|---|---|
| 1 | Attention weights | One query, two keys, scaled scores $[0, \ln 3]$ | $[0.25, 0.75]$ |
| 2 | Attention output | The weights above and the values $[4, 8]$ | $7$ |
| 3 | Attention with a mask | The same scores, with the second key hidden | weights $[1, 0]$, output $4$ |
| 4 | Position table, $d = 4$, base 10000 | Position 0 | $[0, 1, 0, 1]$ |
| 5 | Layer norm, gain 1, shift 0, $\epsilon = 0$ | $[1, 2, 3, 6]$ | about $[-1.069, -0.535, 0, 1.604]$ |
| 6 | Weight count with biases, post-norm or pre-norm | $d = 512$, 8 heads, feed-forward width 2048 | 3,152,384 in one block |

## Constraints

- The whole slot lasts 60 minutes, and the ranking pipeline uses part of it. Plan for 15 to 20 minutes on the Transformer.
- The preparation advice asks you to both implement and explain the five parts from memory.
- Interviewers in this round ask detailed follow-ups on each stage. A list of part names is not enough.

## Variants

- **Full recommendation design:** The same source page also reports a complete game recommendation design. Entry q046 covers that round.
- **Ranking pipeline talk:** The first half of this round is a discussion and not a design. You talk through the pipeline, pick a model for every stage and describe its training.

## Follow-ups

The source lists these questions for the whole round.

1. What are the parts of a Transformer, how does each one work, and why is it there? This one is the main question here.
2. Which model would you use for retrieval and which for ranking, and how do you train each one?
3. How do you handle new games and users with few interactions?
4. What exactly are the training objective and the loss?

These extra follow-ups are ours, because they come next in a natural way:

5. Why is the score divided by $\sqrt{d_k}$?
6. Why does a Transformer use layer norm and not batch norm, and where does the norm go?
7. Where would you put a Transformer inside a game recommender?
8. What does attention cost, and what do you change for long sequences?

## Assumptions

- **Part list:** The five parts come from the preparation advice on the page and not from an interview transcript. We add embeddings, residual connections, masks and the output layer, because a full answer needs them.
- **Code:** The source does not say whether code was required in the round. We prepare for it, so `answer.md` has a short PyTorch program for all five parts.
- **Notation:** $T$ is the sequence length, $d$ is the model width, $h$ is the number of heads and $d_k = d/h$ is the size of one head. Data vectors are rows.
- **Block type:** The default is the pre-norm block. We also describe the post-norm block of the original 2017 design.
- **Activation:** The feed-forward block uses ReLU, as in the original design. We name GELU and SwiGLU as later choices.
- **Mask convention:** `True` means that attention is allowed.
- **Position method:** We derive the sinusoidal table first, because it is the original method. RoPE follows as the common choice in current language models.
- **Recommender follow-ups:** This entry gives short answers for follow-ups 2 to 4. The full versions belong in q046.
- **Grading:** This is an oral question, so the entry has no graded tests.
