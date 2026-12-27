# u087: Switchback experiment design

- **Kind:** ml-fundamentals
- **Topic:** evaluation and experiment design
- **Roles:** Applied Scientist and other scientist roles. The source also advises Machine Learning Engineer candidates to prepare it.
- **Level:** The source does not state a level.
- **Round:** The source does not name the round. The sentence that mentions it follows a description of the Machine Learning Engineer and Applied Scientist onsite.
- **Reported month:** The source gives no month for this question. The guide was published in Nov 2026 and covers reports from 8 May to 4 Nov 2026.
- **Mentions:** 1 in the catalog. The guide names the topic and gives no count.
- **Difficulty:** untagged
- **Source:** a reported Uber interview (Nov 2026 guide)

## Problem

Explain how you would design a switchback experiment for a marketplace.

The source reports only the topic, so the wording here is the standard form of the problem. Riders and drivers in one city share the same supply. A test that splits users at random can therefore give a biased answer, because one group changes what the other group experiences. A switchback test gives a whole region one policy for a block of time. It then assigns a policy again for the next block.

Cover each of these parts:

1. **Need:** Say why an ordinary user-level A/B test fails here, and what quantity you want to estimate.
2. **Unit:** Choose the region and the length of a time block.
3. **Carryover:** Explain how one block affects the next one, and how a washout period helps.
4. **Randomization:** Say how you assign blocks to treatment and control.
5. **Analysis:** Give the estimator and a standard error that respects the clusters.
6. **Power:** Work out how long the test must run.
7. **Choice:** Say when a switchback is the right design and when another design is better.

## Examples

The source shows no example. This practice scenario is made up for the drill, and its numbers are not Uber data.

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

- The answer is spoken, with formulas on a board. The source mentions no code for this topic.
- The source gives no time limit. Plan a five-minute answer and leave room for questions.
- State every assumption about carryover and movement between regions, because the design depends on both.
- Randomization happens at the region-block level, so the analysis cannot treat trips as independent.

## Variants

The source lists no variants. These are likely forms of the same topic, added for practice:

- **Pricing:** Test a new surge pricing rule, where riders can notice that prices change between blocks.
- **Delivery:** Test a batching rule for food delivery, where orders last longer and carryover is longer.
- **One city:** Design the test when only one city is available.
- **Read a flawed test:** A teammate alternated the policy every hour and computed the error over trips. Find the problems.

## Follow-ups

The source lists no follow-ups. These are likely ones, and `answer.md` answers each of them:

1. How large can the bias of a user-level test be? Give a numeric example.
2. How do you choose the block length from data?
3. Is it better to drop the washout data or to model the carryover?
4. Why is strict alternation risky?
5. Why does a trip-level standard error fail, and what do you use with few regions?
6. The required test is too long. How do you shorten it?
7. The user-level test and the switchback disagree. Which one do you trust?
8. What can a switchback never measure?
9. How do you check that the experiment ran correctly before you read the result?

## Assumptions

- **Exact wording:** The source does not show it. This entry uses the standard form, which is to design and analyze a switchback for a two-sided marketplace.
- **Scope:** The main case is a dispatch or matching change. Pricing and delivery are variants.
- **Estimand:** The goal is the global average treatment effect, which compares a full launch with no launch.
- **Unit:** One unit is one region during one time block. All trips requested in that unit get the same policy.
- **Trips across a switch:** A trip keeps the policy that was active when the rider made the request.
- **Regions:** Little supply moves between the chosen regions. The answer covers what to do when this is false.
- **Carryover:** It lasts a limited time and is much shorter than a block. Data must support this.
- **Test level and power:** The level is 5 percent on two sides, and power is 80 percent.
- **Time limit:** The entry assumes a five-minute main answer inside a longer discussion.
- **Practice only:** No code is requested, so this entry has no graded tests.
