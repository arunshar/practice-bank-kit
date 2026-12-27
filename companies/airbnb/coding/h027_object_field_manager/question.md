# h027: In-memory object manager with prefix scan and field expiry

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** online assessment on CodeSignal, 90 minutes | **Reported:** Aug 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Airbnb interview (Aug 2026). Only a summary of the requirements was available. It names the first five methods, but it gives no examples, no return values, no size limits and no names for the last two operations.

## Problem

You write an object manager that keeps all its data in memory. Each object has a unique `object_id` and holds fields. A field has a name and a value, and a name appears at most once inside one object. The work grows in stages, and the tests of earlier stages must keep passing.

Write one class, `ObjectManager`.

**Stage 1:** Basic operations.
- `set_value(object_id, field, value)` stores a value and replaces the old one.
- `get_value(object_id, field)` returns the value, or `None` when it is missing.
- `delete_value(object_id, field)` removes one field.
- `delete_object(object_id)` removes the object with all its fields.

Both delete methods return `True` when they removed something and `False` otherwise.

**Stage 2:** Prefix scan.
- `scan_by_prefix(object_id, prefix)` returns the fields of one object whose names start with `prefix`. The result is a list of `(field, value)` tuples, ordered by field name.

**Stage 3:** Time windows.
- `set_value(object_id, field, value, start_time, duration)` gives the field a time at which it becomes active and a time at which it expires. The field is valid from `start_time` up to, but not at, `start_time + duration`.
- The write without times still works, and such a field is valid at every time.
- `get_value(object_id, field, timestamp)` and `scan_by_prefix(object_id, prefix, timestamp)` return only what is valid at `timestamp`. The source does not list these two timed forms, so they are our addition.

**Stage 4:** Cleanup and listing over all objects. The names are ours.
- `remove_expired(timestamp)` removes every field that has expired at `timestamp`, and returns how many it removed. A field that is not active yet stays.
- `list_valid(timestamp)` returns `(object_id, field, value)` for every field that is valid at `timestamp`, ordered by object and then by field.

## Examples

The source gives no examples. All three examples below are ours, and they follow the choices in the Assumptions section.

**Example 1:** Stages 1 and 2, on a new manager.

| Call | Result |
|---|---|
| `set_value("home1", "city", "Rome")` | `None` |
| `set_value("home1", "cost", "90")` | `None` |
| `set_value("home1", "c", "x")` | `None` |
| `set_value("home2", "city", "Oslo")` | `None` |
| `get_value("home1", "city")` | `"Rome"` |
| `get_value("home1", "beds")` | `None` |
| `get_value("home9", "city")` | `None` |
| `scan_by_prefix("home1", "c")` | `[("c", "x"), ("city", "Rome"), ("cost", "90")]` |
| `scan_by_prefix("home1", "ci")` | `[("city", "Rome")]` |
| `scan_by_prefix("home1", "city2")` | `[]` |
| `delete_value("home1", "city")` | `True` |
| `delete_value("home1", "city")` | `False` |
| `delete_object("home1")` | `True` |
| `delete_object("home1")` | `False` |
| `get_value("home2", "city")` | `"Oslo"` |

**Example 2:** Stage 3, on a new manager. The writes are `set_value("home1", "city", "Rome")`, `set_value("home1", "promo", "10%", 5, 10)`, `set_value("home1", "price", "80", 20, 5)` and `set_value("home2", "badge", "new", 0, 15)`.

| Call | Result | Reason |
|---|---|---|
| `get_value("home1", "promo", 4)` | `None` | It is not active yet. |
| `get_value("home1", "promo", 5)` | `"10%"` | The start time counts. |
| `get_value("home1", "promo", 14)` | `"10%"` | |
| `get_value("home1", "promo", 15)` | `None` | The end time does not count. |
| `get_value("home1", "promo")` | `"10%"` | A read without a time ignores the window. |
| `scan_by_prefix("home1", "p", 14)` | `[("promo", "10%")]` | |
| `scan_by_prefix("home1", "p", 15)` | `[]` | |
| `scan_by_prefix("home1", "p")` | `[("price", "80"), ("promo", "10%")]` | |

**Example 3:** Stage 4, after the four writes of Example 2.

| Call | Result | Reason |
|---|---|---|
| `list_valid(14)` | `[("home1", "city", "Rome"), ("home1", "promo", "10%"), ("home2", "badge", "new")]` | |
| `remove_expired(14)` | `0` | |
| `remove_expired(15)` | `2` | `promo` and `badge` both end at 15. |
| `remove_expired(15)` | `0` | |
| `get_value("home1", "promo")` | `None` | The field is gone from the store. |
| `get_value("home1", "price")` | `"80"` | It starts at 20, so it was kept. |
| `delete_object("home2")` | `False` | It lost its last field. |
| `list_valid(20)` | `[("home1", "city", "Rome"), ("home1", "price", "80")]` | |

## Constraints

- The source gives 90 minutes and says that correct behavior matters more than speed. It states no limits on the number of calls, objects or fields.
- The hidden tests may mix fields with and without expiry times.
- Object ids and field names are non-empty strings, and values are strings. Times are integers of at least 0, and a `duration` is an integer of at least 1. These limits are ours.

## Variants

The source shows no variants. The assessment may use another output format or another rule at the end of a window, so read the supplied tests before you fix either one.

## Follow-ups

Stages 3 and 4 are the follow-ups of the source. The ones below are ours.
1. The tests turn out to treat the end time as still valid. What do you change?
2. Cleanup runs very often, and few fields expire each time. How do you avoid looking at every field?
3. One object has a million fields and is scanned by prefix all the time. What do you change?
4. A new value is scheduled for tomorrow, and today's value must stay readable until then. What do you change?
5. Someone wants to ask what was valid at an old time, even after a cleanup. What do you change?
6. How would you make the manager safe for many threads?

## Assumptions

1. **Missing results:** `get_value` returns `None`. The empty string is a normal value and never means "missing".
2. **Return values:** `set_value` returns `None`, the delete methods return a boolean, and `remove_expired` returns a count. The source states none of these.
3. **Scan output:** Scans return lists of tuples in plain Python string order, so `"B"` comes before `"a"` and `"a10"` comes before `"a2"`. A real test suite may ask for formatted strings.
4. **Prefix:** The prefix is literal text and case matters. The empty prefix matches every field, and a name matches itself. A name shorter than the prefix never matches.
5. **Window ends:** A field is valid when `start_time <= t < start_time + duration`. When one field ends at the moment another one starts, only the second is valid at that moment. The source calls this rule usual, and it advises you to confirm the end against the tests.
6. **Zero length:** A `duration` of 0 or less raises `ValueError`.
7. **Partial windows:** A `start_time` without a `duration` gives a field that never expires. A `duration` without a `start_time` raises `ValueError`.
8. **Reads without a time:** They look at what is stored and ignore the window, so stage 1 keeps its exact behavior.
9. **Overwrites:** A field holds one value with one window. Each write replaces both at once, even when the new window starts later.
10. **Deletes:** They work on stored fields and ignore the window. Deleting an expired field that is still stored returns `True`.
11. **Empty objects:** An object that loses its last field no longer exists, so `delete_object` returns `False` for it. The source leaves this open.
12. **Order of times:** Times may go up and down between calls, because each call is answered on its own. A field that a cleanup removed does not come back for a query at an earlier time.
13. **Bad arguments:** An empty or non-string id or field raises `ValueError`. So do a non-string value or prefix, a negative or non-integer time and a boolean used as a time. Such a call changes nothing.
