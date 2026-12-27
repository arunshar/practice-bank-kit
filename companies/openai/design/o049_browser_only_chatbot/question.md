# o049: ChatGPT-style chatbot with browser-only chat state

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, usually full-stack | **Level:** not reported | **Round:** onsite system design or phone screen, 60 minutes | **Reported month:** Oct 2026 | **Mentions:** 5 (3 of them in the August to October 2026 trend count)

**Source:** a reported OpenAI interview (Oct 2026). The frequency label is medium.

## Problem

Design a small website where a person talks to an AI assistant, in the style of the main ChatGPT screen. Spend most of your time on the frontend architecture and on the full-stack path between the browser and the model.

The product must do four things:

1. **Sign-in:** A person has to log in before the chatbot will work for them.
2. **Chat:** The person sends text and receives an answer from the model.
3. **Streaming:** The answer grows on the screen while the model is still writing it. The person does not wait for the full text.
4. **Temporary sessions:** A chat lasts only as long as the page. When the person refreshes, the old conversation is gone and an empty one begins.

Two rules limit the design:

- The backend may not write messages or chat history to a database.
- The browser holds all of the chat data.

## Examples

The report gives no example data.

## Constraints

- The round lasts 60 minutes.
- The report gives no numbers for users, message sizes, latency or supported browsers. State your own numbers before you design. The Assumptions section lists the ones that `answer.md` uses.

## Variants

No variant is reported. The base problem has no server-side chat storage, and the interviewer may widen it afterwards (see follow-up 7).

## Follow-ups

The interviewer often comes from a frontend background, so expect most of these to lean that way.

1. **Streaming choice:** Why did you pick Server-Sent Events (SSE) or WebSockets? When is each one the right tool?
2. **Dropped streams:** What does the app do when a connection is unstable or a stream ends early?
3. **Model API:** How does a request reach the Chat Completion API? How do you handle its errors and retry after a failure?
4. **Sign-in:** How do you handle login details, password safety and tokens? How do sessions work when the server does not store them?
5. **Client code and state:** How is the client code organized, and how does it track the chat? How do you show streaming text without rendering the whole transcript again for every token?
6. **Browser storage and outages:** How do you keep the history locally, deal with storage limits, and clear the data on refresh? What does the user see when the network or the model API goes down?
7. **Beyond the baseline:** How do you make the design scalable, available and fault tolerant? Which system metrics tell you whether it is good?

## Assumptions

1. **What "no storage" covers:** No prompt or answer text goes to any database, cache, queue or log. Text may pass through server memory while a request is running.
2. **What the server may keep:** It may keep account records, short-lived request counters and metrics without text. Login is impossible without an account record somewhere.
3. **Identity:** A separate identity provider owns passwords and accounts. The answer also says what to do if the interviewer asks for our own password login.
4. **Refresh:** A refresh clears the chat but keeps the user signed in. The app must not restore the old chat from browser storage.
5. **Tabs:** Each tab is its own chat, and nothing syncs between tabs except sign-out.
6. **Conversations:** One tab holds one conversation, with a New chat button. There is no history sidebar.
7. **Model:** The model sits behind a Chat Completion API that already exists. Training and serving the model are out of scope.
8. **Load for the arithmetic:** There are 1 million daily users with 10 prompts each, and the peak is five times the average.
9. **Text sizes:** A prompt has 50 tokens and an answer has 500 tokens. The model writes 50 tokens per second after a 1-second wait, and a token is about 4 characters.
10. **Concurrency:** One answer runs at a time in a chat.
11. **Scope cuts:** Attachments, voice, tools and shared chats are out of scope.
12. **Framework:** The examples use React and TypeScript, because reports say that the full-stack loop leans that way. The design works in other frameworks.
