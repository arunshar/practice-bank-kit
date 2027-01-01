# r001: Delivery driver billing with payments and peak active drivers

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** not stated, and one report is a senior phone screen | **Round:** phone screen and onsite coding, 60 minutes, AI allowed in many sessions (one version without AI lasted 45 minutes) | **Reported:** May to Nov 2026, last asked 4 Nov 2026 | **Mentions:** 13 in the trend guide, with 21 linked discussions | **Difficulty:** hard

**Source:** a reported Rippling interview (Nov 2026). The question page was available. Its approach section and the answers to its follow-ups were not available, so the solution in this folder is original.

## Problem

Build an in-memory service that works out what a delivery company owes its drivers. The company has tens of thousands of drivers, and each one completes hundreds of deliveries per week. A delivery is recorded right after it finishes. You do not need persistence or thread safety.

The interviewer reveals the problem in parts.

**Part 1, cost:** Each driver has an hourly rate in dollars. A delivery costs `rate * (end - start) / 3600`, with times in Unix seconds. A driver may have several deliveries running at once, and each one is paid in full.

- `add_driver` registers a driver and an hourly rate.
- `record_delivery` stores one finished delivery of a driver who already exists.
- `get_total_cost` returns the cost of all recorded deliveries, whether or not they were paid. It should take O(1) amortized time.
- `update_driver_rate` appears in newer sessions. It sets a new rate from a given time onward. Ask how to price a delivery that is running when the rate changes.

**Part 2, payments:** The company pays its drivers up to a point in time.

- `pay_up_to(cutoff_time)` pays every delivery with `end_time <= cutoff_time`. Each delivery is paid exactly once.
- `get_unpaid_amount()` returns the recorded cost that is not paid yet, in O(1) time. Some sessions call it `get_total_cost_unpaid`.

**Part 3, activity:** `max_simultaneous_drivers_in_past_24_hours(now)` looks at the window `[now - 86400, now]`. It returns the largest number of different drivers who were active at the same instant. It counts drivers, so two overlapping deliveries of one driver count once.

```python
class DeliveryBillingSystem:
    def add_driver(self, driver_id: int, usd_hourly_rate: float) -> None: ...
    def update_driver_rate(self, driver_id: int, new_rate: float, effective_time: int) -> None: ...
    def record_delivery(self, driver_id: int, start_time: int, end_time: int) -> None: ...
    def get_total_cost(self) -> float: ...
    def pay_up_to(self, cutoff_time: int) -> None: ...
    def get_unpaid_amount(self) -> float: ...
    def max_simultaneous_drivers_in_past_24_hours(self, now: int) -> int: ...
```

Some sessions give no template, so you write the class yourself.

## Examples

These examples come from the source.

| Case | Result |
|---|---|
| Rate 10.00, one delivery of 1 hour 30 minutes | The total is 15.00. |
| `add_driver(1, 10.00)`, `record_delivery(1, 100, 3700)` | `get_total_cost() == 10.00` |
| Driver 1 works 1:00 to 2:00 and 1:30 to 3:00 | Driver 1 is active from 1:00 to 3:00 and counts as 1 the whole time. |

These examples were written for this bank.

| Case | Result |
|---|---|
| Rates 10 and 20, driver 1 works `[0, 3600)`, driver 2 works `[1, 3601)`, then `pay_up_to(3600)` | The unpaid amount falls from 30.00 to 20.00, and the total stays 30.00. |
| Driver 1 works `[100, 200)` and driver 2 works `[200, 300)`, `now = 1000` | The peak is 1. |
| Driver 1 works `[100, 200)` and driver 2 works `[150, 201)` | The peak is 2 at `now = 86599` and 1 at `now = 86600`. |

## Constraints

- Times are 64-bit integers in Unix seconds.
- Every delivery satisfies `0 < end_time - start_time <= 10800`, which is 3 hours.
- `end_time` is already in the past when the delivery is recorded.
- The cutoffs passed to `pay_up_to` never decrease in the base version.
- `get_total_cost` and `get_unpaid_amount` should take O(1) time. Some interviewers ask for the time and space cost of every method.

## Variants

**Variant 1, cutoffs in any order:** `pay_up_to` may repeat a cutoff or receive an earlier one. It must never pay a delivery twice. Settle this point before you code.

**Variant 2, delivery ids and one final rounding:** This version has four operations and no payments.

```python
class HistoricalRateBilling:
    def __init__(self, half_cent_rule: str = "half_up") -> None: ...
    def add_driver(self, driver_id: int, usd_hourly_rate: float) -> None: ...
    def record_delivery(self, delivery_id, driver_id: int, start_time: int, end_time: int) -> bool: ...
    def update_driver_rate(self, driver_id: int, new_rate: float, effective_time: int) -> None: ...
    def get_total_cost(self) -> str: ...
    def get_exact_total(self) -> Fraction: ...  # added in this bank, so a test can see the exact total
```

- Delivery ids are unique across all drivers. A second submission of the same id is ignored.
- A delivery longer than 3 hours is ignored.
- Overlapping deliveries of one driver are billed separately.
- The rate in effect at the start prices the whole delivery. A later update does not change a delivery that is already recorded.
- The total is a string with exactly two decimals, such as `'135.30'`. Neither a stored charge nor the running sum may lose fractions of a cent. Rounding applies to the returned string alone.
- You choose the time format, with a precision of at least one second.
- The interviewer expects good object-oriented design. You should also say where your code differs from production code.

The source gives these examples for Variant 2.

| Rate | Delivery | Exact cost | Rounded too early |
|---|---|---|---|
| 15.15 | 1.5 hours | 22.725 | 22.73 |
| 15.15 | 0.5 hours | 7.575 | 7.58 |
| | Total | `'30.30'` is correct | 30.31 is wrong |

When a rate of 15.15 changes to 30 at 04:30, a delivery from 04:15 to 05:15 costs 15.15. A delivery from 04:40 to 05:40 costs 30.00.

**Variant 3, peak windows:** Return the time windows in which the peak holds, along with the count. This bank names the method `peak_driver_windows_in_past_24_hours(now) -> tuple[int, list[tuple[int, int]]]`.

**Variant 4, split pricing (from this bank):** The base prompt leaves open how to price a delivery that spans a rate change. With `DeliveryBillingSystem(split_on_rate_change=True)`, each second is priced at the rate in effect in that second.

## Follow-ups

1. Add a query for the amount owed to one driver. This bank names it `get_driver_unpaid_amount(driver_id) -> float`.
2. Return the exact peak window or windows, and not only the count.
3. Make the activity query cheap when a dashboard calls it every second.
4. Enforce a limit, such as at most 3 active deliveries per driver at once. This bank uses `DeliveryBillingSystem(max_active_per_driver=3)` and raises `ActiveLimitError`, a subclass of `ValueError`.
5. A test fails. How would you keep investigating with more time? In one report a test expected 65.90 and the code returned 101.00.
6. Where would this code differ in production?
7. Why is it not good enough to store money as `float` and round to two decimals? What is correct?

## Assumptions

The source leaves these points open, and this bank makes the following choices.

- **Activity:** A delivery is active on `[start, end)`. A driver who stops at time t does not overlap a driver who starts at time t. The window `[now - 86400, now]` includes both of its ends.
- **Window edges:** A delivery that ends exactly at `now - 86400` does not count. A delivery that starts exactly at `now` counts.
- **Peak windows:** The windows are sorted and as long as possible, and they are cut to the 24-hour window. A handover at one instant that keeps the count at the peak does not split a window. The pair `(now, now)` means that only the instant `now` has the peak. A peak of 0 gives `(0, [])`.
- **Argument `now`:** One reported signature makes `now` optional. It is required here, so that every call is repeatable.
- **Rate change:** The rate at the start prices the whole delivery by default, as in Variant 2. A rate that takes effect exactly at the start applies.
- **Order of rate updates:** Updates may arrive in any order of effective time. Each one holds until the next later change. When two updates share an effective time, the latest call wins. A backdated update affects only deliveries that are recorded after the call.
- **Late records:** `pay_up_to` pays only what is recorded at the time of the call. A delivery that is recorded later stays unpaid until the next call that covers it.
- **Money:** A rate is a whole number of cents, from 0 to 1,000,000 dollars per hour. It may be an `int`, `float`, `str` or `Decimal`. A string holds only ASCII digits and an optional decimal part, such as `"15.15"`. Any other rate raises `ValueError`. `get_total_cost` in the base class returns the float nearest to the exact total, and it does not round to cents.
- **Half cents in Variant 2:** The default is half-up, and `half_even` is available through the constructor. The source does not settle the rule.
- **Ignored deliveries in Variant 2:** `record_delivery` returns `True` when it accepts a delivery and `False` when it ignores one. A delivery that is ignored for its length does not use up its id. A repeated id is ignored whatever its other fields say.
- **Invalid input:** An unknown driver, a repeated `add_driver`, a time that is negative or not an integer, and an end that is not after the start all raise `ValueError`. So do a time above `2**63 - 1`, a delivery id that is not an `int` or a `str` (a `bool` is not accepted), a half-cent rule other than `half_up` and `half_even`, and a limit on active deliveries below 1. A delivery over 3 hours also raises `ValueError` in the base class. A rejected call changes nothing.
- **Driver ids:** Any integer is a valid id, and `bool` is not accepted.
