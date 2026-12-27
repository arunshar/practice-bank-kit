# l074: Spoken ML fundamentals: deep learning parts, training basics and probability

**Kind:** ml-fundamentals | **Topic:** deep learning basics | **Roles:** MLE | **Level:** Staff AI on the onsite track, untagged on phone screens | **Round:** phone screen segment, or a 60 minute onsite Modeling and Fundamentals round | **Reported month:** Oct to Nov 2026 (last asked 13 Nov 2026) | **Difficulty:** medium | **Mentions:** 5

**Source:** a reported LinkedIn interview (Oct to Nov 2026).

## Problem

The interviewer asks a series of spoken questions about machine learning basics, and you write no code. You explain each idea aloud, and you may be asked to write a formula or derive a result.

Each interviewer picks a different mix of questions from one shared pool. The pool has four groups:

1. **Deep learning parts:** the ReLU, SiLU and SwiGLU activations, how to choose a loss function, how Adam works inside, and how to calibrate model outputs.
2. **Training basics:** gradient descent and the learning rate, backpropagation, underfitting against overfitting, and batch size.
3. **Probability:** common distributions such as the normal and the Poisson, probability theory, and stochastic processes.
4. **Transformers and inference:** Transformer cost, inference optimization, grouped-query attention, FlashAttention and tokenizers. The record l076 (transformer_inference_oral) covers this group in full, and this entry holds only a short version.

On the Staff AI track, the interviewer turns to questions about your resume after the fundamentals.

## Examples

The reports give no worked examples and no exact question wording. The prompts below are practice prompts written for this bank, one for each concept.

| Concept | Practice prompt |
|---|---|
| Activations | Compare ReLU, SiLU and SwiGLU by formula, gradient and typical use. |
| Loss choice | Why does a classifier use cross-entropy and not squared error? |
| Adam | Write the Adam update from memory and explain both moments and the bias correction. |
| Calibration | A model has a high AUC but its probabilities are wrong. How do you detect and fix that? |
| Gradient descent | What happens when the learning rate is too large, and what sets the limit? |
| Backpropagation | What does backpropagation compute, and what does it cost? |
| Fit | How do training and validation curves separate underfitting from overfitting? |
| Batch size | You raise the batch size by four. What do you do with the learning rate? |
| Distributions | When is a count Poisson, and when does that model fail? |
| Probability theory | State the central limit theorem and one case where it fails. |
| Stochastic processes | A fair random walk starts at 3. What is the chance that it reaches 10 before 0? |

## Constraints

- The round has no coding.
- The onsite version lasts 60 minutes and includes the resume questions.
- The phone screen version is a short segment that shares the hour with a coding problem.
- The topic mix is not fixed, so you cannot rely on one area.

## Variants

1. **Phone screen segment:** You keep every answer to a few sentences, and the interviewer decides where to go deeper. The reported topics are gradient descent, the learning rate, backpropagation, underfitting against overfitting, and batch size.
2. **Staff AI onsite:** This is a full hour called Modeling and Fundamentals. It covers Transformers and inference, activations, Adam, loss choice, tokenizers and calibration, and then your resume.
3. **Probability-heavy MLE onsite:** Some onsites spend most of the time on probability and stochastic processes. Candidates compared this version to an interview for a quantitative trader.

## Follow-ups

The reports give one general follow-up, which is that the interviewer asks for more depth after a short answer. The reported preparation advice shows where that depth is likely to go:

1. Write the Adam equations with bias correction, and say what each moment estimate does.
2. Compare ReLU, SiLU and SwiGLU by formula, gradient behavior and use.
3. Explain how the learning rate and the batch size interact.
4. Explain what backpropagation computes.
5. Diagnose underfitting and overfitting from training and validation curves.
6. Review the normal distribution, the Poisson distribution and basic stochastic processes.
7. Derive the time and memory cost of self-attention from the sequence length and the hidden size.
8. Explain how grouped-query attention and FlashAttention cut inference cost, and name two more optimizations.

## Assumptions

1. **Question wording:** The reports list topics and no exact questions. This entry prepares one standard question and its next follow-up for every topic.
2. **Answer length:** The first answer takes about 20 to 40 seconds. The math and the follow-up come only when the interviewer asks.
3. **Writing formulas:** The candidate may write equations in a shared editor or on paper. If this is not allowed, the candidate says the formula aloud and names each symbol.
4. **Common distributions:** The reports name only the normal and the Poisson. This entry adds the Bernoulli, binomial, geometric, exponential, gamma, beta and uniform.
5. **Stochastic processes:** The reports give no list. This entry covers Markov chains, random walks, martingales, the Poisson process and Brownian motion.
6. **Tokenizers:** They are in the pool, but no report gives a question on them. This entry holds a short answer.
7. **Transformer theme:** l076 is the main record. This entry repeats only the results that a mixed round needs.
8. **Calibration:** It means that predicted probabilities match observed frequencies. It does not mean the calibration of ranges for weight quantization, so confirm this with the interviewer.
10. **AI tools:** This is a spoken round, so the candidate uses no AI assistant.
