# u087: Switchback experiment design

- **Kind:** ml-fundamentals
- **Topic:** evaluation and experiment design
- **Roles:** Scientist roles. The source tags the question for research scientists, data scientists and machine learning engineers.
- **Level:** Scientist II
- **Round:** onsite, 60 minutes, reasoning without code
- **Reported month:** Jan 2026. A trend guide from Nov 2026 also tells Machine Learning Engineer candidates to prepare the topic.
- **Mentions:** 1. The frequency label is "single report".
- **Difficulty:** untagged
- **Source:** a reported Uber interview (Jan 2026)

## Problem

Pick a metric for a ride marketplace, for example the arrival time estimate (ETA) or the share of app sessions that end in a ride. Design an experiment that measures the causal effect of a change on the whole marketplace.

The reported round covers these parts:

1. **Metric:** Define the metric precisely. Speed and precision count here, and candidates failed after they spent more than five minutes on the definition. The source says that candidates with an economics or data science background have an advantage here.
2. **Framework:** Choose between a user-level A/B test and a switchback, and give the reason. A switchback test gives a whole region one policy for a block of time. It then assigns a policy again for the next block.
3. **Treatment:** Describe the treatment arms. A continuous treatment needs a grid of values.
4. **Rollout:** Give the phases of the rollout, and name what triggers a rollback.
5. **Guardrails:** Name the metrics that must not get worse.
6. **Reading the result:** Give a confidence interval and explain what it says. Discuss several metrics tested at once.

**Switchback details (this bank's own list):** When your choice is a switchback, be ready to cover these parts too.

1. **Need:** Say why an ordinary user-level A/B test fails here, and what quantity you want to estimate.
2. **Unit:** Choose the region and the length of a time block.
3. **Carryover:** Explain how one block affects the next one, and how a washout period helps.
4. **Randomization:** Say how you assign blocks to treatment and control.
5. **Analysis:** Give the estimator and a standard error that respects the clusters.
6. **Power:** Work out how long the test must run.
7. **Choice:** Say when a switchback is the right design and when another design is better.

## Examples

These values come from the source:

| Item | Value |
|---|---|
| A ratio metric | rides divided by sessions |
| A grid for a continuous treatment | ETA multiplier of 0.8, 1.0 and 1.2 |
| Rollout phases | 1%, then 10%, then 50% |
| Confidence level | 95% |
| Guardrails | driver income, rider cancellations |

This practice scenario is made up for the drill, and its numbers are not Uber data.

| Item | Value |
|---|---|
| Change | a new dispatch rule that matches riders with drivers |
| Regions | 20 cities |
| Length of test | 14 days |
| Block length | 4 hours |
| Region-blocks | 20 x 14 x 6 = 1,680 |
| Noise in a block mean after adjustment | 6 percent of the average |
| Carryover | about 30 minutes after each switch |
| Primary metric | completed trips per open request |

A good answer states the smallest effect that this plan can detect. It also states the size of the carryover bias with and without a washout.

## Constraints

- The answer is spoken, with formulas on a board. The round has no code.
- The round lasts 60 minutes. Plan a five-minute main answer, because the interviewer spends the rest on questions.
- State every assumption about carryover and movement between regions, because the design depends on both.
- Randomization happens at the region-block level in a switchback, so the analysis cannot treat trips as independent.

## Variants

The source names two choices of metric, and the other variants were added for practice:

- **ETA or session conversion (source):** The same round can start from either metric.
- **Product surface:** Test a change that does not touch shared supply, such as a new layout of the home screen.
- **Pricing:** Test a new surge pricing rule, where riders can notice that prices change between blocks.
- **Delivery:** Test a batching rule for food delivery, where orders last longer and carryover is longer.
- **One city:** Design the test when only one city is available.
- **Read a flawed test:** A teammate alternated the policy every hour and computed the error over trips. Find the problems.

## Follow-ups

The first three come from the source:

1. Why not use a plain A/B test?
2. The effect shows at the 90% interval but not at the 95% interval. What do you do?
3. What is your guardrail metric?

These are likely ones, and `answer.md` answers each of them:

4. How large can the bias of a user-level test be? Give a numeric example.
5. How do you choose the block length from data?
6. Is it better to drop the washout data or to model the carryover?
7. Why is strict alternation risky?
8. Why does a trip-level standard error fail, and what do you use with few regions?
9. The required test is too long. How do you shorten it?
10. The user-level test and the switchback disagree. Which one do you trust?
11. What can a switchback never measure?
12. How do you check that the experiment ran correctly before you read the result?
13. Compute a 95% interval for a ratio metric on paper.

The candidate can ask questions about the data systems of the team at the end of the round.

## Assumptions

- **Exact wording:** The source describes the round and does not quote the interviewer.
- **Scope:** The main case is a change that touches shared drivers, such as ETA, dispatch or matching. A product surface, pricing and delivery are variants.
- **Estimand:** The goal is the global average treatment effect, which compares a full launch with no launch.
- **Unit:** One unit is one region during one time block. All trips requested in that unit get the same policy.
- **Trips across a switch:** A trip keeps the policy that was active when the rider made the request.
- **Regions:** Little supply moves between the chosen regions. The answer covers what to do when this is false.
- **Carryover:** It lasts a limited time and is much shorter than a block. Data must support this.
- **Test level and power:** The level is 5 percent on two sides, and power is 80 percent.
- **Practice only:** No code is requested, so this entry has no graded tests.
