# l078: Out-of-date job posts on LinkedIn

**Metadata:** kind ml-fundamentals | topic evaluation and experiment design | roles SWE | level Senior, application track | round onsite host manager interview | reported month Aug 2026 | difficulty untagged | mentions 1

**Source:** a reported LinkedIn interview (Aug 2026).

## Problem

You are in the host manager round with an Engineering Manager. The manager then adds one open question.

Some job posts on LinkedIn are out of date. How would you solve this problem?

The report gives only this one-line prompt. A separate trends report files the question under product analytics and metrics, so expect to talk about measurement as well as engineering.

## Examples

The source shows no examples.

## Constraints

- The source gives no data sizes, latency targets, policies or available signals.
- The question was an extra one inside a project round, so plan for a short discussion. A target of 10 to 15 minutes is a practice choice and was not reported.
- The answer is spoken. The source mentions no code for this question.

## Variants

The source reports no variants. These practice variants were written for this bank:

- **Metric only:** Define one metric that tells the company whether job posts are getting fresher.
- **Model only:** Build a model that predicts whether an open post is still a real opening.
- **System only:** A post was closed in the employer's own hiring system. Get it out of search, recommendations and alert emails quickly.
- **Never-ending posts:** Some employers keep one post open all year because they hire for the role all the time. Handle them fairly.

## Follow-ups

The source reports no follow-ups. These practice follow-ups were written for this bank, and answer.md answers each one:

1. How do you know that a post is stale when nobody tells you?
2. What share of posts is stale today, and how would you estimate it without labels for every post?
3. Why not close every post after 30 days?
4. When do you ask the poster, and when do you act without asking?
5. What do you do about a poster who always answers that the job is still open?
6. How would you run the experiment when applicants compete for the same jobs?
7. The stale rate fell after launch. How could that still be bad news?
8. How do you keep getting labels after the system starts removing posts?

## Assumptions

- **Meaning and goal:** The source does not define "out of date" and states no goal. Defining both is part of your answer, and the bank's choices are in answer.md.
- **Post sources:** This entry assumes that some posts are typed in by a poster and others arrive from an employer feed or hiring system.
- **Signals:** The source lists none. Ask the interviewer which data exist and what the privacy rules allow.
- **Numbers:** Every number about job posts in answer.md is made up for practice. None is a LinkedIn figure.
- **Depth:** The source shows one line, so the expected depth is unknown. The answer opens with a short spoken version and then gives detail for each concept.
- **Kind of round:** It is treated as a product case with measurement and light modeling, because the trends report lists product analytics and metrics.
- **Month:** Aug 2026 is the month of the report. The interviews may have started a few weeks earlier.
