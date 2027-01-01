# w084: Evaluation platform that combines human raters and LLM judges

**Metadata:** kind ml-system-design | topic ML system design | roles SWE, MLE | level not stated | round onsite system design, 60 minutes | reported month Jan 2026 | mentions 1 | difficulty hard | frequency label: single report

**Source:** a reported Waymo interview (Jan 2026). The question was last asked in Jan 2026, and the source lists one related report dated Apr 2026. The source gives the inputs, the two groups of evaluators, the outputs and the operational needs. It gives no volumes, prices or example items. Its topic tags are ML system design, evaluation, LLM, data cleaning, ranking and calibration.

## Problem

Teams produce a steady stream of model outputs, and each output must be graded against a written rubric. Design the platform that does the grading.

Two groups of evaluators are available:

- **Human raters:** They are paid. They have different skill levels, a limited number of items per hour and working hours in different time zones.
- **LLM judges:** A language model gives the grade. It is cheaper and faster than a person, and it is less reliable.

**Output per item:** The platform returns a score or a distribution over scores, a confidence, and a record of how the score came about.

**Operational needs:**

1. A batch has a maximum cost.
2. There is a target for the time until a result is ready.
3. There is a target for the number of items per day.
4. Hard items can go to people, and easy items can go to an LLM judge.

Cover how an item finds its evaluator, how several scores become one, how the LLM judge is checked against human reference scores, and how work passes from one group to the other.

The source says that the interviewer came from a labeling platform. It expects the deep questions on calibration and on the quality of human raters.

## Examples

The source shows no examples. These were made for this bank.

**Example 1 (one item):** The rubric asks whether a summary is faithful to its text, on a scale from 1 to 5. Three judge calls return 4, 4 and 2. A skilled rater returns 2 and marks an invented date. Say what the platform reports.

**Example 2 (a batch):** A batch has 100,000 items and may cost at most $25,000. One human rating costs $1.50, and one judge call costs $0.008. Say how many items can go to people.

**Example 3 (agreement):** People pass 80% of the items. The judge also passes 80%, and it agrees with the people on 85% of the items. Say whether this is good.

## Constraints

The source gives no numbers. Ask for them, or use the assumptions below.

## Variants

The source names two rubrics as preparation. Explain how one platform handles both:

1. **Summary quality:** The score is a matter of degree, and raters disagree for good reasons.
2. **Factual correctness:** The score is right or wrong, and the evaluator needs access to sources.

This practice version was written for this bank:

3. **Comparison of two outputs:** The evaluator picks the better of two answers and gives no score.

## Follow-ups

The source names the topics of items 1 to 4. The wording and the other items are ours.

1. How do you know that the LLM judge is still good enough this week?
2. How do you find raters who do not do the work carefully?
3. The judge prefers long answers, or answers from one model family. What do you do?
4. The rubric changes. What happens to the old scores?
5. The budget is cut in half. What changes?
6. Two skilled raters disagree. Who is right?
7. Can the same model family be judge and candidate?
8. When would you drop the human raters entirely?

## Assumptions

Each number is a choice made for practice. None comes from the source or from Waymo, except where it says so.

- **Volume:** 100,000 items per day over 20 rubrics.
- **Human rating:** It takes 3 minutes and costs $30 per hour, so $1.50. A rater works 6 productive hours per day.
- **Judge call:** It uses 2,500 input tokens and 300 output tokens. At $2 and $10 per million tokens, it costs $0.005 + $0.003 = $0.008. These prices are invented for the exercise.
- **Judge calls per item:** 3.
- **Critical items:** 1% of the items are critical and always need 3 human raters.
- **Reference set:** Each rubric has about 500 items with trusted human scores. The source gives this size.
- **Time:** 95% of judge-only results are ready within 10 minutes. 95% of the items that need a person are ready within 8 hours, and critical ones within 24 hours.
- **Cost:** The limit is $0.25 per item on average.
