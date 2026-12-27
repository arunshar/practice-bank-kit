# a177: Paper reading round, answer bank

The report gives only the format of this round. It does not name the paper or the questions. Every question, number and worked case below was written for this bank as practice, unless the text says otherwise.

**Approach:** Read for the main claim, then test whether the evidence supports it. Prepare a 2-minute summary, one derivation, three weaknesses and two next experiments. Keep two behavioral stories ready for the second part.

## Plan for the 48 hours

| Block | Time | Output |
|---|---|---|
| First pass | 1 hour | The claim in one sentence, from the abstract, figures and conclusion |
| Second pass | 3 hours | The method redrawn from memory, with every symbol defined |
| Math pass | 2 hours | The central equation derived on paper and checked on a tiny case |
| Evidence pass | 2 hours | A table that maps each claim to its figure or table |
| Background pass | 2 hours | Notes on the two or three prior works that matter most |
| Critique pass | 1 hour | Three weaknesses, each with an experiment that would settle it |
| Rehearsal | 2 hours | The 2-minute and 10-minute versions spoken aloud, twice each |
| Behavioral | 2 hours | Two full stories and one spare, spoken aloud |

This is about 15 hours of work, so it leaves time to sleep. If you have less time, protect the math pass and the rehearsal.

## Plan for the 60 minutes

| Minutes | What you do |
|---|---|
| 0 to 2 | Confirm the format and ask whether the interviewer wants a summary first |
| 2 to 4 | Give the 2-minute summary |
| 4 to 14 | Explain the method and the central equation |
| 14 to 24 | Discuss the evidence and its limits |
| 24 to 34 | Discuss extensions, cost and use |
| 34 to 57 | Answer behavioral questions |
| 57 to 60 | Ask your own question |

If the behavioral part comes first, move the same blocks and keep their lengths.

## The 2-minute summary

Use six sentences, one for each item:

1. **Problem:** The task and who needs it.
2. **Gap:** The specific failure of earlier methods.
3. **Idea:** The one change that the paper makes.
4. **Evidence:** The strongest result, with its number, dataset and baseline.
5. **Limit:** The most serious weakness.
6. **Verdict:** What you believe now that you did not believe before reading.

**Practice version on LoRA:** "Full fine-tuning of a large language model updates every weight, so each task needs its own full copy. Earlier adapter methods save parameters, but they can add inference latency. LoRA freezes the weights and learns a low-rank update to chosen matrices. The paper reports quality close to or better than full fine-tuning on several models, with a small share of the trainable parameters. The best rank depends on the task, and the paper gives a hypothesis for low rank rather than a proof. I now believe that many fine-tuning updates need far fewer degrees of freedom than the model has."

## Concepts

### 1. Finding the main claim

**One-breath answer:** I write the claim as "method M improves metric Y over baseline B under condition C, because of mechanism Z." Then I look for one piece of evidence for the effect and a separate one for the mechanism.

**Math:** The effect claim is about a difference in expected scores over data $D$ and seeds $s$:

$$
\Delta = \mathbb{E}_{D,s}\left[Y_M(D,s) - Y_B(D,s)\right] > 0
$$

**Intuition:** Many papers prove that the method works and only suggest why it works. These are two claims, and each one needs its own evidence.

**Next follow-up:** "Which claim is weakest here?" It is usually the mechanism claim. A benchmark table supports the effect, but only an ablation or a controlled probe supports the reason.

### 2. Explaining the central equation

**One-breath answer:** I define each symbol and its shape, say what each term rewards or punishes, and then check a limit where I know the answer.

**Math:** LoRA replaces a frozen weight $W_0 \in \mathbb{R}^{d_{out} \times d_{in}}$ with

$$
W = W_0 + \frac{\alpha}{r} B A, \qquad B \in \mathbb{R}^{d_{out} \times r}, \; A \in \mathbb{R}^{r \times d_{in}}
$$

The trainable count falls from $d_{out} d_{in}$ to $r(d_{out} + d_{in})$. With $d_{out} = d_{in} = 4096$ and $r = 8$, it falls from 16,777,216 to 65,536, which is 0.39%.

**Intuition:** The update can move the weights only along $r$ directions. This restriction saves memory, and it also limits what the update can express.

**Next follow-up:** "Why does $B$ start at zero while $A$ is random?" Let $G = \partial L / \partial W$ and $c = \alpha / r$. The gradients are

$$
\frac{\partial L}{\partial B} = c\, G A^\top, \qquad \frac{\partial L}{\partial A} = c\, B^\top G
$$

With $B = 0$, the model starts exactly at the pretrained weights, and $B$ still gets a nonzero gradient. If both matrices were zero, both gradients would be zero and nothing would train.

### 3. Checking a derivation or a proof

**One-breath answer:** I list the assumptions first, test the result on a special case, and ask whether the experiments satisfy the assumptions.

**Math:** Scaled dot-product attention is a good drill. Assume that the entries of $q$ and $k$ are independent with mean 0 and variance 1. Then

$$
\operatorname{Var}(q^\top k) = \sum_{i=1}^{d} \operatorname{Var}(q_i k_i) = d
$$

Dividing by $\sqrt{d}$ brings the variance back to 1, so the softmax does not start out saturated.

**Intuition:** The assumptions tell you where the result can fail. Here, trained queries and keys are not independent, so the argument explains the start of training better than the end.

**Next follow-up:** "What if you cannot follow a proof?" I say exactly which step I could not verify, state what I checked numerically, and explain what the paper loses if that step is wrong.

### 4. Judging whether a gain is real

**One-breath answer:** I compare the gain with its uncertainty. I use a paired test when both methods run on the same items, and I ask for several seeds.

**Math:** The standard error of one accuracy $p$ on $n$ items is

$$
SE = \sqrt{\frac{p(1-p)}{n}}
$$

For $p = 0.80$ and $n = 500$, this is 0.018, so the 95% interval is about $\pm 3.5$ points. For paired results, let $b$ and $c$ be the items that only one method gets right. McNemar's statistic is

$$
z = \frac{b - c}{\sqrt{b + c}}
$$

In the practice case, $b = 40$ and $c = 25$, so $z = 1.86$ and the two-sided $p$ value is about 0.06. The exact binomial version of the test gives about 0.08, so the conclusion is the same.

**Intuition:** Items that both methods get right or wrong say nothing about which is better. Only the 65 disagreements carry information.

**Next follow-up:** "So is the claim false?" No. The data are consistent with a real gain of 3 points and also with no gain. The 95% interval on the paired difference runs from about $-0.1$ to $6.1$ points. I would ask for more test items and more seeds.

### 5. Seeds and run-to-run noise

**One-breath answer:** Test-set error and seed error are different sources of noise. A large test set does not fix a result that comes from one lucky seed.

**Math:** To detect a true gap $\delta$ with seed standard deviation $\sigma$, at 5% two-sided error and 80% power, each method needs about

$$
n \approx \frac{2(1.96 + 0.84)^2 \sigma^2}{\delta^2} \approx \frac{16\,\sigma^2}{\delta^2}
$$

If $\sigma = \delta = 0.5$ points, each method needs about 16 seeds.

**Intuition:** A gap the size of the noise needs many runs. A gap four times the noise needs very few.

**Next follow-up:** "Nobody can train a large model 16 times. What then?" I would estimate the seed noise on a smaller model, report several seeds for the cheap ablations, and look for the same sign of effect across many datasets.

### 6. Fair baselines and tuning budget

**One-breath answer:** I check that each baseline had the same data, compute and number of tuning trials. A method that is tuned more will look better even if it is no better.

**Math:** Suppose that $k$ configurations are equally good and their measured scores have independent noise of size $\sigma$. The best one looks better than the truth by

$$
\mathbb{E}\left[\max_{i \le k} \epsilon_i\right] \approx \sigma \sqrt{2 \ln k} \quad \text{for large } k
$$

The formula overestimates for small $k$. A simulation for $k = 20$ gives $1.87\sigma$. With $\sigma = 0.5$ points, 20 trials against 1 trial creates a false gain of about 0.93 points when the scores are chosen and reported on the same set.

**Intuition:** The best of 20 attempts benefits from luck, and the best of 1 attempt does not.

**Next follow-up:** "How should the paper fix it?" It should give every method the same search budget, select on a validation set, and report once on the test set. A plot of best score against number of trials shows the comparison at every budget.

### 7. Ablations

**One-breath answer:** An ablation removes one part and retrains, so it tests whether that part causes the gain. I look for the part that the paper names as its idea and check that this exact part was removed.

**Math:** Two parts can interact. With scores $Y_{00}, Y_{10}, Y_{01}, Y_{11}$ for neither, first, second and both parts, the interaction is

$$
I = Y_{11} - Y_{10} - Y_{01} + Y_{00}
$$

For scores 70, 72, 73 and 78, the interaction is 3. The parts add 2 and 3 points alone, but together they add 8.

**Intuition:** Removing parts one at a time from the full method misses this. It credits the shared 3 points to both parts.

**Next follow-up:** "Which ablation do reviewers forget?" They forget the control for capacity or compute. If the new module adds parameters, compare it with a plain baseline that has the same number of parameters.

### 8. Leakage and contamination

**One-breath answer:** I ask whether any test information reached training, through duplicate items, shared entities, time order or web text that holds the benchmark.

**Math:** Let a share $c$ of the test items be memorized with accuracy $m$, and let $a$ be the clean accuracy. The observed score is $(1-c)a + cm$, so

$$
a = \frac{\text{observed} - c\,m}{1 - c}
$$

With an observed score of 0.70, $c = 0.10$ and $m = 0.95$, the clean accuracy is 0.672. The contamination added about 2.8 points.

**Intuition:** A small leak can be as large as the gain that a paper reports.

**Next follow-up:** "How would you test for it?" I would search for near duplicates between train and test, score items written after the training cutoff, and compare performance on original and reworded items. For spatial or time data, I would split by region or by date because random splits leave close neighbors on both sides.

### 9. Metrics and what they hide

**One-breath answer:** I check that the metric matches the claim, then I ask for the result by subgroup, because an average can hide a failure.

**Math:** With prevalence $\pi$, true positive rate $TPR$ and false positive rate $FPR$, precision is

$$
\text{Precision} = \frac{\pi\, TPR}{\pi\, TPR + (1 - \pi)\, FPR}
$$

With $\pi = 0.01$, $TPR = 0.90$ and $FPR = 0.05$, precision is only 0.15.

**Intuition:** A detector can have a strong ROC curve and still send mostly false alarms when the event is rare.

**Next follow-up:** "What would you report instead?" For rare events, I would report the precision-recall curve and precision at the alert volume that the team can review.

### 10. Cost and scaling

**One-breath answer:** I separate training cost, inference latency and memory. Then I ask whether the gain survives when the baseline gets the same compute.

**Math:** If a method speeds up a share $f$ of the runtime by a factor $s$, the total speedup is

$$
S = \frac{1}{(1 - f) + f / s}
$$

A 5 times speedup on 60% of the runtime gives $1 / (0.4 + 0.12) = 1.92$ overall. Even an infinite speedup of that part gives only 2.5.

**Intuition:** Papers often report the speedup of one kernel. Users feel the end-to-end time.

**Next follow-up:** "Does LoRA reduce inference cost?" It does not reduce it. After you merge $\frac{\alpha}{r}BA$ into $W_0$, the inference cost equals the original model. If you serve many adapters without merging, each one adds a small extra multiply.

### 11. Limits and failure cases

**One-breath answer:** I name the condition that the method depends on, describe an input that breaks it, and say which signal would show the failure in practice.

**Math:** Accuracy on rare events is a useful case. Let $\pi$ be the share of positive cases. A model that always answers "negative" has

$$
\text{accuracy} = 1 - \pi, \qquad \text{recall} = 0
$$

With $\pi = 0.01$ the accuracy is 0.99, although the model finds nothing.

**Intuition:** The metric depends on the class balance. A paper that reports only accuracy on such data has not shown that the method works.

**Next follow-up:** "Which signal would show this failure in practice?" Recall and precision at the operating threshold would show it, and so would a comparison with the constant baseline.

### 12. Reproducing the main result

**One-breath answer:** I reproduce the smallest experiment that could prove the main claim wrong. I match the baseline first, then I add the new part.

**Math:** Set the pass rule before running. For $n$ paired seeds with mean gain $\bar{d}$ and standard deviation $s_d$, the interval is

$$
\bar{d} \pm t_{0.975,\,n-1} \frac{s_d}{\sqrt{n}}
$$

For gains of 0.6, 0.2, 0.9, $-0.1$ and 0.4 points, the mean is 0.40 and the interval is $\pm 0.47$. Five seeds do not confirm this gain.

**Intuition:** If your baseline does not match the paper's baseline, a later difference tells you nothing about the method.

**Next follow-up:** "Your number is lower than the paper's. What do you check?" I check the data split and preprocessing, then the evaluation script, then the learning rate schedule and batch size, and then the precision and library versions. I change one item at a time and contact the authors with a minimal example.

### 13. Proposing an extension

**One-breath answer:** I pick a weakness from the paper, state a hypothesis that can fail, and give the cheapest experiment that tests it.

**Math:** I rank ideas by expected value per unit of cost, where $p$ is the chance of success, $V$ the value and $C$ the cost:

$$
\text{score} = \frac{p\,V}{C}
$$

The numbers are rough guesses, and they are useful mainly for ordering the ideas.

**Intuition:** "Try it on more data" is a weak extension. "The gain should vanish when the update truly needs high rank, so I will build such a task" can teach us something either way.

**Next follow-up:** "What would you do in three months?" I would spend two weeks on the baseline, four weeks on the one test that could end the idea, and the rest on scale and writing. I would stop after week six if the test fails.

### 14. Use at Amazon

**One-breath answer:** I start from the customer problem, name the current solution, and say which measured result would justify a launch test.

**Math:** The idea is worth shipping only if the net value is positive:

$$
\text{net} = N \cdot \Delta_{\text{value}} - N \cdot \Delta_{\text{serving cost}} - C_{\text{build}}
$$

Here $N$ is the number of requests, and the two changes are measured per request.

**Intuition:** A gain on a public benchmark is a reason to run a test. It is not a reason to launch.

**Next follow-up:** "How would you test it?" I would run an offline test on internal data, then a shadow run that checks latency, and then an A/B test with one main metric and guardrail metrics that are fixed in advance.

### 15. Giving a verdict

**One-breath answer:** I give a clear decision, the best reason for it, the best reason against it, and the evidence that would change my mind.

**Math:** Bayes' rule in odds form keeps the verdict honest:

$$
\frac{P(H \mid E)}{P(\neg H \mid E)} = \frac{P(E \mid H)}{P(E \mid \neg H)} \cdot \frac{P(H)}{P(\neg H)}
$$

If the reported table would be almost as likely without a real effect, the ratio is near 1 and my belief should hardly move.

**Intuition:** Interviewers test judgment here. Pure praise sounds shallow, and pure criticism sounds careless.

**Next follow-up:** "The interviewer disagrees with you. What now?" I restate their point, say which evidence would separate the two views, and change my mind openly if they show it. I hold my view politely if they do not.

## Answer to the practice case

The table does not yet support the claim. The paired test gives $z = 1.86$ and $p \approx 0.06$, which misses the usual 5% level. The method also had 20 tuning trials against 1 for the baseline, and each method has only one seed. The tuning gap can create a false gain by itself.

**Next experiment:** I would give both methods 20 trials on a validation set. Then I would run at least five seeds each and compare them once on a larger test set. I would fix the test and the pass rule before the runs start.

## Rapid-fire questions

1. **What do you read first?** I read the abstract, the figures and the conclusion, and then I write the claim in one sentence.
2. **What is the difference between a claim and a contribution?** A claim is a statement that can be false. A contribution is what the paper adds, such as a method, a dataset or a proof.
3. **What does an ablation show?** It shows the effect of removing one part while the rest stays fixed.
4. **Why is a paired test stronger?** It removes the variation that both methods share, such as hard items.
5. **What does $p = 0.06$ mean?** If there were no true difference, a result at least this extreme would appear about 6% of the time.
6. **Does $p > 0.05$ prove no effect?** It does not. It may only mean that the study was too small.
7. **What happens with 20 independent tests at the 5% level?** The chance of at least one false positive is $1 - 0.95^{20} = 0.64$.
8. **What is the Bonferroni fix for those 20 tests?** Use a level of $0.05 / 20 = 0.0025$ for each test.
9. **Standard deviation or standard error?** The deviation describes the spread of runs. The error describes the uncertainty of the mean, and it shrinks with $\sqrt{n}$.
10. **What should an error bar caption say?** It should say what varies, how many runs there were, and whether the bar is a deviation, an error or an interval.
11. **What is the danger of a single benchmark?** The method may fit the quirks of that dataset and fail elsewhere.
12. **What is a strong baseline?** It is the best simple method, tuned with the same budget as the new one.
13. **What is distribution shift?** The test data come from a different distribution than the training data, so past accuracy may not hold.
14. **How do you spot a cherry-picked figure?** The text does not say how the examples were chosen. I ask for random samples and failure cases.
15. **When is a negative result useful?** It is useful when the test had enough power to find the effect.
16. **What does "state of the art" leave out?** It leaves out cost, noise, tuning effort and how close the baselines are.
17. **What is an oracle result?** It uses information that is not available in practice, so it gives an upper bound.
18. **What is the risk of an LLM judge?** It can prefer longer answers, the first position or its own style, so check it against human labels.
19. **How do you explain a method to a non-expert?** Give the problem, one analogy, one number and one limit.
20. **What if you do not know the answer?** Say so, reason from what you do know, and name the check that would settle it.

## Mistakes that lose this round

- You retell the paper section by section and never state a view.
- You list generic weaknesses, such as "needs more data," without an experiment that would settle them.
- You criticize the paper for something that its appendix already answers.
- You use a term from the paper that you cannot define.
- You spend all of your preparation on the paper and arrive without behavioral stories.

## Pre-interview checklist

- [ ] I can state the claim in one sentence.
- [ ] I can write the central equation from memory and define each symbol.
- [ ] I have read the appendix and the experimental setup.
- [ ] I know the two or three closest prior works and how each differs.
- [ ] I have three weaknesses, and each one has an experiment.
- [ ] I have rehearsed the 2-minute summary aloud.
- [ ] I have two behavioral stories and one spare.
- [ ] I have asked the recruiter about slides, notes and AI use in preparation.
