# c053: University course registration with schema and APIs

**Metadata:** kind system-design | topic ML system design | roles SWE intern | level intern (Bachelor's) | round interview round 1, commodities engineering | difficulty fairly straightforward, in the candidate's view | reported Aug 2026 (interviewed Apr to Jun 2025) | mentions 1

**Source:** a reported Citadel interview (Aug 2026).

## Problem

A university wants an online system that lets students register for classes. You design the relational schema and the public API. You write the design as text in a shared editor, and nobody expects running code.

The data model must cover at least five things: students, departments, instructors, courses, and the sections of a course that run in a given term.

Your answer should do the following:

1. State your assumptions before anything else.
2. Lay out the main tables. Name the primary keys, foreign keys, important columns, unique constraints and indexes.
3. Specify an API for each of these actions:
   - A student searches or browses the sections of one term.
   - A student lists their own current enrollments.
   - A student enrolls in a section.
   - A student drops a section.
   - An administrator creates a section or changes an existing one.
4. Show why a section can never hold more students than its capacity, even when many requests arrive together.
5. Show why sending the same enroll request twice has the effect of sending it once.
6. Say what the caller sees when the section does not exist, the section is full, the student is already enrolled, or registration is not open.
7. Defend your trade-offs. Say which data stays normalized, and which queries deserve an index, a cache or a separate read model.

## Examples

The report gives only the course code `CS101`, as an example of a catalog entry. The other values below are made up for practice.

| Situation | Starting state | Requests | Expected result |
|---|---|---|---|
| Last seat | `CS101` section 001, capacity 30, enrolled 29 | Students A and B enroll at the same moment | One succeeds, the other gets a "section full" error, and enrolled is 30 |
| Client retry | Capacity 30, enrolled 10 | Student A sends one enroll request twice after a timeout | Both calls report the same enrollment, and enrolled is 11 |
| Repeated drop | Student A is enrolled, enrolled 11 | Student A sends the drop twice | Both calls succeed, and enrolled is 10 |
| Too early | Registration opens at 09:00 | Student A enrolls at 08:59 | The request fails with a "not open" error, and nothing changes |

## Constraints

- The number of active enrollments in a section never exceeds its capacity.
- A student has at most one active enrollment in a given section.
- A student acts only on their own enrollments, and only an administrator edits sections.
- The report gives no traffic numbers, latency targets or storage limits. Ask for them, or state your own.
- The answer is a written design. The report describes no coding part.

## Variants

- **Short form:** A one-line summary asks for a course registration system with its database schema and API. It gives no further requirements.
- **Full form:** The detailed version is the one restated above.
- **Certainty:** The candidate's own report confirms only the topic, the focus on schema and APIs, and the lack of coding. The detailed requirements come from a question write-up attached to that report.

No other variant was reported.

## Follow-ups

No technical follow-up was reported beyond the requirements above. The interviewer also asked about the candidate's previous internship project in the same round.

These practice follow-ups are not from the report:

1. Add a waitlist. Who gets a seat that opens up?
2. Enforce prerequisites, time conflicts and a credit limit, including when one student sends two requests at once.
3. Let a student swap section A for section B without risking the seat in A.
4. Thousands of students want one popular section in the first seconds. What slows down first?
5. An administrator lowers the capacity below the current enrollment. What happens?
6. A student drops a section and then enrolls again. What happens in your tables?

## Assumptions

| Open point | Choice |
|---|---|
| Course and section | A course is a catalog entry. A section is one offering of it in one term, with its own instructor, meetings and capacity. |
| Instructors | Each section has at most one instructor, who may be assigned later. |
| Registration window | The term holds the default window. A section may override it. |
| Drop period | Drops are allowed from the window opening until a separate drop deadline on the term. |
| Waitlist, prerequisites, conflicts, credit limit | They are outside the first version. The answer covers them as follow-ups. |
| Enrolling when already enrolled | The API returns 200 with the existing enrollment, because the student already has what they asked for. |
| Dropping when already dropped | The API returns 204 again and changes nothing. |
| Enrolling again after a drop | It is allowed if a seat is free. The old row becomes active again, and an event table keeps the history. |
| Registration not open | The API returns 409 with a specific error code. A 422 is also defensible. |
| Login | The university's single sign-on issues tokens. This system checks them and does not store passwords. |
| Scale | One university has 50,000 students and about 6,250 sections per term. |
| Seat counts in search | They may be a few seconds old. The enroll call always checks the database. |
| Database | One PostgreSQL primary with a synchronous standby. |
