# g075: Find when a lost item went missing in 30 days of recordings

**Metadata:** kind coding, topic binary search on index and on answer, roles SWE, level L4, round tech phone screen (Round 2), interviews Apr to Jun 2026, report dated Aug 2026, mentions 1.

**Source:** a reported Google interview (Aug 2026). The same phone screen also asked g070.

## Problem

Someone lost an item, and a camera has recorded the spot where it was kept for the last 30 days. You must find the minute when the item went missing.

The recordings sit in 30 folders, one folder per day. Each folder holds 24 files, one per hour, and each file covers minutes 0 through 59.

You can call `checkObject(day, hour, minute)`, which returns true when the item is visible in that minute. Every call has a latency that depends on what is already open:

| Step | Latency |
|---|---|
| Switch into a different day folder | 2 seconds |
| Open a different hour file in the current folder | 500 ms |
| Check one minute in the open file | 100 ms |

Design the search with the lowest latency and return the minute, or the boundary minutes, when the item disappeared.

## Examples as data

The source gives no concrete timeline, so these examples use the same storage layout. Day 0 is the oldest day and day 29 is the most recent.

| Presence timeline | Expected answer (first absent minute) |
|---|---|
| Present until day 17, 13:41, absent from day 17, 13:42 on | (17, 13, 42) |
| Present for all 43,200 minutes | None (never missing) |
| Absent from day 0, 00:00 | (0, 0, 0) |
| Present until day 29, 23:58, absent at 23:59 | (29, 23, 59) |

A full scan costs $30 \cdot 2 + 720 \cdot 0.5 + 43{,}200 \cdot 0.1 = 4{,}740$ seconds. The target answer finishes in under 20 seconds.

## Variants

1. **Boundary:** Return both the last minute the item was present and the first minute it was absent.
2. **Reappearance:** The item can vanish and come back (someone moves it and returns it). Return every interval of absence.

## Follow-ups

1. The most recent 10 days live in cold storage, and retrieving them takes 10 minutes. How does the strategy change?
2. You have 100 workers that can call `checkObject` in parallel. How fast can you go?

## Assumptions:

- Presence is monotone in the base problem. The item is present up to some minute and absent from then on, so one flip point exists.
- The answer is the first absent minute. The boundary variant also returns the last present minute.
- If the item is present in every minute, the answer is None. If it is absent at day 0, 00:00, the answer is that minute, since the true loss happened before the window.
- A reader keeps one day folder and one hour file open at a time. Switching to a new day closes the hour file, so the first check in a new day pays $2 + 0.5 + 0.1 = 2.6$ seconds.
- Checking another minute in the open file costs 0.1 seconds, and another hour in the open folder costs 0.6 seconds.
- For follow-up 1, one 10 minute retrieval unlocks all 10 cold days. The code also supports a model where each cold day needs its own retrieval.
- For follow-up 2, each worker keeps its own open folder and file. A parallel round lasts as long as its slowest call.
- `checkObject` is exact, with no detection noise.
