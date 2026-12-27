# m130: Find broken parts from daily device snapshots

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** backend | **Level:** not stated | **Round:** not stated | **Reported month:** Dec 2026 | **Mentions:** 1

The source is a reported Meta interview (Dec 2026). A full question was available, so this entry does not rest on a title or a short summary.

## Problem
A company runs network devices. Each device holds parts, and each part has a globally unique serial number. Once a day a snapshot records which serials sit in which device, as `{day: {device: set of serials}}`.

Technicians test devices with parts that are known to be good. They plug such a part into one device, pull it out, and may plug it into another device several days later. A part that leaves a device is therefore not broken for that reason alone.

Return the serials of the broken parts, which must go back to the vendor. The rules are these.

- A part is broken when it is gone from the last device that held it, and it never shows up on any device again.
- A part that moved to another device is judged by its latest appearance.
- A device that is missing from a day's snapshot means that no data was collected for it. This proves nothing about its parts.
- A part is reported only if its last device has data on at least one later day, even an empty set, and the part is not there.
- A part that is present on the final day is healthy.
- A threshold `K` also applies. Let `last` be the day number of the final snapshot and `d` the day number of the part's last appearance. Report the part only if `last - d >= K`. Use day numbers, not positions in the list of snapshots. `K = 0` adds no restriction.

**Functions to write:**

- `find_broken_parts(snapshots, k=0)` returns the broken serials as a sorted list.
- `find_broken_parts_as_of(snapshots, day, k=0)` returns the same list when only the snapshots up to and including `day` exist. The final snapshot is then the latest one that is not after `day`.
- `solve(text)` takes the text input and returns the text output.

**Text input:** Line 1 is `K`. Line 2 is a JSON object. Its keys are day numbers written as strings, and its values are `{device: [serials]}`.

**Text output:** The broken serials in lexicographic order, separated by single spaces. The line is empty when there are none.

## Examples
**Example 1 (from the source):**

```
input:
0
{"1":{"dev-A":["S1","S2"],"dev-B":["S3","S4"],"dev-C":["S5"]},"2":{"dev-A":["S1","S2"],"dev-B":["S3","S4"],"dev-C":["S5"]},"3":{"dev-A":["S1"],"dev-B":["S3"]},"4":{"dev-A":["S1"],"dev-B":["S3"]},"5":{"dev-A":["S1"],"dev-B":["S2"]}}

output:
S3 S4
```

- `S4` is gone from `dev-B` on day 3 and later.
- `S3` is replaced on day 5.
- `S2` shows up again on `dev-B` on day 5, so it is healthy.
- `S5` is not reported, because `dev-C` never has data again.

**Example 2 (from the source):** The same snapshots with `K = 2` give `S4`.

**Example 3 (mine):** `find_broken_parts_as_of` on the snapshots of example 1, with `day = 3` and `K = 0`, gives `["S2", "S4"]`.

**Example 4 (mine):** `{1: {"a": ["x"]}, 2: {"a": []}}` gives `["x"]`. `{1: {"a": ["x"]}, 2: {"b": []}}` gives `[]`.

## Constraints
- From the source: at most 1000 days, at most $10^5$ records in total and at most $10^5$ distinct serials.
- Mine: a day is a whole number of 0 or more, given as an int or a string of ASCII digits. `K` is a whole number of 0 or more.
- Mine: a serial is a non-empty string without whitespace. The serials of one device come as a list, tuple or set, and a repeat inside it counts once.
- Mine: raise `ValueError` for a bad day, `K`, serial or shape, for a day or JSON key given twice, and for one serial on two devices on the same day.
- Mine: the days can arrive in any order.

## Variants
- **Threshold `K` (from the source):** The source presents the threshold as a follow-up parameter. It is included in the Problem above.
- **Data up to one day (mine, built from a source follow-up):** `find_broken_parts_as_of` answers the first follow-up in code.

## Follow-ups
1. The service wakes up on a random day and only has data up to that day. What would it report? (from the source)
2. You own the service. How would you reduce false positives? (from the source)

## Assumptions
- **Day order:** The JSON keys are strings, so days are compared as integers. Day `10` comes after day `9`.
- **Dates:** The source speaks of dates and calls the keys day numbers. This entry treats them as integers and subtracts them directly.
- **Same serial on two devices on one day:** The source does not cover this. One part cannot sit in two devices, so the entry treats it as bad data and raises `ValueError`.
- **Later data:** "Later" means a strictly greater day number.
- **Empty set:** A device listed with no serials has data for that day.
- **Threshold boundary:** `last - d == K` counts as broken.
- **Final snapshot:** The final day is the greatest day key, even when its device map is empty.
- **Part that comes back:** A part that returns, to any device, is judged only by its latest appearance.
- **Data up to one day:** `last` is the latest collected day that is not after the requested day. It is not the requested day itself. The contents of later snapshots are not checked.
- **Empty input:** No snapshots give an empty result.
- **Sort order:** The order is plain string order, so `S10` comes before `S2` and capital letters come before small ones.
