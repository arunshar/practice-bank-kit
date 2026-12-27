# o060: Calendar service (Google Calendar-like)

**Metadata:** kind system-design | topic ML system design | roles SWE | level untagged | round system design, stage and length not shown | reported month not shown | mentions 1 | frequency low

**Source:** a reported OpenAI interview (month not shown). The listing shows no linked discussions, so the mention count of 1 is only a floor.

**How much was reported:** The source gives only a two-sentence summary and four topic tags. The tags are schema design, caching, data modeling and scaling. The Problem section keeps the reported part separate from the scope that this bank added.

## Problem

**Reported task:** Design a calendar product in the style of Google Calendar. A user can create events. A user can also look at the schedule for a day, a week, a month or a year.

The report names two hard parts:

1. Each of the four views must load quickly, although they cover very different amounts of time.
2. A change made on one device must appear on the user's other devices in close to real time.

**What to produce (added by this bank):**

- Agree on the scope and the targets with the interviewer.
- Define the main APIs and the schema, and name the keys that serve each view.
- Draw the read path, the write path and the update path to devices.
- Explain what is cached, how the cache is keyed and how it is invalidated.
- Explain how the data is split across machines and how the design grows.

## Examples

The report gives no examples. This bank added the cases below to fix the expected behavior.

| Case | Events | Expected result |
|---|---|---|
| Overlap with the view | An event runs from Sunday 23:00 to Monday 01:00. The user opens the week that starts on Monday. | The event appears, because it overlaps the week. |
| Event that spans months | A trip runs from 28 January to 3 February. | The trip appears in the January view and in the February view. |
| Second device | The user moves an event on a laptop while a phone is open. | The phone shows the new time within about 2 seconds. |
| Offline device | A phone is offline for two days while five events change. | The phone catches up on all five changes when it reconnects. |
| Conflicting edits | Two devices change the start time of the same event from the same old version. | The first write wins. The second gets a conflict and shows the user both times. |
| Weekly meeting and clock change | A meeting is at 09:00 every Monday in New York. Clocks go forward on 14 March 2027. | It is at 14:00 UTC on 8 March and at 13:00 UTC on 15 March. The local time stays 09:00. |

## Constraints

- The four views are day, week, month and year.
- Reads must be fast for every view, and the report gives no latency number.
- Updates must reach other devices in near real time, and the report gives no delay number.
- The report gives no user count, event rate or storage size. State your own numbers before you design.
- The tags suggest that the interviewer cares about the schema and the cache more than about the user interface.

## Variants

The report lists no variants. This bank added three forms that are worth preparing.

**Form A, one user with many devices:** There is no sharing. This is the smallest reading of the report.

**Form B, shared calendars and invitations:** One event appears in the calendars of several people. This form adds fan-out on writes and permissions.

**Form C, meeting-room booking:** Two bookings of one room must never overlap. This form needs a strongly consistent check.

## Follow-ups

The report lists no follow-ups. This bank added the likely ones below.

1. How do you store an event that repeats forever, and how do you edit only one occurrence?
2. How does the year view stay fast for a user with thousands of events?
3. How does a device that was offline catch up without downloading everything?
4. What happens when two devices edit the same event at the same time?
5. How do you invite 10,000 people to one event?
6. How do you find a free slot for eight people?
7. How do you prevent a double booking of a room?
8. How do you send reminders on time?
9. How do you handle time zones, clock changes and all-day events?
10. How do you make the service work across regions?

## Assumptions

The report leaves these points open. Each one is resolved here with a stated choice.

1. **Scale:** There are 500 million registered users and 100 million daily active users.
2. **Latency:** A view loads from the server in under 200 ms at the 95th percentile. It draws from local data in under 50 ms.
3. **Freshness:** A change reaches other online devices within 2 seconds at the 95th percentile.
4. **Sharing:** Invitations and shared calendars are in scope, because most calendar products need them. Say so, and drop them if the interviewer wants Form A.
5. **Recurring events:** They are in scope, because they change the schema. The summary does not mention them, so confirm this early.
6. **Reminders:** They are an extension, and the core design leaves room for them.
7. **Overlapping events:** People may have events that overlap. Rooms may not.
8. **Consistency:** A user always sees their own write. Other people may see it a little later.
9. **Time range:** Users look mostly at dates near today, but old events are kept.
10. **Out of scope:** Video calls, email parsing, attachments and full-text search are left out.
