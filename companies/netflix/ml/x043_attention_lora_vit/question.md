# x043: Attention, LoRA, optimizers and vision transformers

**Kind:** ml-fundamentals | **Topic:** attention and Transformers | **Roles:** Machine Learning Research Intern | **Level:** intern | **Round:** technical phone interview | **Reported month:** Feb 2026 | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Netflix interview (Feb 2026).

## Problem

This is a spoken technical screen, and the report mentions no coding. The call has three parts:

1. **Research project:** You discuss one of your research projects for 30 minutes.
2. **Concept questions:** The interviewer asks the seven questions below.
3. **Your questions:** You have 10 minutes at the end to question the interviewer.

The seven concept questions are:

1. How does self-attention work?
2. Why does attention divide its scores by the square root of the dimension?
3. What is LoRA, and what does it give you?
4. Why does LoRA need less GPU memory?
5. How do the Adam and SGD optimizers differ?
6. What are the strengths and weaknesses of a vision transformer (ViT) compared with a CNN?
7. What determines the right patch size for a ViT?

## Examples

The report gives no examples, numbers or formulas.

## Constraints

- The project discussion takes 30 minutes and the closing questions take 10 minutes.
- The report does not give the length of the concept part or of the whole call.
- The report does not say how deep each answer had to go.

## Variants

The report gives no variants. The trend guide lists the same set once, with the research intern role, the square root scale and GPU memory as its keywords.

## Follow-ups

The report gives no separate follow-ups. Questions 2 and 4 already act as follow-ups to questions 1 and 3, because each one asks for the reason behind the idea before it. The follow-ups in `answer.md` are practice questions written for this bank.

The candidate did not pass, and the report gives no reason.

## Assumptions

1. **Call length:** The call lasts 60 minutes, so about 20 minutes remain for seven questions. That leaves a little under 3 minutes for each one.
2. **Answer depth:** The first answer takes 30 to 45 seconds. The math comes next if the interviewer wants it.
3. **The dimension in question 2:** The question does not say which dimension it means. Your answer should name the exact size.
4. **LoRA memory:** The question is about training memory. Memory for serving is covered as a follow-up.
5. **SGD:** The comparison covers plain SGD and SGD with momentum. AdamW is included because it is the common form of Adam in practice.
6. **ViT and CNN:** ViT means the plain model with fixed square patches and global attention. CNN means a residual network such as ResNet.
7. **Patch size:** Patches are square and do not overlap, unless the answer says so.
9. **AI tools:** No report says that they are allowed, so the candidate uses none.
