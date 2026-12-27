# s127: Long-term memory and personalization for a chatbot

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** MLE, Software Engineer | **Level:** untagged | **Round:** Microsoft AI (MAI) or Copilot onsite, system design | **Reported month:** May 2026 | **Mentions:** 1 | **Frequency:** single report | **Difficulty:** untagged

**Source:** a reported Microsoft interview (May 2026).

## Problem

A chatbot talks with its users in text only. Today it forgets each user when a session ends. Design the subsystem that gives it long-term memory, so that its answers fit the person it is talking to. The bot must do this without reading the user's whole history again on every turn.

The subsystem has five jobs:

1. **Remember:** Keep each user's past conversations and the important facts about that user from one session to the next.
2. **Recall:** On every turn, find the part of the history that matters now and use it to shape the reply. The interviewer expects retrieve-then-generate (RAG) as the baseline.
3. **Reconcile:** Two stored facts about one user may contradict each other. Decide which one the bot should use.
4. **Stay cheap:** Keep the cost of recall under control after a user has talked to the bot for many months.
5. **Learn:** Collect a signal that says whether personalization helped, and use that signal to improve the memory.

## Examples

The source shows no examples. The rows below were written for this bank, and they are for practice only.

| Earlier in the history | Message now | Good behavior |
|---|---|---|
| "I am vegetarian." | "Suggest a quick dinner." | The bot suggests vegetarian dishes and does not make a speech about remembering. |
| "I live in Seattle." Later: "I just moved to Denver." | "What should I do this weekend?" | The bot uses Denver. |
| "I am training for a marathon." | "What is 17 times 23?" | The bot answers 391 and does not mention running. |
| "Forget what I said about my job." | "Help me plan my week." | The bot uses no stored fact about the job. |

## Constraints

- The product is text only.
- The source gives no numbers for scale. The candidate must state assumptions for users, turns per user, embedding size and retrieval budget. The interviewer scores this step.
- The round is an open discussion. The interviewer raises the five jobs one at a time as follow-ups and does not ask for a complete architecture at the start.
- The source does not show the length of the round.

## Variants

The source shows no variants.

## Follow-ups

The first four come from the report. The report says that every candidate was asked about conflicts and about latency.

1. **Conflicts:** The history holds facts that contradict each other. How do you choose the one to use? Compare recency, confidence in the source, an explicit correction by the user, and a separate reconciliation pass.
2. **Latency:** It is expensive to retrieve and embed for every reply. What can you prepare in advance? The interviewer leads toward a rolling profile that is built ahead of time for each user and read directly. Full retrieval then runs only when the profile does not cover the question.
3. **History growth:** A user's history has no upper limit. How do you compress older turns and index what remains, so that the bot does not pull raw transcripts?
4. **Feedback:** How do you learn whether a personalized reply worked? How does that result change what you store and what you rank higher?

The next five were written for this bank as further practice.

5. How does a user see, correct and delete memories, and how do you prove that a deletion reached every copy?
6. How do you stop a pasted document from planting a false memory?
7. A user states a fact and opens a new session two seconds later. Does the bot know the fact?
8. When should the bot stay silent about something that it remembers?
9. Why not use a model with a very long context window and send the full history?

## Assumptions

Each open point has one stated choice. The numbers are this bank's own, and they do not come from the source.

- **Users:** 50 million people use the bot each month, and 10 million use it on a given day.
- **Activity:** A daily user sends 10 turns in 2.5 sessions. Peak traffic is 4 times the average.
- **Turn size:** One turn is 400 tokens, with 100 from the user and 300 from the bot.
- **Embedding:** A vector has 384 dimensions, stored as 8-bit integers. That is 384 bytes.
- **Retrieval budget:** Memory may add at most 150 ms at p95 before the first token, and at most about 1,400 tokens to the prompt.
- **Scope:** The language model already exists. This design covers the memory layer and the prompt that it builds.
- **Memory owner:** Memory belongs to one user. Work and personal accounts are separate, and no fact moves between them.
- **Control:** Memory is a setting that the user can turn off. The user can view, edit and delete every stored fact, and a temporary chat writes nothing.
- **Freshness:** Direct commands such as "remember" and "forget" take effect at once. Facts that the system extracts by itself may take up to one minute.
- **Conflict priority:** The current conversation always wins over stored memory. An explicit correction wins over every fact stored before it, and a later statement by the user can still replace it.
