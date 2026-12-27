# h009: Layover experiences that exactly fill the time

**Kind:** coding | **Topic:** dynamic programming on sequences, knapsack and intervals | **Roles:** MLE, SWE | **Level:** untagged | **Round:** onsite coding and tech screen, 45 minutes | **Reported:** Jun 2026 | **Mentions:** 3 | **Difficulty:** medium | **Frequency:** low

**Source:** a reported Airbnb interview (Jun 2026). The full question page was available. The base problem, Examples 1 and 2, the "at most" variant and Follow-ups 1 and 2 come from the source. The function names and everything marked as mine are my additions.

## Problem

A traveler has a layover of `total_hours` hours and wants to fill it with Airbnb experiences. You get `experiences`, a list of durations in hours. Every duration has at most one decimal place, and so does `total_hours`.

The traveler may book the same experience as many times as they like. The durations of all bookings must add up to exactly `total_hours`.

Implement `fewest_experiences(experiences, total_hours)`. It returns the smallest number of bookings that fills the layover exactly. When no combination fills it exactly, the traveler books nothing, so return 0.

Both inputs hold floats, for example `[3.0, 2.0]` and `7.0`.

## Examples

**Example 1 (from the source):** The bookings are 2.0, 2.0 and 3.0.

```text
fewest_experiences([3.0, 2.0], 7.0) -> 3
```

**Example 2 (from the source):** No combination adds up to 7.5.

```text
fewest_experiences([3.6, 2.0], 7.5) -> 0
```

**Example 3 (mine):** Two bookings of 3.0 beat one of 4.0 and two of 1.0.

```text
fewest_experiences([4.0, 3.0, 1.0], 6.0) -> 2
```

**Example 4 (mine):** Three bookings of 0.1 hours fill 0.3 hours.

```text
fewest_experiences([0.1], 0.3) -> 3
```

## Constraints

- Each duration is greater than 0 and has at most one decimal place.
- `total_hours` is at least 0 and has at most one decimal place.
- The source treats a layover of up to about 1000 hours as an easy size. It gives no limit on the number of experiences.

## Variants

**Variant A (from the source), at most the layover:** The bookings may now total `total_hours` or less. Read literally, the fewest bookings is then 0, because booking nothing is allowed. So ask what the goal is. According to the source, the common reading is to keep the traveler busy for the largest reachable number of hours. Among the plans with that total, this bank asks for the fewest bookings.

Implement `fullest_booking(experiences, total_hours)`. It returns the pair `(hours, count)`. These examples are mine.

```text
fullest_booking([3.6, 2.0], 7.5) -> (7.2, 2)
fullest_booking([5.0], 4.9)      -> (0.0, 0)
```

## Follow-ups

1. **From the source, marked as confirmed and recent:** Return the bookings themselves, and not only how many there are. Implement `fewest_experiences_plan(experiences, total_hours)`. It returns the durations of one smallest plan, longest first, or an empty list when nothing is booked. For Example 1 it returns `[3.0, 2.0, 2.0]`.
2. **From the source as an edge case:** What happens when `total_hours` is very large? The function `fewest_experiences_long_total(experiences, total_hours)` is my extension. It returns the same value as the base function, and it must still be fast for a billion hours when each experience is short.
3. **Mine:** The value 0 can mean "nothing to fill" or "no exact fill". How would you separate the two?
4. **Mine:** What changes if each experience can be booked only once?

## Assumptions

- **Meaning of 0:** The base function returns 0 both for a layover of 0 hours and for a layover with no exact fill, as the source states.
- **Exact fill:** A total that is short by 0.1 hours does not count. The base function never returns the closest lower fill.
- **Boundary:** An experience whose duration equals the layover fills it with one booking.
- **Gaps:** Travel time and breaks between experiences are ignored.
- **Decimal places:** A value may carry tiny float noise, so `0.1 + 0.2` counts as 0.3. A real second decimal, such as 2.25, raises `ValueError`.
- **Invalid input:** A duration of 0 or less, a negative layover, NaN, infinity, a boolean and any value that is not an int or a float raise `ValueError`. This also applies when the layover is 0.
- **Duplicates and order:** Repeated durations and the order of the list do not change the answer.
- **Empty list:** An empty list fills only a layover of 0 hours, so the count is 0.
- **Ties:** When several smallest plans exist, any one of them is a correct answer to Follow-up 1.
- **Variant A:** The hours come first and the number of bookings second. When nothing fits, the answer is `(0.0, 0)`.
