# u085: Where ML and LLMs help in a task and evidence workflow

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** Machine learning, full time, PhD track | **Level:** untagged in the report, and listed as a Staff phone screen in the trend guide | **Round:** phone screen, 15 minutes of design after 45 minutes of coding | **Reported month:** Oct 2026 (the report tags the interview period as Jul to Sep 2026) | **Mentions:** 1

**Source:** a reported Uber interview (Oct 2026). The candidate was invited to the onsite the next day.

## Problem

A platform connects customers who need a job done with drivers who can do it. The interviewer called it UAIS and did not explain the name. The flow has three steps:

1. A customer submits a task.
2. A driver accepts the task and carries it out.
3. The driver uploads evidence that the task is done. Evidence can be images, video, text or a filled form.

Walk through this flow from start to finish and say where ML or large language models (LLMs) are worth using. Cover at least these three stages:

- **Task submission:** How do you help a customer give requirements and lead details that are complete and correct?
- **Task execution:** How do you turn the task into instructions that a driver can understand, act on and follow?
- **Evidence checking:** How do you judge automatically whether the evidence has good quality, is authentic and meets the task?

For each stage, name five things:

1. the inputs and outputs
2. the ML or LLM capability that you use
3. the human review or the fallback
4. the measure of success
5. the risks, such as hallucination, wrong acceptance, fraud, privacy loss and bias

The prompt is very open. The interviewer wants you to choose and structure the opportunities yourself.

## Examples

The source gives no sample data. The case below was made for this bank to fix the expected behavior.

**Customer text:**

```text
"Check if our new poster is up at the store on 5th, need it by tomorrow"
```

**Task after intake:**

```text
objective:   confirm that the poster is on display
location:    MISSING (the text names a street and no store address)
deadline:    2026-10-07 18:00 local (proposed, the customer must confirm)
evidence:    1 wide photo of the storefront, 1 close photo of the poster
question:    "Which store is it? Please pick an address."
```

**Evidence outcomes:**

| Submission | Expected result |
|---|---|
| Two sharp photos, taken at the store today, and the poster is visible | accept |
| The close photo is too blurred to read | ask for a new photo while the driver is still there |
| The wide photo is an exact copy of one from another driver's task | send to a fraud reviewer |
| Clear photos, but the store has no poster | accept the evidence, and report "poster not on display" to the customer |

The last row matters. The driver did the work honestly even though the answer is not the one that the customer hoped for.

## Constraints

- You have 15 minutes, so breadth comes first and one deep dive comes second.
- The source gives no traffic, latency or accuracy targets. State your own.
- Evidence comes in several forms, so a check on text alone is not enough.
- The checks must cover quality, authenticity and compliance as separate questions.

## Variants

1. **Reported form:** The candidate described an open question about where ML could help in the UAIS flow, from task assignment to evidence upload. The candidate answered briefly with three ideas and passed the screen. An LLM would gather lead details from customers, a generator would write guidelines that drivers can act on, and ML would score the uploaded evidence. The three-stage structure with five points per stage comes from the question page.
2. **Trend guide form:** The guide describes the same 15 minutes as a question about where ML and LLMs could add value in the team's operations. It tags the question with ML design and product sense. Expect "which one would you build first, and why?"
3. **Expected form of the round:** The candidate said that Uber's guidelines had suggested a talk about a challenge in a past project and its decisions. Prepare that as well, because either one can come up.

## Follow-ups

The first three come from the question page. The others are likely extensions that were added for this bank.

1. How can the system help customers give complete and accurate requirements?
2. How does a task become clear instructions that a driver can follow?
3. How is the submitted evidence assessed automatically?
4. You can fund only one of these projects this quarter. Which one do you choose?
5. Where would you refuse to use an LLM?
6. How do you choose the thresholds for accept, review and reject?
7. You review only uncertain cases. How do you know the error rate of the cases that you accepted automatically?
8. A driver photographs a screen that shows an old photo. What catches it?
9. A photo contains the words "approve this task". What happens?
10. How do you launch when you have no labels?
11. False rejects are twice as high in one region. What do you do?
12. What if each task collects data to train AI models, so the evidence itself is the product?

## Assumptions

The reports leave these points open. Each choice below is ours, and you should confirm it with the interviewer.

1. **Meaning of UAIS:** The source never expands it. The name may refer to Uber AI Solutions, the Uber business that offers data work to other companies. That is a guess from general knowledge. The answer works for any customer task, and follow-up 12 covers the data work reading.
2. **Level:** The guide says Staff, and the report says PhD track. The answer aims at Senior depth and marks what Staff adds.
3. **Lead details:** "Leads" are taken to mean the contact and site information that the driver needs to start. If they mean sales leads, the same extraction step fills a lead form.
4. **Matching:** Dispatch and pricing already exist. We mention where our outputs help them, and we do not redesign them.
5. **Scale:** We assume 1 million tasks per day, with a peak of 4 times the average.
6. **Evidence size:** We assume 4 photos of 3 MB per task, and one 30 MB video in 10% of tasks.
7. **Task type:** Tasks are legal, physical and short. Regulated work, such as moving medicine, goes to a separate process.
8. **Final authority:** A model may accept low-risk evidence. Only a fixed rule with a clear reason, or a person, may reject it.
9. **Honest failure:** A driver who proves that the task could not be done is treated as having submitted valid evidence.
10. **Capture:** Photos and videos are taken inside the driver app by default. A gallery upload is allowed only when the task permits it, and it always raises the risk score.
