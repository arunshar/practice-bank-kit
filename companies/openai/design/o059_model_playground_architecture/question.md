# o059: GPT-3 playground full-stack architecture

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE (tagged full-stack, frontend, backend and API integration) | **Level:** not reported | **Round:** not reported | **Reported month:** not shown | **Mentions:** 1 (labeled a single report)

**Source:** a reported OpenAI interview (month not shown). Only a short summary card was visible, and its last sentence was cut off. Treat every detail beyond the Problem section as a practice assumption.

## Problem

Design the high-level architecture of a website where people can try out GPT-3. The interviewer wants both halves of the system. You should explain how the backend organizes its data, and you should explain how the frontend manages its state.

The visible part of the prompt names three jobs for the site:

1. **Prompts:** The site accepts a prompt that the user writes.
2. **Streaming:** The site shows the model's response as a stream while the model produces it.
3. **Parameters:** The site lets the user manage the settings that go with a prompt.

The list of jobs continued past the point where the summary was cut off, so the real prompt asks for at least one more item. Ask the interviewer what else is in scope.

## Examples

The report gives no example data.

The bank adds this practice example. It shows one run that you can trace through your design.

```text
prompt:      "Write a tagline for an ice cream shop."
parameters:  model = a GPT-3 model, temperature = 0.7, top_p = 1, max_tokens = 60, stop = ["\n\n"]
response:    arrives as small pieces of text, then an end signal with a finish reason and token counts
```

## Constraints

The report gives no numbers for users, traffic, latency, prompt size or cost, and it gives no round length. State your own numbers before you design. The Assumptions section lists the ones that `answer.md` uses.

## Variants

No variant is reported. Two related questions in this bank change one main rule:

- **o049:** This is a chatbot whose messages live only in the browser. The playground differs because users want to save, compare and share experiments.
- **o056:** This is a streaming AI feature for a very large audience, with more weight on admission control and cost.

## Follow-ups

No follow-up is reported. These practice follow-ups were written for this bank, and `answer.md` answers them:

1. How do you add a side-by-side view that compares two models or two settings?
2. How does the design change when the model takes a list of chat messages and not one block of text?
3. How do you let a user share a prompt safely?
4. A user wants the exact same output again. What can you promise?
5. How do you let users test one prompt against 1,000 saved inputs?
6. How do you stop one user from spending all of the capacity or all of the money?
7. What changes at 10 times the traffic?
8. A team wants to edit one preset together. What do you add?

## Assumptions

1. **Purpose:** The user is a developer or writer who experiments with prompts. The site is not a consumer chat product.
2. **Interaction:** GPT-3 is a text completion model. The main screen is one text document, and the model's text is added after the prompt in that document.
3. **Missing part of the prompt:** I assume that the cut-off text covers saved work. The design therefore includes presets, run history and share links.
4. **Boundary:** An inference service already exists and streams tokens. The design owns everything between that service and the user's screen.
5. **Accounts:** Users sign in. Each user belongs to an organization, and the organization pays for usage.
6. **Traffic:** There are 200,000 daily users with 20 runs each. The peak rate is five times the average.
7. **Run size:** An average run has 500 prompt tokens and 250 output tokens, at 50 output tokens per second and 4 characters per token.
8. **Limits:** The prompt and the output together fit in a context of 4,096 tokens.
9. **Latency goal:** The first text appears within 1 second for 95% of runs when the model has capacity.
10. **Concurrency:** One editor tab has one active run. One user can have at most three active runs.
11. **Retention:** Presets stay until the user deletes them. Run history stays for 30 days, and an organization can turn it off.
12. **Out of scope:** The first version has no file upload, fine-tuning, live group editing or public gallery.
13. **Round length:** Practice with 60 minutes, which is the usual length of a design round in this loop.
