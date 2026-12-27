# w043: Spoken check of training and evaluation basics

**Metadata:** kind ml-fundamentals | topic deep learning basics | roles MLE, RS | level senior loops, with L5+ mentioned | round part of the 60 minute onsite deep dive | reported May 2026 | mentions 2 (a floor chosen for a "Low" frequency band) | difficulty medium

**Source:** a reported Waymo interview (May 2026)

## Problem

You are in the project deep dive, and the interviewer turns from your project to the theory behind it. The conversation is spoken, and you may sketch on a whiteboard or in a shared document. The interviewer picks topics from the areas you claim on your resume.

You must be able to derive a loss, justify its design, choose evaluation metrics, debug a bad run and explain which alternatives you rejected. The reported topics fall into five groups.

1. **Losses:** Derive and compare softmax cross-entropy, mean squared error (MSE), focal loss and contrastive losses.
2. **Optimization:** Compare SGD with momentum against Adam, and explain weight decay and learning-rate warmup.
3. **Regularization:** Explain dropout, weight decay, data augmentation and early stopping.
4. **Evaluation:** Explain precision, recall and F1. Explain calibration through expected calibration error (ECE) and reliability diagrams. Explain two distances between distributions, which are Kolmogorov-Smirnov (KS) and Wasserstein.
5. **Data problems:** Recognize and fix data leakage, label noise, train-test contamination, confounded ablations and a shift between training and evaluation data.

## Examples

The source shows no example questions. The bank wrote the prompts below for practice, and nobody reported them.

| Group | Practice prompt | Data |
|---|---|---|
| Losses | Compute the softmax cross-entropy and its gradient for the logits. | logits (2, 1, 0), true class is the first |
| Losses | Compare cross-entropy with focal loss at focusing parameter 2. | probability of the true class 0.9, 0.5 and 0.1 |
| Optimization | Find the size of the first Adam step, with and without bias correction. | constant gradient 5, then constant gradient 0.01 |
| Regularization | Find the mean and variance of one unit under inverted dropout. | activation $a$, keep probability $q$ |
| Evaluation | Compute precision, recall and F1. | 80 true positives, 20 false positives, 40 false negatives |
| Evaluation | Compute ECE. | 60 predictions with confidence 0.95 and accuracy 0.85, and 40 with confidence 0.65 and accuracy 0.70 |
| Evaluation | Compute KS and Wasserstein-1 from A to B, then from A to C. | A = {0, 1, 2}, B = {3, 4, 5}, C = {10, 11, 12} |
| Data problems | Say what is wrong with the split and fix it. | frames from one drive are divided at random between train and test |

## Constraints

- The source gives no formal constraints.
- The full round lasts 60 minutes, and this check is only one part of it.
- The round has no formal slide deck.
- The interviewer leads and may interrupt every one to three minutes.

## Variants

- **Topic choice:** The interviewer selects topics from your stated areas, so two candidates can get different questions.
- **Derivation form:** You derive a result at the whiteboard, such as the gradient of softmax cross-entropy.
- **Design form:** You explain how you chose the loss or metric in your own project.
- **Debugging form:** You explain how you found the cause of a bad run or a result that looked too good.
- **Senior form:** At L5 and above, the round also covers who made each decision, which trade-offs were rejected and what you would change.

## Follow-ups

1. Why did you choose X over Y? The interviewer can repeat this question through about five levels of detail.
2. Which alternatives did you consider, and why did you reject them?
3. What did the ablation show, and did only one factor change?
4. What failed, and how did you find the cause?
5. What would you do differently now?

## Assumptions

1. **Exact questions:** The source lists topics and no wording. The answer bank therefore covers every listed topic, plus the loss design, debugging and rejected alternatives that the page names.
2. **Length:** The source gives no time for this part. Practice with 15 to 20 minutes, and allow about 60 to 90 seconds for a first answer.
3. **Format:** The check is spoken with a sketch, so no code is required and this entry has no tests.
4. **Contrastive loss:** The source gives no specific form. The answer uses InfoNCE as the main form and mentions the pairwise margin loss.
5. **Adam and weight decay:** "Weight decay" means decoupled weight decay (AdamW) unless the text says L2 penalty.
6. **ECE:** The answer uses top-label ECE with binned confidence, and it states the binning choice each time.
7. **Wasserstein:** The answer uses the order-1 distance in one dimension unless it says otherwise.
8. **Shift:** The source names shift at evaluation time. The answer covers covariate shift, label shift and concept shift.
9. **Two similar data problems:** The answer uses "leakage" for features that carry target information unavailable at prediction time. It uses "contamination" for test examples, or near copies, that influence training or model selection. Many people call both leakage.
