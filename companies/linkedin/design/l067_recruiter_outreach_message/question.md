# l067: Personal recruiter outreach message generator

**Metadata:** kind ml-system-design | topic ML system design | roles MLE, SWE | level untagged | round phone screen and onsite system design, 60 minutes | reported month Oct 2026 | mentions 5 | difficulty medium

**Source:** a reported LinkedIn interview (Oct 2026)

## Problem

Recruiters on LinkedIn look for people who fit an open job, and a busy recruiter may contact hundreds of them in one day. A message written by hand takes too long at that volume. A generic template is fast, but fewer people answer it, and hiring results suffer.

Design the full system that helps a recruiter write a personal InMail to one chosen candidate for one open job.

The product flow has five steps:

1. The recruiter signs in and looks through a list of candidates.
2. The recruiter picks one candidate and asks for a draft.
3. The system collects the candidate's profile, the candidate's recent activity, the open job, and the recruiter's earlier messages. The earlier messages show the recruiter's style and how often people replied.
4. A pipeline built around a large language model (LLM) writes the draft.
5. The recruiter edits the draft and sends it. The system records whether the candidate replied, and that signal feeds later improvements.

Cover the data, the retrieval, the model, the safety checks, the evaluation and the serving path.

## Examples

The source gives no example input or output. `answer.md` holds one worked example with invented data.

## Constraints

- The member pool holds more than 1 billion people.
- One recruiter may message hundreds of candidates per day.
- The draft must be ready within a few seconds, measured from the click to the finished draft.
- The draft must be specific to the candidate and the job.
- Every factual statement must be supported by the profile or the job posting. The system must not make up experience.
- The draft must read like the recruiter's own writing.
- The system must obey the candidate's privacy settings.
- A person always reviews the draft before it is sent.

## Variants

1. **Agentic framing:** The interviewer asks for an agent with a tool registry. The reported tools are `get_candidate_profile`, `search_past_outreach`, `pull_job_posting` and `score_candidate_fit`. The model selects tools and a runtime executes them. The design also needs these parts:
   - a retrieval layer that puts the top K snippets from the candidate's profile and activity, and from the recruiter's past messages, into the prompt
   - a ranker that reorders the candidate snippets by relevance to the job
   - a drafting call that uses an instruction template and the retrieved context
   - a clear human edit step before the send
2. **Leveling attribute variant:** The system assigns a candidate to a category and a set of attributes. It reuses the same inference pipeline, but it retrieves from a skills taxonomy.
3. **Short phone screen form:** An MLE phone screen puts this design after a coding problem in the same hour. The candidate must give the framework and the evaluation plan first and keep component detail short.

## Follow-ups

1. How do you register tools, and how does a tool result get back into the model's context?
2. What do you retrieve, and how do you rank it for this job?
3. When would you fine-tune a model, and when is prompting enough? How does tool calling compare with a model that is fine-tuned end to end?
4. How does the human edit step work, and what do you learn from the edits?
5. How do you evaluate the system offline and online?
6. How do you measure and limit invented facts?
7. Which concrete guardrails do you add for facts, personal data and recruiter style?
8. If a quota or an auction uses your score, how do you calibrate it?

## Assumptions

The source leaves these points open. Each line states the choice that `answer.md` uses.

1. **Candidate search is out of scope:** Another system finds and lists the candidates. This design starts when the recruiter picks one person.
2. **Latency:** "A few seconds" means a p95 of 4 seconds from the click to a full, checked draft.
3. **Traffic:** The design assumes 200,000 active recruiters per day and 50 drafts for each on average. A heavy user makes 300. These numbers are planning guesses and not LinkedIn figures.
4. **Message size:** A draft has about 150 words, or about 200 tokens.
5. **Success:** The primary outcome is a positive reply within 14 days of the send. A reply that declines is recorded separately.
6. **Recent activity:** The system uses only public, professional activity that this recruiter is allowed to see. It covers the last 90 days.
7. **Private signals:** A private setting such as "open to work" is never mentioned in a draft.
8. **Style data:** Style examples come only from the same recruiter. A new recruiter starts from a chosen tone preset.
9. **Sending:** The model can never send a message. Only a recruiter's click can do that.
10. **Fit score:** `score_candidate_fit` is an existing service. It helps select facts, and its value never appears in the message.
11. **Language:** The first release supports English. Other languages need their own evaluation sets.
12. **Bulk use:** Each candidate gets a separate draft and a separate review. There is no "send all" button in the first release.
