# s132: Rapid-fire fundamentals: thread safety, deadlock, arrays and linked lists

**Kind:** ml-fundamentals (spoken computer science fundamentals) | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** untagged, with SDE II or Senior SWE given as an example loop | **Round:** onsite coding | **Reported:** Sep 2026 and Oct 2026 | **Mentions:** 2 | **Difficulty:** untagged | **Frequency:** low, marked new or rising

**Source:** reported Microsoft interviews (Sep 2026 and Oct 2026).

## Problem

The interviewer asks a quick series of spoken questions about computer science basics. The same interview also holds behavioral questions and a coding problem. In one reported case this was the opening round of the loop. Answer these four questions aloud, without code:

1. Explain in your own terms what it means for code to be thread safe.
2. Define a deadlock.
3. Name the ways you know to prevent a deadlock or to resolve one.
4. Compare arrays with linked lists.

## Examples

The source gives no worked examples. A good answer supplies its own example for each definition.

## Constraints

- The questions are short and come quickly, and the remaining time goes to coding.
- Each definition should take less than one minute to say aloud.
- One exact definition and one concrete example score better than a long or vague explanation.
- The deadlock answer should include at least three prevention strategies.
- The array and linked list answer should cover memory layout, access cost, and the cost of an insert or a delete.

## Variants

- The source lists no variants of these four questions.
- Other reports mention short questions on algorithm concepts, Java concepts and basic data structures, but they do not list the questions. The rapid-fire section of `answer.md` covers likely ones, and those are our own additions.

## Follow-ups

1. How would you resolve a deadlock? This follow-up usually comes right after the definition.

The source lists only this follow-up. The further follow-ups in `answer.md` are our own practice questions.

## Assumptions

- **Source answers:** The suggested approach and the follow-up answer were not available in the source. Every answer in `answer.md` is therefore our own.
- **Language:** No language is named. The answers are language neutral, and they use Python for snippets with notes on Java and C++ where the behavior differs.
- **Array:** "Array" means a contiguous block of equal-size slots. The dynamic array (Python `list`, Java `ArrayList`, C++ `std::vector`) is discussed as its growable form.
- **Linked list:** The list is singly linked unless the answer says doubly linked.
- **Prevent and resolve:** The third question mixes two ideas. We treat prevention and avoidance as acting before a deadlock, and detection and recovery as acting after one.
- **Time budget:** We plan about four minutes for all four answers, which leaves most of the hour for coding.
- **Deadlock scope:** We answer for threads and locks in one process first, and then mention database transactions as the example of detection.
