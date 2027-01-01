# l070: Skills graph extraction and ranking pipeline

**Metadata:** kind: ml-system-design | topic: ML system design | roles: MLE | level: Staff in both reports | round: onsite system design, listed at 60 minutes | reported month: Feb 2026 (last asked 23 Feb 2026) | frequency: low | mentions: 2 related discussions | difficulty: medium

**Source:** This is a reported LinkedIn interview question (Feb 2026). The full page was available. It gives the requirements, the scale, the expected layers and the topics that the interviewer presses on. Every detail that the page does not give sits under Assumptions.

## Problem

LinkedIn keeps a graph that connects members and jobs to skills. Design the data and ML pipeline that builds this graph and keeps it current.

The pipeline has five jobs:

1. **Taxonomy:** Build and maintain one standard list of skills, with entries such as Java, Kubernetes and LLM fine-tuning.
2. **Extract:** Find the phrases in resumes, profiles and job posts that name a skill.
3. **Normalize:** Map each phrase to one entry in the taxonomy, so that different spellings of a skill share one ID. For example, `Pytorch`, `PyTorch` and `pytorch` are one skill.
4. **Score and rank:** For each member profile, return a ranked list of skills with a confidence score for each one. For each job post, return the required skills and the preferred skills.
5. **Update:** Notice new skills as the language changes, and add them over time. Terms such as RAG, MoE and Vector DB were not in common use five years ago.

**What is graded:** The plan for collecting and labeling data counts as much as the modeling. The question is open, and the interviewer steers toward any part that you treat lightly. Be ready to give about 5 minutes of detail on each part.

## Examples

The source shows no examples. These were written for this bank with invented text and invented skill IDs.

**Resume line:** `Built churn models in Python and Spark. Led a team of 4. Hoping to learn Rust.`

| Phrase | Result | Reason |
|---|---|---|
| churn models | S310 Predictive Modeling | The words differ, but the skill is the same |
| Python | S101 Python (Programming Language) | The alias has one meaning in this text |
| Spark | S205 Apache Spark | The context rules out other meanings of the word |
| Led a team of 4 | S420 Team Leadership | The skill is implied and never named |
| Rust | No skill edge | The person does not claim the skill yet |

**Job line:** `Must know k8s. Experience with FooVectorDB is a plus.`

| Phrase | Result | Reason |
|---|---|---|
| k8s | S233 Kubernetes, required | This is a known short form |
| FooVectorDB | NIL, preferred | The taxonomy has no entry, so the phrase goes to the discovery queue |

NIL means that a phrase has no matching entry in the taxonomy.

**Ranked profile:** A member whose current job uses Python and Spark, and who used Excel in a job ten years ago, gets the order Python, Apache Spark, Excel.

## Constraints

These come from the source:

- **Profiles:** There are more than a billion profiles, and the results must be updated step by step as members edit their content.
- **Job posts:** There are tens of millions of live posts, and they are refreshed daily.
- **Quality:** Precision matters more than recall, because a false claim about a person's skills hurts trust.
- **Output:** Each skill on a profile has a rank and a confidence score.

The source states no language list, no latency target and no exact quality target. Ask about each one.

## Variants

The source shows no variants. A related reported question, l067 (recruiter_outreach_message), includes one that reuses this work:

- **Candidate classification:** Assign a candidate to a category and a set of attributes, with retrieval over a skills taxonomy.

## Follow-ups

The first four are topics that the source says to prepare. The others were written for this bank.

1. Which labels would you use: weak labels from co-occurrence, seeds from human annotators, or labels from a large language model with a confidence threshold? How much can annotators do in a day, and how do you check the language model's judgments?
2. How do you build the features for one skill on one profile, and which model gives the final score?
3. How do you find and approve a skill that did not exist last month?
4. How do you use human time on the cases that the model is unsure about?
5. What happens to stored data when two skills merge, or when one skill splits in two?
6. How do you get labels when members leave many of their skills off their profiles?
7. How would you add a language that has very few labels?
8. Would you use a large language model for the whole pipeline?
9. How do you stop people from stuffing profiles with keywords?
10. How would you solve the candidate classification variant with the same parts?

## Assumptions

1. **Profile text:** A profile counts as an input next to resumes and job posts, because ranking works per profile. Resumes are used only when the member agrees.
2. **Members:** I plan with 1 billion profiles, which is the lower end of the source's figure. An average profile holds 400 tokens.
3. **Jobs:** I plan with 20 million live job posts, with 600 tokens each. Two million are new or edited per day. I read "refreshed daily" as a promise that no live post has results older than one day.
4. **Edits:** Members edit 10 million profiles and upload 3 million resumes per day. An average resume holds 800 tokens.
5. **Taxonomy:** It starts with 50,000 skills and 10 aliases per skill across languages. People curate it already.
6. **Languages:** English ships first. The model is multilingual from the start, and each later language must pass its own quality gate.
7. **Meaning of rank:** The stored order shows how central and current a skill is for the member. A job search or a job match may reorder the list for its own purpose.
8. **Freshness:** An edit reaches the graph within 5 minutes at p95. A new skill reaches a reviewer within 1 day of passing the evidence thresholds.
9. **Serving:** A read of one profile's skills takes less than 20 ms at p99 inside the data center.
10. **Quality:** Published edges reach 95% precision. The number is mine, and the order of precision before recall comes from the source. Recall is raised as far as that limit allows.
11. **Visibility:** An inferred skill stays a private suggestion until the member confirms it. Internal use of unconfirmed skills follows the member's settings.
12. **Scope:** Job recommendation and recruiter search are consumers of the graph. Their own rankers are outside this design.
