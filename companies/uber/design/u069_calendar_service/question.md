# u069: Calendar service like Google Calendar

**Kind:** system-design | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE (the May 2026 report was a full-stack loop that leaned toward front end) | **Level:** untagged (a Jun 2026 L5a report also mentions a calendar) | **Round:** onsite system design, listed first in the May 2026 loop | **Reported month:** May and Jun 2026 | **Mentions:** 2

**Source:** a reported Uber interview (May 2026). The calendar section of the linkedin bank (l056) supplied the first version of the clock change rules and the overlap test.

## Problem

Design a calendar product where people plan their time and invite others. The design must cover five areas.

1. **Events:** A user can create, read, change and delete an event. An event can happen once, or it can repeat every day, week or month. It can have clock times, fill a whole day, or run across several days. A user can ask for reminders. An invited person can accept or decline.
2. **Conflicts:** The service finds events of the same user that overlap in time, and it shows them to that user.
3. **Queries:** A user can list events in a time range, which feeds the day, week and month screens. A user can also search by keyword.
4. **Data model:** Show how you store events, attendees, recurrence rules, reminders, and sharing with its permissions.
5. **API:** Name the main REST or gRPC calls, with the fields of each request and response.

The interviewer can then extend the problem with time zones, offline use, shared calendars and heavy traffic.

## Examples

The report gives no examples. The cases below were written for practice.

**Example 1, overlap:** One user has three events on the same day.

```text
A  10:00 to 11:00
B  10:30 to 11:30
C  11:30 to 12:00
```

A and B conflict. B and C only touch, so they do not conflict.

**Example 2, multi-day event:** An all-day event covers 24, 25 and 26 December 2026.

```text
start_date = 2026-12-24
end_date   = 2026-12-27   (the end is exclusive)
```

**Example 3, weekly event across a clock change:** A meeting repeats every Monday at 09:00 in New York. Daylight saving time ends there on 1 November 2026.

```text
Mon 26 Oct 2026  09:00 local = 13:00 UTC
Mon  2 Nov 2026  09:00 local = 14:00 UTC
```

**Example 4, monthly event on day 31:** A rule that starts on 31 January 2027 produces 31 January, 31 March and 31 May. It skips the months that have no day 31.

## Constraints

- The report gives no traffic, storage, latency or availability numbers. Ask for them, or state your own.
- Recurrence must cover at least daily, weekly and monthly rules.
- Conflicts are judged for each user, and the prompt asks the service to detect and show them. It does not ask the service to block them.
- The range query must serve three sizes: one day, one week and one month.

## Variants

1. **Short prompt:** The interviewer may only say "design Google Calendar". The Jun 2026 report gives no more than that, so the scope is yours to set.
2. **Coding form:** The Jun 2026 L5a report may have meant a small class that books an interval and rejects overlaps. That form is question u065 in this bank.
3. **Front-end emphasis:** The May 2026 loop also held a React exercise and questions about user interface work. Be ready to explain how the day view draws overlapping events.

## Follow-ups

1. How do you handle time zones, including clock changes?
2. How does the app work offline, and how does it sync afterwards?
3. How do you share a calendar with read access or edit access?
4. How do you scale and cache the service when many users are active at once?

## Assumptions

1. **Scale:** There are 100 million daily active users. Each one loads 10 calendar views and makes 1 write per day. An invited event has the organizer plus 3 guests on average.
2. **Latency and availability:** A range view returns in under 200 ms at the 99th percentile. The target for reads is 99.99% availability.
3. **Freshness:** A user sees their own write at once. A guest sees an invitation or a change within 5 seconds in the normal case.
4. **Conflict policy:** The service warns a person and still saves the event. A meeting room is an optional extension, and there the service rejects the overlap.
5. **What counts as busy:** Declined and canceled events never conflict. An all-day event is marked free by default, and the owner can change that.
6. **Intervals:** Every event is half-open and has a positive length, so events that only touch do not conflict.
7. **Recurrence:** Rules follow the iCalendar RRULE form with an interval, weekdays, and an optional count or end date. A monthly rule skips a month that lacks the day.
8. **Edits to a series:** A user can change one occurrence, one occurrence and all later ones, or the whole series.
9. **Reminders:** Each reminder belongs to one user, so two guests can have different reminders for the same event. Delivery is at least once, with removal of repeats, and should occur within 30 seconds of the due time.
10. **Permissions:** The roles are free-busy, read, edit and owner. The prompt asks only for read and edit.
11. **Time change after a response:** Moving an event sets each guest's answer back to "needs action". Changing only the title does not.
12. **Search:** It covers the title, description and location of events that the caller may read. Results may lag a write by a few seconds.
13. **Out of scope:** Video calls, attachments, billing and automatic suggestion of meeting times are left out.
