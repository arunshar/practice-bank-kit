# a118: Smallest time gap between a user's orders and ad events

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE | **Level:** not stated | **Round:** round type not stated, listed at 30 minutes | **Reported:** month not stated | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Amazon interview (month not stated). Only a two-sentence listing summary was available, so the interface, the limits and every example below are mine. The summary says that this is a new setting for the Smallest Difference problem (LeetCode interview question 16.06).

## Problem

An online store keeps two event streams for each user. One stream holds the times at which the user placed orders. The other stream holds the times of the user's ad events. Each stream is sorted by time, earliest first.

For each user, find the smallest absolute time difference between any one of that user's orders and any one of that user's ad events. Events of different users are never compared.

Write two functions.

- `min_time_gap(orders, ads)` takes the two sorted lists of one user and returns the smallest gap. It returns `None` when either list is empty.
- `min_gap_per_user(orders_by_user, ads_by_user)` takes two dictionaries from a user id to a sorted list of times. It returns a dictionary from each user id to that user's smallest gap.

## Examples

The source shows no examples. All of these are mine.

| Orders | Ads | Result | Reason |
|---|---|---|---|
| `[10, 40, 90]` | `[25, 47, 200]` | `7` | The order at 40 and the ad at 47 are closest. |
| `[1, 2, 3]` | `[100, 103]` | `97` | The last order and the first ad are closest. |
| `[5, 8]` | `[8, 20]` | `0` | An order and an ad share the time 8. |
| `[]` | `[4]` | `None` | There is no order, so there is no pair. |

For several users:

```text
orders_by_user = {"u1": [10, 40, 90], "u2": [100], "u3": [7]}
ads_by_user    = {"u1": [25, 47, 200], "u2": [60, 130], "u4": [7]}
result         = {"u1": 7, "u2": 30, "u3": None, "u4": None}
```

Users `u3` and `u4` both have an event at time 7, but they are different users.

## Constraints

The source gives no limits. These are my choices.

- Times are integers in one shared unit. They may be negative.
- One stream may hold up to about $10^5$ events, so checking every pair is too slow.
- A stream may contain the same time more than once.

## Variants

The source shows no variants. These three are my practice additions.

1. **Return the pair:** `closest_pair(orders, ads)` returns the pair `(order_time, ad_time)` that has the smallest gap. When several pairs tie, return the one with the earliest order, then the earliest ad. For orders `[1, 5]` and ads `[3]`, the result is `(1, 3)`.
2. **The ad must come first:** `min_gap_after_ad(orders, ads)` counts only pairs in which the ad is not later than the order. For orders `[10, 40]` and ads `[12, 30]`, the result is `10`. The closer pair of 10 and 12 does not count, because that ad came after the order.
3. **Live events:** `GapTracker` receives the events of all users one at a time, in time order. `record(user, kind, timestamp)` stores one event, where `kind` is `ORDER` or `AD`. `gap(user)` returns the smallest gap that the user has so far.

## Follow-ups

The source shows no follow-ups. An interviewer could reasonably ask these.

1. One user has 5 orders and 10 million ad events. Can you avoid reading every ad event? The function `min_time_gap_uneven(first, second)` is for this case.
2. What changes when the streams are not sorted?
3. In the live version, what changes when events can arrive late?
4. The data covers a billion events across many users and does not fit on one machine. How do you run it?

## Assumptions

- **Empty stream:** A user with no orders or no ads gets `None`. Zero would wrongly mean that two events happened at the same time.
- **Users in one dictionary only:** The result contains every user who appears in either dictionary. A user who appears in only one gets `None`.
- **Equal times:** An order and an ad at the same time have a gap of 0. In the variant where the ad must come first, an ad at the same time as the order counts.
- **Result:** The base problem returns only the size of the gap, because the summary asks for the difference and not for the pair.
- **Ties:** Ties do not affect the base result. `closest_pair` picks the earliest order, then the earliest ad.
- **Repeated times:** Repeated times are allowed, so "sorted" means that no time is smaller than the one before it.
- **Bad input:** A stream that is not sorted, or a time that is not an integer, raises `ValueError`. Booleans are not accepted as times. `min_time_gap_uneven` is the exception. It trusts the caller, because checking would read every event.
- **Live events:** Time order holds across all users. An event with a time smaller than the previous one raises `ValueError`, and so does an unknown kind. A rejected event changes nothing. Equal times are fine in any order.
- **Unknown user:** `gap(user)` returns `None` for a user who has no recorded events.
