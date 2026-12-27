# l070: Skills graph extraction and ranking pipeline

**Metadata:** kind: ml-system-design | topic: ML system design | roles: MLE | level: not stated | round: not stated, listed as a 60-minute system design question | reported month: not stated | listed frequency: Low | mentions: 2

**Source:** This is a reported LinkedIn interview question (month not stated). The source shows only a short summary that is cut off, so every added detail sits under Assumptions.

## Problem

LinkedIn keeps a graph that connects members and jobs to skills. Design the data and ML pipeline that builds this graph and keeps it current.

The pipeline has four jobs:

1. **Extract:** Find the phrases in resumes and job posts that name a skill.
2. **Normalize:** Map each phrase to one entry in a standard skill taxonomy, so that different spellings of a skill share one ID.
3. **Rank:** Order the skills on each member profile.
4. **Update:** Notice skills that the taxonomy does not hold yet, and add them over time.

Explain where the training data and the labels come from. The visible part of the summary says that this topic carries as much weight in the grading as another area, but the name of that area is cut off.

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

- **Inputs:** The text comes from resumes and job posts.
- **Output:** Each profile holds a ranked list of canonical skills.
- **Change:** The taxonomy must grow as new skills appear.
- **Grading:** Data collection and labeling are a main part of the grade.
- **Not given:** The source states no scale, language list, latency, freshness target or quality target. Ask about each one.

## Variants

The listing for this question shows no variants. A related reported question, l067 (recruiter_outreach_message), includes one that reuses this work:

- **Candidate classification:** Assign a candidate to a category and a set of attributes, with retrieval over a skills taxonomy.

## Follow-ups

The source shows no follow-ups. These were written for this bank as practice:

1. How do you find and approve a skill that did not exist last month?
2. What happens to stored data when two skills merge, or when one skill splits in two?
3. How do you get labels when members leave many of their skills off their profiles?
4. How would you add a language that has very few labels?
5. Would you use a large language model for the whole pipeline?
6. How do you stop people from stuffing profiles with keywords?
7. How would you solve the candidate classification variant with the same parts?

## Assumptions

1. **Profile text:** A profile counts as an input next to resumes and job posts, because ranking works per profile. Resumes are used only when the member agrees.
2. **Members:** There are 1 billion members. The related question l067 frames the scale as more than 1 billion. An average profile holds 400 tokens.
3. **Jobs:** There are 20 million active job posts, with 600 tokens each. Two million are new or edited per day.
4. **Edits:** Members edit 10 million profiles and upload 3 million resumes per day. An average resume holds 800 tokens.
5. **Taxonomy:** It starts with 50,000 skills and 10 aliases per skill across languages. People curate it already.
6. **Languages:** English ships first. The model is multilingual from the start, and each later language must pass its own quality gate.
7. **Meaning of rank:** The stored order shows how central and current a skill is for the member. A job search or a job match may reorder the list for its own purpose.
8. **Freshness:** An edit reaches the graph within 5 minutes at p95. A new skill reaches a reviewer within 1 day of passing the evidence thresholds.
9. **Serving:** A read of one profile's skills takes less than 20 ms at p99 inside the data center.
10. **Quality:** Published edges reach 95% precision. Recall is raised as far as that limit allows.
11. **Visibility:** An inferred skill stays a private suggestion until the member confirms it. Internal use of unconfirmed skills follows the member's settings.
12. **Scope:** Job recommendation and recruiter search are consumers of the graph. Their own rankers are outside this design.
