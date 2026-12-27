# m114: ML foundations: optimizers, scaling laws, k-means and mixtures

**Metadata:** kind ml-fundamentals | topic deep learning basics | roles MLE, Research Scientist | level not stated | round onsite deep dive or onsite research, spoken, 45 min | reported Jun 2026 | mentions 1 | difficulty medium

**Source:** a reported Meta interview (Jun 2026).

## Problem

You have a 45-minute spoken round on machine learning basics. The interviewer names a topic, and you explain it, state its trade-offs and defend your answer. The report gives four topics.

1. **Optimizers:** Compare the common first-order methods. Say in which situations momentum pays off. Explain what an adaptive method does differently to each parameter's step.
2. **Scaling laws:** Describe how training data, parameter count and training compute relate to each other. Say how the loss is expected to move as each one grows.
3. **K-means:** State what the algorithm minimizes. Walk through the assignment step and the update step. Explain why the starting centers matter and what convergence guarantees.
4. **Gaussian mixture models:** Present the mixture as a probabilistic way to cluster. Explain soft assignments and the idea behind expectation maximization (EM). Compare the model with k-means.

## Examples

The report contains no examples. The inputs below are study material written for this bank, and answer.md works through them.

| Id | Topic | Input | Task |
|---|---|---|---|
| E1 | Momentum | A quadratic loss with condition number 100 | Compare the step counts of gradient descent and heavy-ball momentum for a 1e-6 error reduction. |
| E2 | Adam | Two parameters with constant gradients 100 and 0.01 | Give the size of the first Adam step for each one, with and without bias correction. |
| E3 | Scaling | A training budget of 1e22 FLOPs | Pick a parameter count and a token count with the 20 tokens per parameter rule. |
| E4 | K-means | Points (0,0), (0,1), (4,0), (4,1) with k = 2 and starting centers (2,0), (2,1) | Give the final centers and cost, then find a better start. |
| E5 | Mixture | Two components with equal weight, means 0 and 4, variance 1, and the point x = 1.5 | Compute the responsibility of the first component. |
| E6 | EM | Points 0, 1, 4, 5 with starting means 1 and 4, variances 1 and equal weights | Run one EM step and check that the log-likelihood rises. |

## Constraints

- The round is oral and has no coding.
- The round lasts 45 minutes, which leaves about 10 minutes per topic.
- The reported bar is quick and exact explanation while the interviewer keeps asking follow-ups.
- The same loop had research design rounds and an attention coding round, so link a basic idea to language model practice when the link is real.

## Variants

The report shows no variants. The related coding tasks in this bank are m073 sgd_from_scratch and m075 kmeans_from_scratch.

## Follow-ups

The report says that follow-ups come under pressure, but it does not record their wording. The list below is a set of likely follow-ups written for this bank. Each one is answered in answer.md.

1. Why does momentum help on a badly conditioned loss, and when does it hurt?
2. Why does Adam need bias correction, and what does AdamW change?
3. When would you still choose SGD over Adam?
4. How do warmup, learning rate decay and batch size interact with the optimizer?
5. Why did two well-known scaling studies disagree on how to split compute?
6. Why do teams train small models far past the compute-optimal token count?
7. When does a scaling law stop being a safe forecast?
8. Prove that k-means stops. Does it reach the global optimum?
9. How does k-means++ choose centers, and how do you choose k?
10. Derive the EM updates for a mixture and show that the likelihood cannot fall.
11. In what limit does a mixture turn into k-means?
12. How does a mixture fail in practice, and how do you fix it?

## Assumptions

- **Exact questions:** The report gives topic names only. This entry treats the four topics in the Problem section as the full scope.
- **Level:** The report states no level. The answers target a senior MLE or research scientist, and they include short derivations.
- **Stage:** The report lists both a deep dive stage and a research stage. This entry assumes one 45-minute round that could sit in either place.
- **Time split:** The report gives no split. This entry assumes about 10 minutes per topic and 5 minutes for the opening and closing.
- **Coding:** The report says that the round is not about coding, so this entry has no solution file and no tests.
- **Optimizer list:** The report names SGD, momentum and Adam-style methods. This entry adds Nesterov, AdaGrad, RMSProp and AdamW because they explain how Adam came about.
- **Scaling law sources:** The report names no paper. This entry uses Kaplan et al. (2020) and Hoffmann et al. (2022), which is known as the Chinchilla paper.
- **K-means distance:** The report names no distance. This entry assumes squared Euclidean distance.
- **Mixture covariance:** The report names no covariance form. This entry assumes full covariances and names the simpler forms where they matter.
