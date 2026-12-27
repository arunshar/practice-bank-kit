# d040: Data model and daily active users for a fitness app

**Metadata:** kind system-design | topic ML system design | role DS (the title says data engineering and analytics engineering) | level not stated | round onsite data modeling, 60 minutes | difficulty not stated | reported month not stated | mentions 1 | reported frequency single report | source: a reported DoorDash interview (month untagged)

The source shows only a short summary of this question. The parts written for this bank are labeled below.

## Problem

You are the analytics engineer for a fitness app. The round has three parts.

1. **Schema:** Design the tables that the app and its analysts need.
2. **Metric:** State exactly what daily active users (DAU) means for this app.
3. **Query:** Write the SQL that computes DAU from the tables that you designed.

The interviewer then uses the remaining time for a few ordinary SQL questions on the same tables. Most of them need window functions.

The prompt does not list the app's features. You are expected to ask about them, or to state what you will model.

## Examples

The source gives no examples. This small event log was written for the bank, so that you can test your definition and your query. All times are in UTC.

| event_id | user | event | occurred at | user's time zone | received at |
|---|---|---|---|---|---|
| e1 | u1 | app_opened | 2026-03-02 03:30 | America/Chicago | 2026-03-02 03:30 |
| e2 | u1 | workout_started | 2026-03-02 14:00 | America/Chicago | 2026-03-02 14:00 |
| e2 | u1 | workout_started | 2026-03-02 14:00 | America/Chicago | 2026-03-02 14:01 |
| e3 | u2 | app_opened | 2026-03-01 16:00 | Asia/Tokyo | 2026-03-01 16:00 |
| e4 | u3 | background_sync | 2026-03-02 15:00 | America/Chicago | 2026-03-02 15:00 |
| e5 | u3 | workout_saved | 2026-03-03 13:00 | America/Chicago | 2026-03-05 09:00 |
| e6 | u4 | app_opened | 2026-03-02 18:00 | America/Chicago | 2026-03-02 18:00 |
| e7 | u2 | app_opened | 2026-03-03 02:00 | Asia/Tokyo | 2026-03-03 02:00 |

User u4 is an employee test account. Chicago is six hours behind UTC on these dates, and Tokyo is nine hours ahead.

**Your task on this data:** Give the DAU for 1, 2 and 3 March 2026, and explain each row that you did not count.

## Constraints

- The round lasts 60 minutes, and it covers the schema, the metric, the query and the follow-ups.
- The tags are SQL, data modeling, schema design and ETL (extract, transform, load). Two more tags are hidden in the source.
- The source gives no traffic numbers, no SQL dialect and no list of features.

## Variants

The source lists no variants.

## Follow-ups

The source says only that the follow-ups are a small set of standard SQL questions, and that window functions cover most of them. It does not list them. The set below was written for this bank as likely practice.

1. Show the 7-day moving average of DAU and the change from the same weekday one week earlier.
2. Compute weekly and monthly active users for every day, and then compute stickiness.
3. Find each user's longest streak of active days and the current streak.
4. Label each active user on each day as new, retained or resurrected.
5. Compute day 1 and day 7 retention for each cohort.
6. Return the three longest workouts for each user and activity type.
7. Mark every workout that set a personal distance record, and show a running total of distance.
8. Group events into sessions that end after 30 minutes without activity.
9. Explain how the tables handle events that arrive late, arrive twice or carry a wrong clock.

## Assumptions

- **Features:** The app records workouts such as runs, rides and strength sessions. It also stores goals and imports daily step counts. Social features and payments are out of scope.
- **Active user:** A user is active on a day when the user takes at least one deliberate action. Opening the app in the foreground, starting a workout, saving a workout and editing a goal all count.
- **Passive signals:** Background sync, automatic imports and delivered notifications do not count, because the user did nothing.
- **Day:** A day is the calendar date in the user's own time zone when the event happened. A UTC version is kept for system checks.
- **Users counted:** Only signed-in users count. Employee and test accounts are excluded. A person with a phone and a watch counts once.
- **Late data:** Mobile clients can be offline. Each daily run rebuilds the last 7 local dates, and a date is final after that.
- **Zero days:** A date without active users appears with DAU equal to 0.
- **Scale:** The design uses 10 million DAU and 30 events per active user per day. These are assumed numbers.
- **SQL dialect:** The queries use PostgreSQL syntax.
- **Months:** Monthly active users means a trailing window of 28 days, so that every window holds four of each weekday.
