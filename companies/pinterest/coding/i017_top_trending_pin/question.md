# i017: Track the top trending Pin a user viewed within a time window

**Kind:** coding (topic heaps, top-k, intervals and sweep line). **Roles:** not tagged. **Level:** not tagged. **Round:** onsite coding. **Reported month:** Oct 2026. **Mentions:** 1. **Difficulty:** medium. **Source:** a reported Pinterest interview (Oct 2026).

The source describes the task, one example and two follow-ups. It gives no argument lists and no numeric limits. The signatures and limits below are choices of this bank.

## Problem

Every Pin carries a number called its trending score. A user keeps scrolling and viewing Pins. At any moment, the product wants to know which Pin is the most trending one among those that this user viewed recently. "Recently" means the past week in the basic form.

Write the class `TopPinTracker(window_seconds=ONE_WEEK)` for one user, with these methods:

- `add_new_pin(pin_id, score, viewed_at)` records that the user viewed a Pin with this score at this time.
- `remove_expired_pin(now)` makes sure that the Pin ranked first is not older than the window. It returns nothing.
- `get_top_scoring_pin(now)` returns the ID of the live Pin with the highest score, or `None` when no viewed Pin is live.

Then state the running time of each operation.

The sample data in the source has no timestamps. To make it usable as it stands, the source lets you treat the data set as the 10 most recent Pins. Write `top_of_recent(pin_scores, limit=10)` for that simple form. It takes a list of one-entry dictionaries in viewing order, with the latest view last, and returns the ID of the best Pin among the last `limit` different Pins.

## Examples

Example 1 comes from the source. Examples 2 to 6 were written for this bank.

**Example 1 (source data, no timestamps):**

```python
pin_scores = [
    {"981292206280418755": 50}, {"981292206280418756": 35},
    {"981292206280418757": 91}, {"981292206280418758": 92},
    {"981292206280418759": 3},  {"981292206280418760": 88},
    {"981292206280418761": 34}, {"981292206280418762": 9},
    {"981292206280418763": 77}, {"981292206280418764": 55},
]
top_of_recent(pin_scores)  # "981292206280418758", whose score is 92
```

**Examples 2 to 6 (with timestamps):** Each one starts with an empty `TopPinTracker(window_seconds=10)`. A view is written as `(pin_id, score, viewed_at)`.

| # | Views | Query time | Result | Reason |
|---|---|---|---|---|
| 2 | `("1", 90, 0)`, `("2", 50, 4)`, `("3", 70, 6)` | 9 | `"1"` | All three views are live. |
| 3 | the same views as example 2 | 10 | `"3"` | Pin 1 is exactly 10 seconds old, so it has expired. |
| 4 | the same views as example 2 | 16 | `None` | Every view has expired. |
| 5 | `("1", 80, 1)`, `("2", 80, 3)` | 5 | `"2"` | The scores tie, and Pin 2 was viewed later. |
| 6 | `("1", 90, 0)`, `("2", 50, 1)`, `("1", 40, 5)` | 6 | `"2"` | Pin 1 was viewed again, and its score is now 40. |

## Constraints

The source gives no limits. These are working limits for this bank.

- There are up to $10^5$ calls in any mix.
- Times and window lengths are whole seconds. Times are at least 0, and a window is at least 1.
- Scores are integers or finite floats, and they may be negative.
- Pin IDs are long numeric strings, and they stay strings.

## Variants

1. **Other window lengths (source):** Each view now has a timestamp, and the window becomes 5 minutes, 5 hours or 5 days. Use the constants `FIVE_MINUTES`, `FIVE_HOURS` and `FIVE_DAYS`.
2. **The window is chosen per query (mine):** Callers may ask for any window up to a fixed maximum on the same data. Views arrive in time order, and the score of a Pin does not fall. Write `FlexibleWindowTracker(max_window_seconds)` with `add_new_pin(pin_id, score, viewed_at)` and `get_top_scoring_pin(now, window_seconds=None)`. A missing window means the maximum one.
3. **Many users (mine):** Write `ViewedPinService(window_seconds=ONE_WEEK)` with `add_new_pin(user_id, pin_id, score, viewed_at)` and `get_top_scoring_pin(user_id, now)`.

## Follow-ups

1. **Running time (source):** What does each of the three operations cost with the structure that you chose?
2. **Changing the window (source):** What changes in the code when the window becomes 5 minutes, 5 hours or 5 days?
3. **Choice of structure (source, listed as preparation):** Compare your structure with a sorted container. Which one is better when reads dominate, and which one when inserts dominate?
4. **Memory (mine):** Can your object hold Pins that expired long ago? Write `CompactTopPinTracker`, which behaves like `TopPinTracker` and also has the read-only property `stored_entries`. Its size must be bounded by the peak number of live Pins, as the assumptions state.
5. **Live scores (mine):** Trending scores move after the view. Add `update_score(pin_id, score, now)` to `TopPinTracker`. It returns `True` when the Pin was live and got the new score, and `False` otherwise.
6. **Production (mine):** One Pin was viewed by millions of users, and its score changes every minute. How would you serve this feature?

## Assumptions

- **Window length:** The source mentions both one week and 24 hours. The default is one week, and the constructor accepts any other length.
- **Window edge:** A view at time `t` is live at time `now` when `now - t < window_seconds`. A view that is exactly `window_seconds` old has expired. A window of 1 covers only the current second.
- **Clock:** The latest time seen in any call is the clock of the object. A `now` before the clock raises `ValueError`. A `now` equal to the clock is fine. A query moves the clock forward.
- **Late views:** `TopPinTracker` accepts a `viewed_at` before the clock, because phones can send events late. A late view that has already expired has no effect.
- **Same Pin viewed twice:** A Pin counts once. The view with the latest `viewed_at` sets both its time and its score. When two views of one Pin have the same time, the later call wins. A late view that is older than the known one has no effect.
- **Equal scores:** The Pin that was viewed later ranks first. When the times are also equal, the smaller Pin ID in Python string order ranks first.
- **Score changes:** The score is the one from the latest view, until `update_score` changes it. Changing a score does not refresh the time of the view. `update_score` moves the clock to `now`.
- **`top_of_recent`:** `limit` counts different Pins. The last entry of a Pin sets its score and its place in the order. Equal scores go to the later Pin. An empty list gives `None`. An entry that is not a dictionary with exactly one Pin raises `ValueError`.
- **`FlexibleWindowTracker`:** A `viewed_at` before the clock raises `ValueError`. So does a window above the maximum. A view also raises `ValueError` when its Pin is the current answer for at least one allowed window and its new score is lower.
- **`CompactTopPinTracker`:** After any call, `stored_entries` is at most the larger of 64 and twice the highest number of Pins that were live at the same time so far.
- **`ViewedPinService`:** Each user has a separate clock. A user with no views gives `None`. A user ID is a non-empty string.
- **Invalid input:** A time must be an int of at least 0. A window or a limit must be an int of at least 1. A score must be an int or a finite float. A bool is rejected in all of these. A Pin ID must be a non-empty string, so an int ID is rejected. Every violation raises `ValueError` and leaves the object unchanged.
