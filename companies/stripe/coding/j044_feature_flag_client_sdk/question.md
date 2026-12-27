# j044: Feature flag SDK

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level untagged | round coding with object design, 45 minutes | reported month untagged | mentions 1 (a single report with no linked discussion) | difficulty medium

**Source:** a reported Stripe interview. **Only a two-sentence summary and the tags were available.** The tags are object design, caching and API integration. The source says that the SDK serves internal services, manages and evaluates flags, and has a simple lookup API. It also names latency, update propagation, reliability and targeting rules such as percentage rollouts. Every signature, data format, example, variant and follow-up below is mine.

## Problem

Internal services need to turn features on and off without a deploy. Build the SDK that they import. A service asks for a flag on almost every request, so a lookup must be fast, and a problem in the flag service must not break the calling service.

A **unit** is the thing that a flag is decided for, such as a user or a merchant. The caller passes its id and may pass extra attributes, such as a country.

- **Part 1, lookups:** Return a flag's value for a unit. Return the caller's default when the flag is unknown or no data has arrived. A lookup makes no network call and raises no exception.
- **Part 2, targeting:** A flag has an ordered list of rules. A rule can require conditions on attributes, and it can admit only a percentage of units. The same unit gets the same answer on every call, in every process and after every restart. Raising the percentage only adds units. Two flags at the same percentage pick different sets of units.
- **Part 3, updates and outages:** The client gets new data by polling and by push. During an outage it keeps the last good data. Older data must not replace newer data.
- **Part 4, managing flags:** An in-memory store stands in for the flag service. It creates, replaces and deletes flags, and it notifies subscribers.

Write these names:

```python
FULL_ROLLOUT = 10_000

@dataclass(frozen=True)
class Evaluation:
    flag_key: str; value: Any; reason: str
    version: Optional[int] = None; rule_index: Optional[int] = None

class FlagClient:
    def __init__(self, fetch, *, refresh_seconds=30.0, max_backoff_seconds=300.0,
                 bootstrap=None, on_evaluation=None, clock=time.monotonic): ...
    def is_enabled(self, flag_key, unit_id, attributes=None, default=False): ...
    def get_value(self, flag_key, unit_id, default, attributes=None): ...
    def evaluate(self, flag_key, unit_id, default, attributes=None): ...  # Evaluation
    def view(self): ...              # the same three lookups, fixed to the current version
    def refresh(self): ...           # fetch now; True when newer data is in use
    def poll(self): ...              # refresh only when it is due
    def apply_snapshot(self, raw): ...   # pushed data; True when newer data is in use
    def start(self): ...             # refresh in the background
    def close(self): ...
    def age_seconds(self): ...       # seconds since the data was confirmed, or None
    version                          # property, None before any data
    consecutive_failures             # property

class FlagStore:
    def put_flag(self, flag_key, definition): ...   # new version
    def delete_flag(self, flag_key): ...            # new version, KeyError when unknown
    def snapshot(self): ...
    def subscribe(self, callback): ...              # returns a function that unsubscribes
```

`fetch` takes no arguments. It returns a snapshot of all flags or raises. `clock` returns seconds. `on_evaluation` receives every `Evaluation`.

A snapshot is plain JSON-style data:

```python
{"version": 3,
 "flags": {
   "new_checkout": {
     "enabled": True,          # False sends off_value to everyone
     "off_value": False,
     "fallthrough": False,     # used when no rule applies
     "rules": [
       {"conditions": [{"attribute": "country", "op": "in", "operand": ["US", "CA"]}],
        "rollout_bps": 10000,  # hundredths of a percent, so 2500 is 25 percent
        "value": True},
       {"conditions": [{"attribute": "unit_id", "op": "in", "operand": ["merchant_7"]}],
        "value": True}]}}}
```

`rules`, `conditions` and `rollout_bps` are optional. They default to no rules, no conditions and 10000. The operators are `in` and `not_in` with a list, and `gte` and `lt` with a number.

The first rule that applies decides the value. A rule applies when all its conditions hold and the unit is inside its rollout. If the unit is outside the rollout, evaluation goes on to the next rule.

The reason words are `RULE`, `FALLTHROUGH`, `OFF`, `NOT_FOUND`, `NOT_READY`, `TYPE_MISMATCH` and `ERROR`.

## Examples

The source shows no examples. These three are mine, and all of them are in the tests.

**Example 1:** The client holds the snapshot above (version 3).

| Call | Result |
|---|---|
| `is_enabled("new_checkout", "merchant_1", {"country": "US"})` | `True` |
| `is_enabled("new_checkout", "merchant_1", {"country": "FR"})` | `False` |
| `is_enabled("new_checkout", "merchant_7", {"country": "FR"})` | `True` |
| `is_enabled("missing", "merchant_1")` | `False` |
| `is_enabled("missing", "merchant_1", default=True)` | `True` |
| `evaluate("new_checkout", "merchant_7", False, {"country": "FR"})` | `Evaluation("new_checkout", True, "RULE", 3, 1)` |

**Example 2:** Version 4 sets `enabled` to `False`. Now `evaluate("new_checkout", "merchant_7", True, {"country": "US"})` gives `Evaluation("new_checkout", False, "OFF", 4, None)`.

**Example 3:** The poll interval is 30 seconds, and flag `a` has `fallthrough` set to `True`.

| Time | Event | Result |
|---|---|---|
| 0 | lookup of `a` before any fetch | the default, reason `NOT_READY` |
| 0 | `poll()` succeeds | `True`, and `a` is on |
| 30 | `poll()` fails with a timeout | `False`, `a` is still on, the age is 30 and there is 1 failure |

## Constraints

The source gives no limits. I plan for these:

- A client holds up to a few thousand flags, and a flag has up to a few dozen rules.
- Many threads read flags while one thread updates them.
- A flag changes rarely compared with how often it is read.
- Use only the Python standard library.

## Variants

The source shows no variants. These two are mine, and the code covers both.

1. **Weighted values:** A rule can hold `"split": [["red", 5000], ["blue", 5000]]` in place of `value`. The weights are non-negative integers that add up to 10000. Each admitted unit gets one value, and it keeps that value. The split stays even when the rollout is small.
2. **One version for a whole request:** `view()` returns lookups that stay on one version, even if new data arrives during the request.

## Follow-ups

The source shows no follow-ups. The first four grow from the themes that it names, and the rest are likely next questions.

1. How fast is a lookup, and what would you measure?
2. How quickly does a change reach every client? Compare polling with push.
3. What happens when the flag service is down, also for a process that is just starting?
4. How do you make sure that a percentage rollout is sticky and fair?
5. How do you stop thousands of clients from calling the service at the same moment?
6. What if one flag in the snapshot is malformed, or uses an operator that an old SDK does not know?
7. How do you support SDKs in several languages?
8. How do you record who saw which value without slowing the lookup?
9. How do you handle secrets and private targeting data in the snapshot?
10. How do you test a service that uses the SDK, and how do you remove old flags?

## Assumptions

1. **Method names and schema:** The source gives none, so I use the ones above.
2. **Refresh method:** The client supports both. Polling is the base, and push makes changes arrive sooner.
3. **No data:** The caller's default is returned. The default lives at the call site, because only the caller knows which value is safe there.
4. **Percentages:** `rollout_bps` is an integer from 0 to 10000. The value 0 admits nobody, and 10000 admits everybody.
5. **Missing unit id:** A `None`, empty or non-string id cannot enter a partial rollout, or a split that divides units between values. A full rollout still admits it, and so does a split that gives one value the whole weight.
6. **Missing attribute:** A condition on a missing attribute is false, also for `not_in`. An attribute that is not a bool, a finite number or a string counts as missing.
7. **The name `unit_id` in a condition:** It means the id argument, even if the attributes hold the same name.
8. **Equality:** `1` equals `1.0`, but `True` does not equal `1`, and `"1"` does not equal `1`.
9. **Threshold tie:** `gte` includes the operand and `lt` excludes it. A value that is not a number makes both false.
10. **Value types:** All values of one flag share one type family: bool, number or string. If the caller's default has another type, the caller gets the default with `TYPE_MISMATCH`. A default of `None` accepts any type.
11. **Bad data:** A snapshot with any malformed flag or unknown field is refused as a whole, and the old data stays. `put_flag` and a bad `bootstrap` raise `ValueError`.
12. **Versions:** A lower version is ignored. An equal version changes nothing, but it confirms that the data is current.
13. **Poll timing:** The first poll is due at once. A poll at the exact due time runs. The constructor raises `ValueError` when `refresh_seconds` is not positive or is larger than `max_backoff_seconds`. After $n$ failures in a row the wait is `refresh_seconds` times $2^{n-1}$, up to `max_backoff_seconds`.
14. **Age:** The age counts from the start of the fetch that confirmed the data. `bootstrap` data has no age.
15. **Overlapping refreshes:** Only one fetch runs at a time. A second caller gets `False` at once.
16. **Hook errors:** An exception from `on_evaluation` or from a subscriber is swallowed.
17. **Fetch timeout:** The `fetch` function must set its own network timeout.
