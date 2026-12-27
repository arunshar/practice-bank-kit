# w040: Frontend of an AI chat application

**Kind:** system-design | **Topic:** general system design | **Roles:** Frontend SWE, Simulation team | **Level:** senior | **Round:** onsite round 3 of 4 | **Reported month:** Jul 2026 (the interview took place between Apr and Jun 2026) | **Mentions:** 1

**Source:** a reported Waymo interview (Jul 2026). The candidate's own report is one line: a system design round about an AI chat product, with the focus on the frontend. Every detailed requirement below comes from the page's expansion of that line, so the real interviewer may have asked for something different.

## Problem

Design the browser side of a chat product in which people talk to a large language model. It could be a public chatbot or an assistant used inside one company. The model and its backend already exist, and your design stops at the API between them and the browser.

The product must do the following:

- A user writes a prompt and sends it to the model.
- The answer appears piece by piece while the model is still producing it.
- A later prompt in the same conversation can rely on what was said earlier.
- A user can see past conversations, open any of them, and start a new one. The page's sample design also lets the user search and delete conversations.
- The screen shows clearly when an answer is loading or has failed. The user can retry a failed answer and stop a running one.
- Answers contain Markdown, including blocks of code, and the app displays them formatted.
- The app stays responsive when a conversation is long or a single message is very large.

Your design should cover these areas:

- the component breakdown and where each piece of state lives
- the API contract and the way streamed data is received, with a choice among SSE, WebSocket and Fetch streaming
- error handling, retry and performance
- security, especially script injection through rendered Markdown
- logs, metrics and frontend error reports
- the testing plan

Present an overall architecture, the main data models, the key user flows and the most important trade-offs.

## Examples

The page suggests this wire format. It is a starting point, and you may change it if you explain why.

Request:

```text
POST /api/conversations/{conversationId}/messages:stream

{
  "messageId": "client-generated-id",
  "content": "Explain simulation testing",
  "parentMessageId": "previous-message-id"
}
```

Events on the response stream:

```text
event: token
data: {"messageId":"m2","delta":"Hello"}

event: done
data: {"messageId":"m2"}

event: error
data: {"messageId":"m2","error":"rate_limited"}
```

The browser creates `messageId` in the request. In the events, `m2` identifies the assistant message that is being filled.

## Constraints

The report gives no numbers for users, message sizes, latency or supported browsers. State your own numbers before you design. The Assumptions section holds the ones used in `answer.md`.

## Variants

No variant is reported. The problem itself names two settings, a public chatbot and an internal company assistant. They differ mainly in sign-in, data retention and how sensitive the prompts are.

## Follow-ups

No follow-up is reported. These practice follow-ups were written for this bank, and `answer.md` answers them:

1. The network drops halfway through an answer. How does the user get the rest without paying for a second generation?
2. The user switches to another conversation while an answer is still streaming. What happens to it?
3. The user edits an old prompt or asks for a different answer. How does the data model change?
4. The same conversation is open in two tabs. How do they stay consistent?
5. How would you build this in Angular?
6. The assistant can now call tools, such as launching a simulation run. What changes in the UI?
7. How would you collect feedback on answers and use it?

## Assumptions

1. **Setting:** The app is an internal company assistant on desktop browsers, and it also works on a phone screen. Users are signed in.
2. **Boundary:** The backend stores conversations, builds the model context and runs the model. The browser sends only the new prompt and its parent ID.
3. **Load:** There are 100,000 daily users, and each sends 10 prompts a day. The peak rate is five times the average.
4. **Answer size:** A typical answer has 500 tokens at 50 tokens per second, with about 4 characters per token. The largest answer has 100,000 characters.
5. **Conversation size:** The app must stay smooth at 1,000 messages in one conversation.
6. **Concurrency:** Each conversation has at most one running answer. Different conversations may stream at the same time.
7. **Stop:** The partial answer stays visible after a stop, and it stays in the conversation history.
8. **Offline use:** Sending needs a connection. Unsent drafts survive a page reload in the same tab.
9. **Attachments and voice:** Both are out of scope for the first version.
10. **Framework:** The design does not depend on a framework. The same report says that another round expected Angular, so the answer maps each part to Angular.
11. **Round length:** The report does not give the length of this round. Practice with 45 minutes.
