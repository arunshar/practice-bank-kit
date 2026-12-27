# a161: Science application round on a vague business problem

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** RS, MLE | **Level:** Applied Scientist (no number given) | **Round:** science application, 60 minutes | **Reported:** Apr 2026 | **Mentions:** 2 | **Difficulty:** not tagged | **Frequency:** Low

**Source:** a reported Amazon interview (Apr 2026). The full page tags it as deep dive, ML knowledge and behavioral, with low frequency. It was last asked on 29 April 2026, in the research stage of the onsite.

## Problem

**What the source reports:** The interviewer describes a business problem and leaves it loosely defined on purpose. You have to find out what the goal is, propose a plan and talk through your trade-offs as you go. You are expected to lead: clarify the stakeholders, define success metrics, state hypotheses, plan the work, name the risks and choose how to evaluate it. The interviewer scores whether you use the vagueness well. The source does not report one exact business problem.

**The official module description, restated:** Applied Scientists often work with business partners to set the right goals for unclear problems. The round tests whether you can discuss such a problem usefully and explain what you would do and why. The opening statement is deliberately incomplete.

**Practice prompt (mine, not from the source):** The interviewer says this one sentence and then waits.

> "Customers tell us that they cannot trust our delivery dates. What would you do?"

Your answer should cover these areas:

1. Turn the sentence into a goal, a decision and a metric that the business would accept.
2. Decide whether machine learning is needed, and say what evidence would change your mind.
3. Describe the labels, the features, a baseline and a model.
4. Explain how the model output becomes an action.
5. Explain how you would test the change offline and online.
6. Explain how the system runs in production and what could go wrong.

## Examples

The source shows no examples. All the examples below are mine.

**Example 1, one past order:**

| Field | Value |
|---|---|
| order time | Monday 14:05 |
| promised date | Wednesday |
| left the warehouse | Tuesday 23:40 |
| delivered | Thursday 11:20 |
| result | one day late |

**Example 2, three dates that could be shown to one shopper:**

| Promised day | Chance of arriving on time | Chance that the shopper buys |
|---|---|---|
| day 2 | 0.80 | 0.100 |
| day 3 | 0.93 | 0.085 |
| day 4 | 0.98 | 0.070 |

An order earns 5 dollars before any late cost, and a late order costs 12 dollars. Say which day you would show, and why.

**Example 3, other vague prompts for more drills:**

- "Returns are too high in clothing. Fix it."
- "Advertisers are leaving after their first month."
- "Our warehouse robots are slower than we hoped."

**Example 4, one-sentence drill prompts from the source:**

- "improve search relevance"
- "detect unsafe generations"
- "reduce returns"

For each one, ask five clarifying questions before you say anything else. Then run your method aloud in under 10 minutes.

## Constraints

- The source gives no data size, latency limit or budget. You must ask for them or state your own.
- The round lasts 60 minutes. Behavioral questions often take 20 to 30 minutes of an Amazon round, so plan about 30 to 35 minutes for the case.
- The source advises spending the first 5 to 10 minutes on questions before you propose anything.
- A short silence to think after the prompt is acceptable.
- You should not name a model before you have defined the metric.
- You reason aloud, and the interviewer may answer a question with "what would you assume?"

## Variants

**Topic areas that the source reports from recent loops:**

- Search, ranking and experimentation.
- Brand-safety scoring, which means judging whether content is safe to place next to a brand.
- Assessment of the quality of generated output.

**Other versions:** The report on the Ads loop is related, and the versions marked "mine" are my own practice versions.

- **Related report:** One Applied Scientist L6 loop for an Ads team used its science application round for a coding task. The candidate wrote a classifier with a Bayesian method and made decisions under several scenarios. Entry a082 covers it.
- **No-ML version (mine):** The data shows that a few warehouses cause most of the late orders. Say what you would recommend.
- **Cold-start version (mine):** The company opens a new country and has no delivery history there.
- **Generative version (mine):** A leader has already decided that the fix is an LLM. Respond to that.

## Follow-ups

The source shows no interviewer follow-up questions. Questions 1 to 8 are mine. Questions 9 to 16 are my wording of points that the source says to prepare.

1. Which question would you ask if you could ask only one?
2. How do you know that the promise is wrong, and that the delivery process is not at fault?
3. A team can cut late orders to near zero by promising later dates. How does your metric catch this?
4. How do you learn the effect of a faster promise on sales from past data?
5. Orders share trucks and warehouses. What does this do to an A/B test?
6. What do you do in peak season, when the past stops matching the present?
7. You have two weeks and one engineer. What do you ship?
8. Offline metrics improve and the online test is flat. What do you check?
9. Who exactly is the customer, and what decision does that customer make?
10. What does a false positive cost here, compared with a false negative?
11. What is the current baseline, what data already exists, and what are the timeline and budget?
12. Name one primary metric and one guardrail metric. How do you measure each?
13. Give two or three hypotheses that data could prove wrong. What is the smallest experiment that separates them?
14. What result would make you roll the change back?
15. The prompt is about language and you have no NLP background. What do you say?
16. Tell me about an unclear problem that you framed well, and one that you framed wrongly and then fixed.

## Assumptions

- **Business problem:** The source gives only short drill prompts and topic areas, so the main case uses my delivery-date prompt above.
- **Drill prompts:** The source offers them for practice. I do not treat them as questions that a candidate reported being asked.
- **Round length:** The page says 60 minutes, and the 5 to 10 minutes of questions come out of the case time.
- **Scope of the case:** The system chooses the date shown to the shopper. It does not plan trucks or warehouse shifts.
- **Meaning of late:** An order is late when it arrives after the end of the promised calendar day, in the local time of the address.
- **Volume:** I assume 10 million orders and 300 million promise requests per day. These are planning numbers and not Amazon figures.
- **Late rate:** I assume 8% today, with a goal of 6% while promises stay about as fast as they are now.
- **Costs:** I assume a margin of 5 dollars per order and a late cost of 12 dollars. A finance partner would replace both.
- **Latency:** I assume that the promise service has 50 ms at p99, because it sits inside a page load.
- **Level:** The page gives no level number. The answer describes L4, L5 and L6 separately.
- **Interface:** None is reported, so the API in the answer is my own.
