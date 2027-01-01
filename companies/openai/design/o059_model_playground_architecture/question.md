# o059: GPT-3 playground full-stack architecture

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE (tagged full-stack, frontend, backend, API integration, streaming, React and schema design) | **Level:** not reported | **Round:** technical screen, a whiteboard discussion | **Reported month:** last asked Oct 2025 | **Mentions:** 1 (labeled a single report)

**Source:** a reported OpenAI interview (Oct 2025). The source gives the full prompt and a few notes about the format. Everything beyond the Problem section is a practice assumption of this bank.

## Problem

Design the high-level architecture of a website called "The Playground", where people can try out GPT-3. Nothing exists yet. You are the only developer, and every technical choice is yours. The goal is a picture of the whole system with its technologies and components.

**About GPT-3:** It is used through an API. You send a text, which is the prompt, and the API returns a text that continues it, which is the completion. The website is a better interface for this API.

**The site must let a user do four things:**

1. Write a prompt and get the response from the API as a stream.
2. Change parameters that affect how the model answers.
3. Save prompts that are worth keeping. A saved prompt is called a preset.
4. Load a saved preset and run it again.

**What the interviewer wants to hear:** First say which problem the site solves. Then discuss these areas:

- How does the backend organize its data?
- How does the data reach the frontend?
- How does the user interface manage its state and show the data?
- How are user actions handled?
- The layout and the visual theme may come up as well.

**The target picture:** The interviewer shows a mockup of the finished page. The prompt is plain text. The model's text follows it in the same place, and it is highlighted in green.

**Format:** You talk while you draw on a shared board. Be ready to draw how data flows between the frontend, the backend and the GPT-3 API.

## Examples

The report gives no example data beyond the mockup.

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

- **o049:** This is a chatbot whose messages live only in the browser. The playground differs because users want to save experiments and run them again.
- **o056:** This is a streaming AI feature for a very large audience, with more weight on admission control and cost.

## Follow-ups

No follow-up is reported beyond the layout and theme. These practice follow-ups were written for this bank, and `answer.md` answers them:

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
3. **Extra scope:** The report asks for presets only. This bank adds run history and share links as later steps, and the answer marks them as extras.
4. **Boundary:** The GPT-3 API already exists and streams tokens. The design owns everything between that API and the user's screen.
5. **Accounts:** Users sign in. Each user belongs to an organization, and the organization pays for usage.
6. **Traffic:** There are 200,000 daily users with 20 runs each. The peak rate is five times the average.
7. **Run size:** An average run has 500 prompt tokens and 250 output tokens, at 50 output tokens per second and 4 characters per token.
8. **Limits:** The prompt and the output together fit in a context of 4,096 tokens.
9. **Latency goal:** The first text appears within 1 second for 95% of runs when the model has capacity.
10. **Concurrency:** One editor tab has one active run. One user can have at most three active runs.
11. **Retention:** Presets stay until the user deletes them. Run history stays for 30 days, and an organization can turn it off.
12. **Out of scope:** The first version has no file upload, fine-tuning, live group editing or public gallery.
13. **Round length:** The report gives none. Practice with 60 minutes, which is the usual length of a design round in this loop.
