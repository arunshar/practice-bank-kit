# f086: Google Calendar frontend and API design

**Kind:** system-design | **Topic:** ML system design | **Roles:** untagged | **Level:** untagged | **Round:** untagged | **Reported month:** Aug 2026 | **Mentions:** 1 | **Difficulty:** untagged

**Tags:** API design, frontend

**Source:** a reported Snowflake interview (Aug 2026). The backend part of the answer is adapted from entry u069 in the uber bank, with a few points from entry o060 in the openai bank.

**How complete this is:** The source is one row in a trend guide. It gives the title, two keywords (API design and frontend) and a count of one mention. It gives no problem text. Everything below follows the standard form of this problem, and this bank supplies the details.

## Problem

Design the web client of a calendar product in the style of Google Calendar, and design the API that the client calls.

The standard form has these parts:

1. **Views:** A user opens a day, a week or a month and sees the events of every calendar that is switched on. The user can move to the next or previous period.
2. **Editing:** A user creates an event, opens it, changes it and deletes it. On the time grid, the user can also drag an event to a new time or stretch it to a new length.
3. **Recurring events:** An event can repeat every day, week or month. An edit can apply to one occurrence, to that occurrence and all later ones, or to the whole series.
4. **Invitations:** The organizer adds guests. A guest accepts, declines or answers "maybe", and the organizer sees the answers.

The two keywords point at the core of the round. For the frontend, explain the component structure, the client state, the drawing of overlapping events and the handling of slow or failed saves. For the API, name the calls and their fields, and explain how they treat recurrence, retries and two people who edit the same event. Then draw enough of the backend to show that the API can be served.

## Examples

The source shows no examples. This bank wrote the cases below to fix the expected behavior.

**Example 1, overlapping events in a day column:**

| Event | Time | First column | Columns filled | Columns in the group |
|---|---|---|---|---|
| A | 09:00 to 11:00 | 0 | 1 | 3 |
| B | 09:30 to 10:30 | 1 | 1 | 3 |
| C | 10:00 to 11:30 | 2 | 1 | 3 |
| D | 11:00 to 12:00 | 0 | 2 | 3 |
| E | 13:00 to 14:00 | 0 | 1 | 1 |

A and D only touch, so D can reuse column 0. D overlaps C and not B, so D can widen across column 1. E overlaps nothing and gets the full width.

**Example 2, weekly meeting across a clock change:** A meeting repeats every Monday at 09:00 in New York, where clocks go back on 1 November 2026.

```text
Mon 26 Oct 2026  09:00 local = 13:00 UTC
Mon  2 Nov 2026  09:00 local = 14:00 UTC
```

**Example 3, expected behavior of the client and the API:**

| Case | Expected result |
|---|---|
| The user drags an event from 10:00 to 11:00 on a slow network. | The block moves at once. It returns to 10:00 with a message if the server refuses the change. |
| The user drags one occurrence of a weekly series. | The client asks whether to change this one, this and later ones, or all of them. |
| The response to a create call is lost, and the client sends the call again. | Exactly one event exists. |
| Two people move the same event from the same old version. | The first save wins. The second person gets a conflict and sees both times. |
| The user clicks "next week" three times quickly. | The screen shows the third week, even if the response for the first week arrives last. |
| An all-day event covers 24, 25 and 26 December 2026. | The API sends the start date 2026-12-24 and the exclusive end date 2026-12-27. |

## Constraints

- The source gives no traffic, storage, latency or device numbers. Ask for them, or state your own.
- The source does not say which features are in scope or how deep the frontend part goes. Settle both in the first few minutes.
- The keywords name API design and frontend. They do not name storage or scaling.

## Variants

The source lists no variants. This bank added three forms that are worth preparing.

**Form A, frontend first:** The interviewer wants components, state, layout, drag and drop, accessibility and speed. The backend is a box.

**Form B, API first:** The interviewer wants resources, fields, errors, paging, versions and recurrence. The client is only a caller.

**Form C, backend first:** The interviewer turns the round toward storage, sharding, fan-out and reminders.

The entry f010 (SnowCal) has a similar name, but it is an interpreter for a small calculator language. It does not prepare you for this question. The interval problems f020 and f047 are closer to the overlap logic here.

## Follow-ups

The source lists no follow-ups. This bank added the likely ones below.

1. How do you draw overlapping events, and what does the algorithm cost?
2. How do you let a user edit one occurrence of a repeating event?
3. How does a change made elsewhere reach an open browser tab?
4. What happens when two people edit the same event?
5. How does the client work offline?
6. How do you handle time zones, clock changes and all-day events?
7. How do you keep the month view fast for a user with 20 calendars?
8. How can a person use the calendar with only a keyboard or a screen reader?
9. How would you add "find a time" for several guests?
10. How do you change the API without breaking old clients and partners?
11. How do you invite 10,000 people to one event?
12. How do you test this client?

## Assumptions

The source leaves these points open. Each one is resolved here with a stated choice.

1. **Emphasis:** The frontend and the API each get about 40% of the time, and the backend gets the rest.
2. **Client:** The main client is a web application on a laptop. Mobile applications use the same API.
3. **Views:** Day, week and month are in scope. A year view is an extension that needs only one count per day.
4. **Scale:** There are 100 million daily active users. Each one opens 10 views and makes 1 write per day. An event with guests has 3 guests on average.
5. **Latency:** The server answers a range read in under 200 ms at the 99th percentile. A view that is already in the client draws in under 100 ms.
6. **Freshness:** A user sees their own change at once. An open tab of another person shows it within 5 seconds in the normal case.
7. **Recurrence:** Rules follow the iCalendar RRULE form with daily, weekly and monthly repeats, an interval, weekdays, and an optional count or end date.
8. **Overlap:** The product draws events that overlap and still saves them. Meeting rooms are an extension, and there the server rejects the overlap.
9. **Intervals:** Every event is half-open and has a positive length, so events that only touch do not overlap.
10. **Permissions:** The roles are free-busy, read, edit and owner. Guests answer an invitation, and they cannot change the event.
11. **Offline:** Reading recent data offline is in scope. Editing offline is a follow-up.
12. **Drag step:** Dragging snaps to 15 minutes.
13. **Out of scope:** Video calls, attachments, email parsing, full-text search and reminder delivery are left out of the core design.
