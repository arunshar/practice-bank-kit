# g082: Frontend chat-agent widget with streaming replies

**Metadata:** kind system-design, topic ML system design, roles Frontend and SWE, level Senior, round technical screen on system design breadth, reported May to Jul 2026, mentions 1.

**Source:** a reported Google interview (May 2026). The loop was for a senior frontend role on a platform infrastructure team at Google X. This round was the technical screen, and the candidate did not pass the loop overall.

## Problem

You are asked to design the client side of a conversational AI agent. The agent ships as a small chat widget that any third-party website can drop onto its pages. A visitor opens the widget, types a question, and holds a conversation of many turns with the agent. The agent's answer must appear on screen piece by piece while the server is still producing it.

The interviewer wants breadth across the whole frontend system. You should explain how a host site embeds and starts the widget, and how the widget stays isolated from the host page's code and styles. You should define the message data model and how the UI keeps its state. You should compare streaming transports, at minimum Server-Sent Events (SSE) and gRPC-Web. You should explain how the widget loads, caches, pages through and virtualizes a long chat history. You should explain recovery when the network drops, when the visitor refreshes the page, when a message arrives twice, and when a stream fails partway. Finally, you should name the core product and reliability metrics and cover performance, security, privacy, accessibility and observability.

The widget must run in desktop and mobile browsers, and many visitors may use it at the same time across many host sites.

## Examples (as data)

- A visitor on a retailer's product page opens the widget and sends "Does this jacket run small?". The first visible text of the reply should appear within about one second, and the rest streams in over a few seconds.
- A visitor returns the next day to the same site. The widget shows the last conversation, and older turns load as the visitor scrolls up.
- A visitor on a phone enters a tunnel while a reply is streaming. When the signal returns, the reply continues or is cleanly retried, and no text is duplicated.
- A support conversation grows to several hundred messages. Scrolling must stay smooth.

## Variants

- The reporter's short form was "design an interface for a chat agent", with topics listed as embedded widget design, streaming chat, SSE versus gRPC, virtualization, chat history caching and core metrics.
- The expanded form asks for the full embeddable widget with all the concerns listed above.
- A likely narrower variant asks only for the streaming message list component inside a first-party app, with no third-party embedding.

## Follow-ups

1. Why choose SSE over WebSockets or gRPC-Web here, and when would you switch?
2. How do you embed the widget so that the host page cannot break it and it cannot break the host page?
3. How do you keep the UI smooth while tokens arrive at high rates and markdown must be re-rendered?
4. How do you virtualize a list whose rows change height while a reply is streaming?
5. How do you cache chat history on the client, and how do you keep that cache consistent with the server?
6. What happens on a network drop, a page refresh, a duplicate message or a failed stream?
7. Which metrics would you track for product health and for reliability?
8. How do you handle security and privacy when the widget runs inside pages you do not control?
9. How do you make the streaming chat accessible to screen-reader and keyboard users?
10. How do you observe the widget in production across thousands of host sites?

## Assumptions

- **Host integration:** A host site adds one script tag with a site key. The widget appears as a launcher button in a corner, and an iframe holds the chat panel.
- **Scale:** About 10 million widget loads per day across all host sites, with 5 percent of loads opening a conversation. The numbers in the answer derive from these figures.
- **Identity:** Visitors are anonymous by default. A host may pass a signed visitor token to link conversations to its own logged-in users.
- **Reply shape:** A typical agent reply is about 500 tokens, streamed at about 50 tokens per second. Replies may contain markdown, links and code blocks.
- **Backend:** A conversation service and an LLM serving tier already exist. This design owns the widget, the edge gateway and the client contract, and it touches the model tier only where the client depends on it.
- **History retention:** The server keeps conversation history for 30 days. The client caches recent conversations locally for fast reopen.
- **Browsers:** The widget supports the last two versions of evergreen browsers on desktop and mobile. It does not support Internet Explorer.
- **Turn model:** Only one agent reply streams at a time in a conversation. A new user message while a reply streams cancels that reply first.
- **Attachments:** File and image upload is out of scope for the first version, and voice input is also out of scope.
