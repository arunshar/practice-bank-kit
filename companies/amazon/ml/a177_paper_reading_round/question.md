# a177: Paper reading round

**Metadata:** kind ml-fundamentals | topic experiment design and paper critique on the spot | roles RS and MLE | level Foundational AI Research (FAR) and premium-tier loops | round paper read, 60 min | reported month not tagged | mentions 1 (single report) | difficulty hard

**Source:** a reported Amazon interview (month not tagged). Only a short summary was available.

## Problem

You receive a research paper 48 hours before the interview. You read it on your own and prepare to discuss it.

The interview slot lasts 60 minutes and has two parts:

1. **Technical discussion:** You discuss the paper with the interviewer for about 30 to 35 minutes.
2. **Behavioral questions:** You answer behavioral questions for about 20 to 25 minutes.

The report labels the round as a deep dive that tests ML knowledge and presentation. It does not name the paper, and it does not list the questions that were asked.

## Examples

The report gives no examples. The case below is practice data written for this bank, and it does not come from an interview.

**Practice case:** A paper claims that method M beats baseline B on one test set of 500 items.

| Item | Value |
|---|---|
| Accuracy of M | 0.83 |
| Accuracy of B | 0.80 |
| Items that only M gets right | 40 |
| Items that only B gets right | 25 |
| Configurations tried for M | 20 |
| Configurations tried for B | 1 |
| Seeds per method | 1 |

**Task:** Say in two minutes whether the table supports the claim, and name the one experiment that you would ask for next.

## Constraints

- The preparation window is 48 hours.
- The slot is 60 minutes, with 30 to 35 minutes technical and 20 to 25 minutes behavioral.
- The two parts add up to between 50 and 60 minutes, so introductions and your own questions may have little time.
- The report does not say whether slides, notes or a printed copy are allowed.
- The report does not give the length, the field or the age of the paper.

## Variants

The report shows no variants. These practice variants were written for this bank:

- **Interviewer-led:** The interviewer asks questions from the first minute, and you never give a full summary.
- **Presenter-led:** You present for about 10 minutes and then take questions.
- **Unfamiliar field:** The paper sits outside your research area, so you must say which background you had to learn.
- **Weak paper:** The paper has a real flaw, and the discussion tests whether you find it without being told.

## Follow-ups

The report shows no follow-ups. These likely questions were written for this bank, and answer.md answers each one:

1. What is the paper's main claim, and which result supports it best?
2. Derive or explain the central equation. What breaks if you remove one term?
3. Is the improvement larger than the noise?
4. Were the baselines tuned as carefully as the new method?
5. Which ablation is missing?
6. Could the test data have leaked into training?
7. What does the method cost in training and at inference?
8. Where would the method fail, and how would you detect that?
9. How would you reproduce the main result with a small budget?
10. What would you do next if you had three months?
11. How would this help an Amazon product?
12. Would you accept this paper, and what would change your mind?

## Assumptions

- **Paper not named:** The answer teaches a method that works for any empirical ML paper. It uses LoRA and GRPO as worked cases because both are listed as Amazon topics elsewhere in this bank.
- **Format not stated:** Prepare for both the interviewer-led and the presenter-led variants. The default is a 2-minute spoken summary followed by questions.
- **Slides not stated:** Ask the recruiter. If there is no answer, bring one page of notes and no slides.
- **Order not stated:** Assume that either part can come first. Most reported Amazon rounds open with the behavioral questions.
- **AI tools during preparation not stated:** Ask the recruiter for the rule. Reports say that AI tools are not allowed in live onsite rounds, so practice without them.
- **Level not stated:** The listing names FAR and premium-tier loops only. Prepare at research scientist depth.
- **Meaning of FAR:** The report expands FAR as Foundational AI Research. Amazon also has a public team called Frontier AI and Robotics that uses the same letters. That second name comes from general knowledge, so ask the recruiter which team your loop is for.
- **"Premium-tier" not defined:** Treat it as a loop with a higher bar than usual, and ask the recruiter whether your loop has this round.
- **Behavioral topics not stated:** Prepare two full stories and one spare. Pick stories that show careful analysis, learning and disagreement.
