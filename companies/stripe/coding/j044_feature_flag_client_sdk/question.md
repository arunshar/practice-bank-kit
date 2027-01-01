# j044: Feature flag SDK

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level untagged | round onsite coding with object design, 45 minutes | reported October 2025 | mentions 1 (a single report) | difficulty medium

**Source:** a reported Stripe interview (Oct 2025). The two forms of `get`, the four design goals and the reported discussion topics come from it. The source gives no data format and no limits, so the snapshot format, the other method names, the examples and the variants are mine.

**Round context:** The round moves fast. The source advises you to present the improved design at once and to skip a naive first version.

## Problem

Internal services need to turn features on and off without new code. They use flags for safe launches, for A/B tests and for quick fixes. Build the SDK that these services import.

**Reported interface:** The SDK has two lookups, and both return a boolean.

```java
boolean get(String featureKey);
boolean get(String featureKey, String jsonContext);
// Example context: {"userId": "abc123", "country": "US", "plan": "enterprise"}
```

The first form checks a feature by name. The second form decides with the details in the context.

**Reported design goals:**

1. **Performance:** Services may call the SDK thousands of times per second. Keep each lookup fast.
2. **Consistency:** Every running copy of the SDK must learn about a changed flag.
3. **Reliability:** The flag service can go down. Decide what the SDK does then.
4. **Targeting rules:** Support rules such as "turn this on for 10% of the users in the US".

**The build in this bank:** The source lists goals and leaves the details to you. This bank turns them into four parts.

A **unit** is the thing that a flag is decided for, such as a user or a merchant. In `get`, its id is the `userId` field of the context.

- **Part 1, lookups:** Write both forms of `get`. Return the declared default of a feature when the flag is unknown or no data has arrived. A feature without a declared default is off. A lookup makes no network call and raises no exception.
- **Part 2, targeting:** A flag has an ordered list of rules. A rule can require conditions on the context, and it can admit only a percentage of units. The same unit gets the same answer on every call, in every process and after every restart. Raising the percentage only adds units. Two flags at the same percentage pick different sets of units.
- **Part 3, updates and outages:** The client gets new data by polling and by push. During an outage it keeps the last good data. Older data must not replace newer data.
- **Part 4, managing flags:** An in-memory store stands in for the flag service. It creates, replaces and deletes flags, and it notifies subscribers.

An earlier edition of this entry chose its own lookups: `is_enabled`, `get_value` and `evaluate`. They take the unit id and the default as arguments, and they also support values that are not booleans. They stay here as the bank's own practice interface. In a 45 minute round, write `get` first.

Write these names:

```python
FULL_ROLLOUT = 10_000

@dataclass(frozen=True)
class Evaluation:
    flag_key: str; value: Any; reason: str
    version: Optional[int] = None; rule_index: Optional[int] = None

class FlagClient:
    def __init__(self, fetch, *, refresh_seconds=30.0, max_backoff_seconds=300.0,
                 bootstrap=None, defaults=None, on_evaluation=None,
                 clock=time.monotonic): ...
    def get(self, feature_key, json_context=None): ...   # the reported interface, True or False
    def is_enabled(self, flag_key, unit_id, attributes=None, default=False): ...
    def get_value(self, flag_key, unit_id, default, attributes=None): ...
    def evaluate(self, flag_key, unit_id, default, attributes=None): ...  # Evaluation
    def view(self): ...              # the same lookups, fixed to the current version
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

`fetch` takes no arguments. It returns a snapshot of all flags or raises. `bootstrap` is a snapshot that is ready at startup. `defaults` maps a feature key to the boolean that `get` returns when there is no usable flag. `clock` returns seconds. `on_evaluation` receives every `Evaluation`.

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

The reason words are `RULE`, `FALLTHROUGH`, `OFF`, `NOT_FOUND`, `NOT_READY`, `TYPE_MISMATCH`, `BAD_CONTEXT` and `ERROR`.

## Examples

The source shows one context string and no results. These examples are mine, and all of them are in the tests.

**Example 1, the reported interface:** The client holds the snapshot above (version 3).

| Call | Result |
|---|---|
| `get("new_checkout")` | `False`, because no condition holds without a context |
| `get("new_checkout", '{"userId": "abc123", "country": "US", "plan": "enterprise"}')` | `True` |
| `get("new_checkout", '{"userId": "abc123", "country": "FR"}')` | `False` |
| `get("new_checkout", '{"userId": "merchant_7", "country": "FR"}')` | `True` |
| `get("missing")` | `False` |

The rule "10% of the users in the US" is one rule with two limits:

```python
{"conditions": [{"attribute": "country", "op": "in", "operand": ["US"]}],
 "rollout_bps": 1000, "value": True}
```

With this rule, a user who is admitted at 10 percent is still admitted at 20 percent.

**Example 2, the bank's interface:** The client holds the same snapshot.

| Call | Result |
|---|---|
| `is_enabled("new_checkout", "merchant_1", {"country": "US"})` | `True` |
| `is_enabled("new_checkout", "merchant_1", {"country": "FR"})` | `False` |
| `is_enabled("new_checkout", "merchant_7", {"country": "FR"})` | `True` |
| `is_enabled("missing", "merchant_1")` | `False` |
| `is_enabled("missing", "merchant_1", default=True)` | `True` |
| `evaluate("new_checkout", "merchant_7", False, {"country": "FR"})` | `Evaluation("new_checkout", True, "RULE", 3, 1)` |

**Example 3:** Version 4 sets `enabled` to `False`. Now `evaluate("new_checkout", "merchant_7", True, {"country": "US"})` gives `Evaluation("new_checkout", False, "OFF", 4, None)`.

**Example 4:** The poll interval is 30 seconds, and flag `a` has `fallthrough` set to `True`.

| Time | Event | Result |
|---|---|---|
| 0 | lookup of `a` before any fetch | the default, reason `NOT_READY` |
| 0 | `poll()` succeeds | `True`, and `a` is on |
| 30 | `poll()` fails with a timeout | `False`, `a` is still on, the age is 30 and there is 1 failure |

## Constraints

The source says only that a service may make thousands of calls per second. I plan for these limits:

- A client holds up to a few thousand flags, and a flag has up to a few dozen rules.
- Many threads read flags while one thread updates them.
- A flag changes rarely compared with how often it is read.
- Use only the Python standard library.

## Variants

The source shows no variants. These two are mine, and the code covers both.

1. **Weighted values:** A rule can hold `"split": [["red", 5000], ["blue", 5000]]` in place of `value`. The weights are non-negative integers that add up to 10000. Each admitted unit gets one value, and it keeps that value. The split stays even when the rollout is small.
2. **One version for a whole request:** `view()` returns lookups that stay on one version, even if new data arrives during the request.

## Follow-ups

**Reported topics for the deep discussion:**

1. **Caching:** Should the SDK keep flag values locally, and how do you clear the ones that are out of date?
2. **Update propagation:** Does the SDK poll for changes, or does the server push them to it?
3. **Percentage rollouts:** How do you decide who is inside, and why does one user get the same answer every time?
4. **Failure modes:** The backend cannot be reached. Which value does a flag get, and does that value count as open or closed?
5. **Storage backend:** Which store holds the flag settings, and how does it cope with heavy read traffic?
6. **Startup:** What does the SDK do before its first flag data is ready, and what if that step fails?
7. **Audit and observability:** How do you record which caller looked up a flag, and at what time?

**Practice follow-ups (mine):**

8. How fast is a lookup, and what would you measure?
9. How do you stop thousands of clients from calling the service at the same moment?
10. What if one flag in the snapshot is malformed, or uses an operator that an old SDK does not know?
11. How do you support SDKs in several languages?
12. How do you handle secrets and private targeting data in the snapshot?
13. How do you test a service that uses the SDK, and how do you remove old flags?

The source also gives practice advice. Give yourself 30 minutes to write `get` with a single targeting rule plus a percentage. Then compare polling with push aloud in about two minutes, and say what each one does while the service is down.

## Assumptions

1. **Method names and schema:** The source gives only `get`. The other names and the snapshot format are mine.
2. **Refresh method:** The client supports both. Polling is the base, and push makes changes arrive sooner.
3. **No data:** `get` has no default argument, so it returns the value from `defaults`, or `False` when the feature is not listed there. The other lookups return the default that the caller passes. A value in `defaults` that is not a bool raises `ValueError` in the constructor.
4. **Percentages:** `rollout_bps` is an integer from 0 to 10000. The value 0 admits nobody, and 10000 admits everybody.
5. **Missing unit id:** A `None`, empty or non-string id cannot enter a partial rollout, or a split that divides units between values. A full rollout still admits it, and so does a split that gives one value the whole weight.
6. **Missing attribute:** A condition on a missing attribute is false, also for `not_in`. An attribute that is not a bool, a finite number or a string counts as missing.
7. **The name `unit_id` in a condition:** It means the id argument, even if the attributes hold the same name.
8. **Equality:** `1` equals `1.0`, but `True` does not equal `1`, and `"1"` does not equal `1`.
9. **Threshold tie:** `gte` includes the operand and `lt` excludes it. A value that is not a number makes both false.
10. **Context of `get`:** `None` means that there is no context. Otherwise the text must be a JSON object. Its `userId` is the unit id, and every field is an attribute for the conditions. For any other text or type, `get` answers as it does without a context. The reason then is `BAD_CONTEXT` in place of `RULE` or `FALLTHROUGH`, so the hook can count such calls. A switched-off flag stays off in this case.
11. **Value types:** All values of one flag share one type family: bool, number or string. If the caller's default has another type, the caller gets the default with `TYPE_MISMATCH`. A default of `None` accepts any type. For a flag that is not boolean, `get` returns its default.
12. **Bad data:** A snapshot with any malformed flag or unknown field is refused as a whole, and the old data stays. `put_flag` and a bad `bootstrap` raise `ValueError`.
13. **Versions:** A lower version is ignored. An equal version changes nothing, but it confirms that the data is current.
14. **Poll timing:** The first poll is due at once. A poll at the exact due time runs. The constructor raises `ValueError` when `refresh_seconds` is not positive or is larger than `max_backoff_seconds`. After $n$ failures in a row the wait is `refresh_seconds` times $2^{n-1}$, up to `max_backoff_seconds`.
15. **Age:** The age counts from the start of the fetch that confirmed the data. `bootstrap` data has no age.
16. **Overlapping refreshes:** Only one fetch runs at a time. A second caller gets `False` at once.
17. **Hook errors:** An exception from `on_evaluation` or from a subscriber is swallowed.
18. **Fetch timeout:** The `fetch` function must set its own network timeout.
