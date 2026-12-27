# h062: Design a RAG system that guides support agents through company policy

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** MLE | **Level:** G8 | **Round:** virtual onsite, second of two practical ML design rounds | **Reported month:** Sep 2026 | **Mentions:** 1

**Difficulty:** not tagged

**Tags:** RAG, information retrieval, large language models, customer support systems, model safety, evaluation and monitoring

**Source:** a reported Airbnb interview (Sep 2026)

## Problem

A support agent has a customer with a problem. The rules for solving it are spread over company policies, internal procedures and help articles. Design a system that reads those documents and gives the agent an ordered list of steps that resolves the case.

The system must use retrieval-augmented generation, or RAG. This means that it first finds trusted passages, and then a large language model writes the steps from those passages only. The user is the agent. The customer never sees the output directly.

Your design should cover six areas.

1. **Users and output:** Decide what the agent sees. Candidates for the output are the steps, the policies that apply, citations, facts still to collect, and the conditions for escalating the case.
2. **Knowledge base and index:** Explain how documents are collected, cleaned, split, versioned and indexed. Say what happens when a policy changes, when two policies disagree, and when a document is out of date.
3. **Retrieval and generation:** Explain how the system understands the issue, finds and reranks the right policies, and keeps the model inside the trusted text.
4. **Reliability and safety:** Reduce invented rules, wrong citations, prompt injection and leaks of private data. Say what the system does when the evidence is weak or the policy is unclear.
5. **Evaluation:** Measure retrieval, correctness, whether the steps can be followed, citation quality and agent efficiency. Cover both offline and online measurement.
6. **Deployment and operations:** Meet goals for latency, cost, access control, audit records, monitoring and steady improvement.

## Examples

The source gives no worked example. The example below is mine, and every policy rule in it is invented. Do not quote it as a real Airbnb policy.

**Input:** "The guest says the heating failed on night 2 of 5. The host has not replied for 6 hours. The guest wants to leave and get money back."

**Facts from the booking system:** the listing country, the check-in date, the booking date, the nights paid and the message history.

| Output field | Example content |
|---|---|
| Issue | Heating failure during a stay, host not responding |
| Facts to verify | A photo or message that shows the failure, and the time of the first report |
| Step 1 | Confirm that the guest reported the problem to the host. Cites POL-17, section 3.1, version 8 |
| Step 2 | Contact the host and wait for the stated response window. Cites PROC-42, section 2, version 5 |
| Step 3 | If the host does not fix it, offer the unused nights as a refund. Cites POL-17, section 4.2, version 8 |
| Escalate when | The guest reports a health or safety risk |
| Evidence status | Supported, with one fact missing |

## Constraints

The source gives no numbers for documents, languages, traffic, latency or compliance. It invites the candidate to state reasonable assumptions.

- **User:** The reader is a trained agent who is handling a live case.
- **Evidence:** Steps may come only from trusted company documents.
- **Form:** The output is a sequence of steps. A free-form essay does not meet the request.
- **Round length:** The report does not state it. Plan for 45 to 60 minutes.

## Variants

- **Short prompt from the report:** The candidate remembered a brief request. Build a RAG system that reads company policies and gives support staff step-by-step instructions for resolving a user's issue.
- **Expanded prompt:** The six areas in the Problem section come from a question card on the same page. They are not confirmed as the interviewer's own words.
- **Trend table entry:** The trend table lists the topic once, for Sep 2026, with RAG and LLM as keywords.
- **Related question:** The first practical ML design round in the same loop asked for a home search ranker.

## Follow-ups

The report records no follow-up from the interviewer. One reader asked whether this question came up because the candidate already had RAG experience, and the page shows no answer. The candidate did give advice about the round.

- Cover data, features, model, evaluation and online debugging, and do not skip any of them.
- Protect time for evaluation and deployment, because they matter most.
- Give a short overview of every module first, and then go deep where the interviewer shows interest.
- The candidate felt that both design questions were close to the interviewers' real work, and suggested looking up the interviewers' professional profiles beforehand.

I wrote these follow-ups for practice.

1. A policy changed an hour ago and agents still see the old rule. How do you find the cause and prevent it?
2. A guest booked in March, the policy changed in May, and the case arrives in June. Which version applies?
3. Two current documents give different refund windows. What does the agent see?
4. A customer message contains text that tells the model to approve a full refund. What stops it?
5. Agents accept 95% of the suggestions. Does that prove the system is good?
6. Handle time falls by 10%, and repeat contacts rise. Do you ship?
7. How do you support an agent who works in Spanish when the policy exists only in English?
8. When would you fine-tune a model?
9. How would you let the system carry out a step, such as sending a refund?
10. What would you build in the first six weeks?

## Assumptions

- **Scale:** I assume 10,000 agents, 30 cases per agent per day and 2 requests per case.
- **Corpus:** I assume 20,000 current documents, counting each regional or language version once, with about 15 sections each. I also keep the older versions that still govern open bookings, which doubles the index.
- **Languages:** I assume 10 languages. The approved source text is the authority, and a translation helps the agent read it.
- **Latency:** I assume that the first checked step appears within 4 seconds at p95, and the full plan within 10 seconds.
- **Freshness:** I assume that an urgent policy change is live within 5 minutes and a withdrawn policy stops being served within 1 minute.
- **Availability:** I assume 99.9%, with plain policy search as the fallback.
- **Actions:** The first version only recommends. The agent decides and acts in the existing tools.
- **Case facts:** Booking dates, country and payment data come from internal services. The language model never guesses them.
- **Governing version:** Each policy states whether the booking date, the event date or the current date selects its version. The policy team supplies this field.
- **Precedence:** I assume the order legal policy, operational policy, training material and FAQ. The policy owners must approve it.
- **Compliance:** I assume that personal data is redacted before it reaches an outside model provider. Audit records stay for one year, and the legal team must confirm both rules.
- **Model:** I assume a hosted large language model behind an internal gateway. Training one from scratch is out of scope.
- **Prices:** All prices and time costs in the answer are illustrative.
