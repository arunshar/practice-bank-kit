# f075: Cross-platform logging library

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** not stated | **Round:** design round of 60 minutes, and a phone-screen version | **Reported month:** not stated on the question card, and one report is counted in a guide dated May 2026 | **Mentions:** 2

**Source:** a reported Snowflake interview (month not stated). Only a short summary was visible, and its last sentence was cut off. The source rates the frequency low and gives no difficulty. The sections below mark every part that was added for practice.

## Problem

Your company has web apps and mobile apps. Their developers need one logging library that works in both kinds of client. App code calls the library to record events, and the library delivers those events to a backend.

The library must not make the app slower for the user. This is the main requirement in the report.

Design the library and the path that the logs take to the backend. Spend most of the time on one question: what should the library do when the app logs more and more events? Explain how batching helps, where it stops helping, and how the library reacts when it cannot send events as fast as the app creates them.

## Examples

The source shows no examples. These three cases were added for practice.

| Case | Input | What a good design does |
|---|---|---|
| Normal use | One event every 6 seconds on a good network | It sends small batches on a timer, and the user notices nothing. |
| Log storm | A bug in a loop logs 1,000 events per second | Memory stays under its limit, the app stays smooth, and the lost events are counted. |
| Offline | A phone has no network for two days, and then it reconnects | Stored events arrive later, errors go first, and retries do not create duplicate rows. |

## Constraints

The source states these points:

- The library runs in web clients and in mobile clients.
- It sends logs to a backend.
- It must not degrade performance on the client.
- The interviewer presses on backpressure against batching as call volume grows.

The source gives no numbers for traffic, event size, latency, loss or retention. The Assumptions section sets them.

## Variants

1. **Pluggable sinks, from a phone screen:** The library sends events to destinations that the developer can add or swap. The visible text ends there, so the other rules are unknown.
2. **Collection API focus:** The May 2026 guide describes the question with three ideas, which are an API for collection, batching, and backpressure caused by volume. Be ready to define the client API and the ingestion API in detail.

## Follow-ups

The source shows no follow-ups for this question. The same guide says that Snowflake design interviewers go deep on lock contention and batch backpressure, and that they ask for pseudocode which acquires and releases locks. These likely follow-ups were added for practice.

1. Call volume grows by 100 times on one device. What happens at each stage?
2. The backend is down for one hour. What happens during the outage and just after it?
3. Many threads log at the same time. Where is the lock, and how long is it held?
4. The user closes the tab, or the operating system kills the app. Which events survive?
5. How do you stop duplicates when a response is lost?
6. How do you prove that the library does not slow the app?
7. How do you turn off a noisy event without a new app release?
8. How do you handle personal data and withdrawn consent?

## Assumptions

- **Clients:** The library supports browsers, iOS and Android. Server-side logging is out of scope.
- **Scale:** There are 50 million active devices per day. Each keeps 300 events per day over 30 minutes of foreground use, at 500 bytes per event.
- **Peak:** The peak rate is three times the average rate.
- **Performance target:** A log call takes under 50 microseconds at p99 on a mid-range phone. It never waits for the disk or the network.
- **Resource limits:** Memory is limited to 1 MB. Disk is limited to 5 MB on mobile and 2 MB on the web.
- **Loss tolerance:** Debug and info events may be lost under pressure. Error events are kept as long as possible, but no client can promise zero loss. The library counts what it drops.
- **Delivery:** Events that reach the client disk are sent at least once. The backend removes duplicates by event ID.
- **Offline behavior:** Events wait on disk for up to 7 days.
- **Freshness:** Error events are searchable within one minute when the device is online. Other events may take five minutes.
- **Privacy:** The app collects logs only when the user's consent state allows it. Fields come from an approved list, and the library removes known sensitive fields before it stores an event.
- **Sinks:** Each sink has its own queue and its own failure handling. The default setup has a console sink for development and a remote sink for production.
- **Order:** Events are ordered inside one session. No order is promised across devices.
