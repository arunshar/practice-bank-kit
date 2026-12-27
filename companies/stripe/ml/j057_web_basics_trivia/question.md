# j057: Web fundamentals: async JavaScript, CSS classes and HTTP verbs

**Kind:** ml-fundamentals (spoken web fundamentals) | **Topic:** arrays, hashing and prefix sums | **Roles:** Frontend developer (forward deployed engineer style loop) | **Level:** untagged | **Round:** round 1, before the onsite, together with React debugging | **Reported:** Aug 2026 | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Stripe interview (Aug 2026).

## Problem

The first round of a frontend loop has three parts. You debug a React component, you answer short spoken questions on frontend and backend basics, and you explain your motivation. This entry covers the spoken questions and the motivation part. The debugging part is question j032 in this bank.

The report names three topics and gives no exact wording. Answer these prompts aloud, as an interviewer would probably phrase them:

1. **Async JavaScript race condition:** JavaScript runs your code on one thread. Explain how a race condition can still happen, give an example, and say how you would fix it.
2. **CSS classes:** Explain what a CSS class is and how you use one. Then say which rule wins when several rules set the same property on one element.
3. **HTTP verbs:** Name the main HTTP methods and say when to use each one. Explain which are safe, which are idempotent, and why that matters for a payment.
4. **Motivation:** Explain why you want this role at Stripe.

## Examples

The source gives no worked examples for the spoken questions. The items below are our own practice data, except the timeline, which comes from the paired debugging question.

**Race timeline:**

| Time | Event |
|---|---|
| 0 ms | The user selects A, and request A is sent. |
| 10 ms | The user selects B, and request B is sent. |
| 50 ms | Response B arrives. |
| 100 ms | Response A arrives. |

The screen must end on B.

**CSS practice:** The element is `<button class="btn primary">`. The style sheet holds these rules in this order. Say which color the button text gets.

```css
.btn.primary { color: green; }
.primary     { color: blue; }
.btn         { color: red; }
```

**HTTP practice:** A client sends a request to create a charge, and the connection drops before any response arrives. Say what the client should do next.

## Constraints

- The candidate described the questions in this loop as new, still being calibrated and not hard in themselves. A short, exact answer therefore matters more than a rare fact.
- We assume that the answers are spoken and that no code is required. A short snippet is welcome when it makes a point faster.
- Plan on less than one minute for each first answer, because the same round also holds the debugging task.
- Each answer should have one exact definition and one concrete example.
- The HTTP answer should separate safe from idempotent, because the two are often confused.

## Variants

- The source lists no variants of these questions.
- The same loop returns to async race conditions in a later onsite round. There the interviewer plays a customer who has trouble with an SDK, and you debug it together. No code or rules were reported for that round.

## Follow-ups

The source lists no follow-ups. The follow-ups in `answer.md` are our own practice questions.

## Assumptions

- **Exact wording:** The report names only the topics, so the four prompts are our own wording of the likely questions.
- **Meaning of "CSS classes":** We take it to mean class selectors, combined classes, specificity and the cascade. Naming and scoping of classes come second.
- **Meaning of "HTTP verbs":** We take it to mean GET, POST, PUT, PATCH and DELETE. HEAD and OPTIONS get one line each.
- **Backend questions:** The report says that the questions cover the backend too, and HTTP verbs is the only backend topic it names. We add status codes and caching as rapid-fire practice.
- **Motivation:** The report gives this part in one word. We assume the standard question of why you want this role at this company.
- **Month:** The post is dated Aug 2026, but its header places the interview in April to June 2026, and its text speaks of six months earlier. We keep Aug 2026 as the reported month.
- **Round length:** No length is given. We plan about four minutes for all the first answers.
- **AI tools:** The report describes AI assistance only in a later onsite round, so we assume no AI here.
- **Environment:** We assume modern browsers with native `fetch`, promises and `AbortController`.
