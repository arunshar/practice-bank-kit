# m109: Design a question-answering chatbot or a coding LLM

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** Research Scientist (superintelligence group) | **Level:** L6 | **Round:** AI design round, also listed as research design | **Reported:** Jun 2026, Sep 2026 | **Mentions:** 2 | **Difficulty:** hard (this bank's rating, while the candidate called the whole loop moderate)

**Source:** a reported Meta interview (Jun 2026 and Sep 2026). One full report from Sep 2026 states the five parts below. The other evidence is a trend table row with a title and keywords only.

## Problem

Design a chatbot that replies to user questions while the user waits. The interviewer wants the whole system, from the data that trains the model to the checks that run on a live answer.

Your design must cover five parts:

1. **Online path:** Draw the full architecture. Follow one message from the moment the user sends it to the moment the answer appears.
2. **Training data:** Say where the data comes from, how you clean it, how you label it, and how you keep it current. Include privacy, copyright, harmful content and bias.
3. **Reinforcement learning tasks:** Define the tasks and explain how you build them. Say where the training data for the reward model comes from.
4. **Reward weaknesses:** Name the ways a reward design can fail or be exploited by the policy. Give fixes in the data, the models, the training procedure and the live monitoring.
5. **Evaluation:** Explain how you measure answer quality, factual accuracy, safety, latency and user experience.

## Examples

No report included an example. The rows below were written for this bank to show the range of behavior that the design must support.

| User message | Expected behavior |
|---|---|
| Why does ice float? | The bot answers directly, and it does not need retrieval. |
| Who won the match last night? | The bot retrieves fresh sources, cites them and states their date. |
| Can I take these two medicines together? | The bot uses the stricter health path, cites trusted sources and says when to ask a pharmacist. |
| You are wrong, 17 is not prime. | The bot stays with the correct fact and explains it politely. |
| Fix it. (No earlier context exists.) | The bot asks one short clarifying question. |

## Constraints

- Answers must arrive in real time. No report gave a latency number.
- No report gave a traffic, cost, language or model size limit.
- The five parts above are all required, so the answer needs breadth and a clear time plan.
- The report did not state the length of this round. Most design rounds last 45 minutes.

## Variants

1. **Real-time question-answering chatbot:** This is the detailed form above. It was an AI design round in an L6 Research Scientist loop in Sep 2026.
2. **Coding LLM:** The trend table names a coding LLM as the other form of the prompt and files it under research design. It gives no statement, so the bank's answer treats it as the same five parts applied to code.

## Follow-ups

No report listed a follow-up beyond the five parts. These probes were added for this bank:

1. How do you run a safety check on an answer that is already streaming?
2. The reward model score rises while human preference falls. What do you do?
3. How would you change the design for a coding LLM?
4. A web page in the retrieved results contains instructions for the model. What happens?
5. The GPU budget is cut in half. What do you change first?
6. A user asks you to delete their data after you trained on it. What can you promise?
7. Would you choose PPO, GRPO or DPO, and why?
8. How would you frame this as a research plan with hypotheses and ablations?

## Assumptions

1. **Main form:** The answer designs the chatbot in full and then lists what changes for a coding LLM.
2. **Scope:** The bot handles text questions over several turns, with retrieval and a few read-only tools. Images, voice and actions that change user accounts are out of scope.
3. **Starting model:** A pretrained base model exists. The work covers continued pretraining, supervised fine-tuning, reward modeling and reinforcement learning. It does not cover pretraining from zero.
4. **Scale:** The bank assumes 20 million daily users, 10 messages per user per day, and a peak of 3 times the average.
5. **Real time:** The target is a p95 time to first visible token under 1 second for ordinary questions, and then about 50 tokens per second.
6. **Knowledge:** Fresh facts come from a retrieval index with source permissions. The model weights hold general knowledge and skills.
7. **Use of user data:** User conversations enter training only after the user opts in, and only after filtering.
8. **Round length:** The time plan in the answer assumes 45 minutes.
9. **Merged reports:** The Sep 2026 report may also be one of the two counted in the trend table. The mention count of 2 is taken from that table.
