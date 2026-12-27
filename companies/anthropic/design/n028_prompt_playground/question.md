# n028: Design a prompt playground as a product

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, MLE | **Level:** not reported | **Round:** onsite system design (question 2), 55 minutes | **Reported month:** last asked Oct 2026 | **Mentions:** 12 related discussions on the listing, and 7 in the May to Oct 2026 trend count (the two counts overlap) | **Difficulty:** medium

**Source:** a reported Anthropic interview (Oct 2026).

## Problem

Design a web product where people write, tune, save and share prompts, much like the Anthropic Console. The round starts in a shared Google Doc that already holds three connected boxes, which are the client, the web server and the database. The interviewer asks you to leave that picture alone and to draw no further architecture. Your job is the product that runs on it.

A full answer covers six areas:

1. **User flows:** Define the main objects, which are the prompt, the version, the conversation, the message and the share link. Then show how a user creates, edits, saves and shares a prompt.
2. **Schema and indexes:** List the tables and their fields. Match each index to the query that needs it, and say where you would store a value twice and what that costs.
3. **Sharing:** Explain how a link works for three audiences, which are everyone, anyone who holds the link, and chosen accounts. Explain how an owner turns a link off, and how the server and the database cope when a link becomes very popular.
4. **Very long prompts:** Explain how the client sends a prompt of 10 MB or more and how the server stores it. Say where diffs, streaming and compression help.
5. **Many open tabs:** A user has many windows open, and each one holds a prompt of several megabytes. Explain how the client stays fast.
6. **Edge cases:** Say what a delete does to shared copies, how two conflicting versions are settled, how undo works, how a removed share comes back, and how a saved prompt becomes a real API call.

## Examples

The report gives these scale numbers and no sample prompts.

| Quantity | Value | Note |
|---|---|---|
| Total users | 1 M | given |
| Daily active users | 10 K | 1% of the total |
| Reads to writes | 80 / 20 | a read is a view or a run, and a write is a save |
| Read rate | about 0.6 per second | |
| Write rate | about 0.12 per second | |
| Average prompt | 1 KB | |
| Largest prompt | 10 MB | the editor must still respond quickly |
| 10 MB in tokens | about 2.5 M | too large for the context window of one call |
| Prompts per user | about 10 | given |
| Minimum hot storage | about 10 GB | 1 M x 10 x 1 KB |

This bank adds one practice case, which is not from the report. A user opens version 7 of a 10 MB prompt, adds one letter near the middle and presses Save. Trace what travels over the network, what the server writes, and what a person with a share link to version 7 sees afterward.

## Constraints

- The deployment shape is fixed at client, web server and database, and you should not draw a new one.
- The editor must stay responsive with a 10 MB prompt.
- A 10 MB prompt must be storable even though one model call cannot read all of it.
- The round lasts 55 minutes, and the answer is typed into the shared document.

## Variants

- **Virtual onsite:** The interviewer may lead the conversation and leave you less room to run your own plan.
- **Large prompt focus:** Some interviewers spend most of the round, and most of the grade, on very large prompts. They ask when the body should move to object storage and how to make that path faster.
- **Fixed sequence:** Some interviewers ask about large prompts, then sharing, then small edits. They move on as soon as an answer is good enough, so short answers win.

## Follow-ups

These follow-ups are reported:

1. A user keeps changing only one or two characters in a very large prompt. What happens on each change?
2. How does sharing work, and what happens when one shared prompt goes viral?
3. How do you upload and store a very large prompt?
4. How does a saved version become a real API call?
5. How fast does a revoked link stop working, and how does the lifetime of a signed URL change that answer?

These practice follow-ups were written for this bank:

6. How would you add live editing by several people at once?
7. What changes if traffic grows 1,000 times?
8. How do you stop a shared prompt from leaking secrets?

## Assumptions

1. **Read and write rates:** The rates of 0.6 and 0.12 give a ratio of 5 to 1, or 83 / 17. I treat that as 80 / 20 after rounding. It means about five reads and one explicit save per active user per day.
2. **Autosave:** The given write rate covers explicit saves only. My design adds autosave traffic, and `answer.md` counts it separately.
3. **Size limit:** The task says 10 MB or more, but the scale table gives 10 MB as the maximum. I set the launch limit at 10 MB of uncompressed text and use an upload path that allows a higher limit later.
4. **Object storage:** I treat a blob store and its CDN as part of the storage behind the web server. I would say this aloud, because the picture has only three boxes.
5. **Running a prompt:** The report does not say whether running is in scope. I assume that an existing model API runs the prompt. The design covers the saved result and the export, and it leaves out inference.
6. **What a version holds:** The body is the long user text. The model settings hold the model name, the limits, the system prompt and any short example messages.
7. **Ownership:** One user owns each prompt. The owner can name other accounts as editors or viewers.
8. **Account-only links:** The viewer must sign in and must be on that link's list of accounts.
9. **Link rights:** A link only allows viewing. Editing needs an explicit editor role.
10. **Shared content:** A link points to one fixed version by default. The owner can choose to follow the latest saved version. Drafts are never shared.
11. **Restore period:** Deleted prompts and revoked links can be restored for 30 days.
12. **Live group editing:** This is out of scope at first and appears only as a follow-up.
13. **Hidden material:** The source did not show its own solution or its follow-up answers. Everything in `answer.md` is this bank's own design.
