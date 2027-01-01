# p156: Conversational AI service with streamed answers and saved history

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** SWE in the report, and the source's tag says MLE | **Level:** not stated | **Round:** phone screen and onsite system design | **Difficulty:** untagged | **Frequency:** single report | **Reported month:** May 2026 (last asked 26 May 2026) | **Mentions:** 1

**Source:** a reported Apple interview (May 2026). The GPU arithmetic in the answer is adapted from the Anthropic bank (n032). The chat product, the stream to the user and the handling of context are new.

**Related entry:** p077 is a chatbot that answers from a document collection. This entry has no document search in its base version.

## Problem

Design a chat assistant such as ChatGPT. A user types a message, and a large language model writes the answer.

The service must do three things:

1. **Answer:** It takes a text prompt and returns text that the model generates.
2. **Stream:** The answer appears piece by piece while the model is still writing.
3. **Remember:** Conversations are saved. A user can come back later, in a new session, and continue.

**What the interviewers pressed on:** The report names three subjects.

- where GPU inference sits in the larger system, and how the other parts depend on it
- how a streamed answer travels the whole way from the model to the user
- how the service handles the context of long conversations for very many users without slow answers

## Examples

The source shows no example. These cases were written for this bank to fix the expected behavior.

| Case | Expected result |
|---|---|
| The user asks a question. | Text starts to appear within about a second and grows steadily. |
| The user asks "make it shorter" next. | The model knows what "it" means. |
| The phone loses its connection in the middle of an answer. | After it reconnects, the text continues with nothing missing and nothing repeated. |
| The user presses Stop. | The text stops, and the partial answer stays in the history. |
| The user opens the laptop the next day. | The whole conversation is there and can go on. |
| The conversation has 200 turns. | The next answer starts about as fast as the first one did. |

## Constraints

The source gives no numbers. Ask for the number of users, the length of messages, the model size, the latency target and the GPU budget, or state your own.

## Variants

The source describes no variant. The tags on the page also name retrieval, so be ready to add document search to the design.

## Follow-ups

The source names three subjects and gives no exact follow-up question. These practice questions were written for this bank, and the first three match the subjects.

1. Which part decides when a request reaches a GPU, and what does the rest of the system need to know about it?
2. Trace one token from the GPU to the screen. Where can it get stuck?
3. A conversation has 200 turns. What do you send to the model?
4. The phone loses its connection in the middle of an answer. What happens on the server?
5. A GPU fails in the middle of an answer. What does the user see?
6. Traffic doubles in five minutes, and a new GPU machine needs longer than that to start. What do you do?
7. The same conversation is open on two devices, and both send a message. What happens?
8. How do you find out whether a new model version is better?
9. The output turns harmful after half of it is already on the screen. What do you do?
10. A user deletes a conversation. What has to disappear?
11. You must cut the cost in half. Where do you start?
12. How would you let the assistant search documents?

## Assumptions

The source leaves these points open. All numbers are planning figures for this bank.

1. **Users:** 10 million people use the service each day, and each one sends 10 messages a day. The peak is 3 times the average.
2. **Lengths:** An average request has 2,000 input tokens. They are 500 tokens of fixed rules, 1,300 of history and 200 of new text. An average answer has 300 tokens.
3. **Model:** The team already has a trained model with 70 billion parameters. It is stored with 8 bits per weight and runs on groups of 4 GPUs with 80 GB each.
4. **Speed:** The first visible text appears within 1 second at p95. Later tokens arrive about every 30 ms on average.
5. **History:** Conversations are kept until the user deletes them, and they open on every device of the user.
6. **Failure:** The service must carry peak traffic after the loss of one of three zones.
7. **Privacy:** Conversations are not used for training unless the user agrees.
8. **Input:** Text only. Images, voice, tools and document search are extensions.
9. **Round length:** The source gives no length, so the plan in the answer assumes 45 minutes.
