# x044: JavaScript promises, closures and the event loop

**Kind:** ml-fundamentals | **Topic:** stacks, queues and monotonic structures | **Roles:** Software Engineer, ML portal team | **Level:** not stated | **Round:** second virtual onsite, round 2 (inside the design round) | **Reported month:** Apr 2026 | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Netflix interview (Apr 2026). The candidate listed the topics from memory, so the interviewer's exact wording is not known.

## Problem

You are in a design round for a web portal that serves an ML platform (x040, ml_platform_portal). The interviewer is a full-stack engineer and also checks your JavaScript knowledge. Answer these questions aloud:

1. Explain how promises differ from async/await, and explain how you handle errors.
2. Explain how you use closures.
3. Explain the event loop, including the difference between microtasks and macrotasks.

## Examples

The report gives no examples. These are spoken questions, so they have no input and output format.

## Constraints

- The questions share a 60-minute round with the portal design, so each answer must be short.
- The answers are spoken. The report mentions no coding task.
- The interviewer asks for more detail after a general answer.

## Variants

The report describes no variants. The same round also covered GraphQL, and x040 (ml_platform_portal) holds that part.

## Follow-ups

- The interviewer asked for finer detail after the first answers. The report does not say which details.
- The candidate had answered from general programming knowledge. Promises were explained through concurrency, and closures were explained through functional programming.
- The candidate then said that they had not used JavaScript for a long time, and the interviewer moved to other topics. The candidate still received a verbal offer about a week later. No formal offer followed, because the two sides did not agree on terms.

The follow-ups in `answer.md` were written for this bank. They are practice questions, and nobody reported them.

## Assumptions

1. **Wording:** The three questions above are restated from a short list of topics. I treat them as open questions that each need a one-breath answer and then detail.
2. **Error handling:** The report places error handling next to promises and async/await. I assume that the interviewer wants both styles covered.
3. **Runtime:** The setting is a web portal, so the browser is the default runtime. Node.js differences appear in a separate section.
4. **Language version:** The answers assume modern JavaScript, with `async` functions, `Promise.any`, `AbortController` and `let`.
5. **Vocabulary:** The HTML standard says "task". The interviewer says "macrotask", and I treat the two words as the same thing.
6. **Framework:** The report names no framework. React appears only as an example of a stale closure.
7. **Time:** I plan about 10 minutes for all three questions, because the design still needs most of the hour.
8. **Topic code:** The topic list has no front-end topic. C04 is the closest one, because the event loop is built from queues.
