# h026: Parcel attribute store with conditional update, listing and TTL

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Difficulty:** medium. **Roles:** SWE. **Level:** not stated. **Round:** online assessment, 90 minutes, four levels, any language. **Reported month:** Oct 2026. **Mentions:** 1.

**Source:** a reported Airbnb interview (Oct 2026). The page describes the rules of levels 1 to 3 in short points. It gives no examples, no size limits and no return values for the writing methods. Nobody has reported level 4.

## Problem

Build an in-memory store for parcels. A parcel has a `parcel_id`, and it holds any number of named attributes. Each attribute has one value. Every method receives a `timestamp` as its first argument. The task has four levels, and the next level opens when the current one is done.

**Level 1, single attributes:**
- `set(timestamp, parcel_id, attr, value)` creates the attribute, or replaces the value that it has.
- `get(timestamp, parcel_id, attr)` returns the current value.
- `update_if_match(timestamp, parcel_id, attr, expected, new_value)` writes `new_value` only if the current value is exactly equal to `expected`.

**Level 2, listings:**
- `list_attr_by_parcel_id(timestamp, parcel_id)` returns the attributes of one parcel. Each one is a string of the form `attrName(value)`, and the order is lexicographic by attribute name.
- `list_attr_by_parcel_id_with_attr_prefix(timestamp, parcel_id, prefix)` returns the same kind of list, but only for attribute names that start with `prefix`.

**Level 3, time to live (TTL):**
- `set` and `update_if_match` take one more argument, `ttl`. An attribute with a positive `ttl` expires that long after the write. A `ttl` of `0` means that the attribute never expires.
- `get` and both listings leave out expired attributes.
- An update cannot change an attribute that has expired. An update of a live attribute may pass `ttl` `0`, and the attribute then becomes permanent.

**Level 4:** The content is unknown. Two practice forms are under Variants, and both are ours.

The source uses the names `updateIfMatch`, `ListAttrByParcelId` and `ListAttrByParcelIdWithAttrPrefix`. In code, write levels 1 and 2 as `ParcelStore`, and write level 3 as `TtlParcelStore`.

## Examples

The source gives no examples. All six examples below are ours, and they follow the choices in the Assumptions section.

**Example 1:** Level 1, on a new `ParcelStore`.

| Call | Result | Reason |
|---|---|---|
| `set(1, "p1", "status", "packed")` | `None` | |
| `get(2, "p1", "status")` | `"packed"` | |
| `set(3, "p1", "status", "shipped")` | `None` | The old value is replaced. |
| `update_if_match(4, "p1", "status", "packed", "lost")` | `False` | The current value is `"shipped"`. |
| `get(5, "p1", "status")` | `"shipped"` | |
| `update_if_match(6, "p1", "status", "shipped", "delivered")` | `True` | |
| `get(7, "p1", "status")` | `"delivered"` | |
| `get(8, "p1", "weight")` | `None` | The attribute does not exist. |
| `update_if_match(9, "p2", "status", "a", "b")` | `False` | The parcel does not exist. |
| `get(10, "p2", "status")` | `None` | The failed update created nothing. |

**Example 2:** Level 2. Parcel `p1` holds `weight = 5kg`, `status = packed` and `state = MN`, written in that order.

| Call | Result |
|---|---|
| `list_attr_by_parcel_id(4, "p1")` | `["state(MN)", "status(packed)", "weight(5kg)"]` |
| `list_attr_by_parcel_id_with_attr_prefix(5, "p1", "sta")` | `["state(MN)", "status(packed)"]` |
| `list_attr_by_parcel_id_with_attr_prefix(6, "p1", "status")` | `["status(packed)"]` |
| `list_attr_by_parcel_id_with_attr_prefix(7, "p1", "z")` | `[]` |
| `list_attr_by_parcel_id(8, "p9")` | `[]` |

**Example 3:** Level 3, on a new `TtlParcelStore`. The last argument of `set` and `update_if_match` is the `ttl`.

| Call | Result | Reason |
|---|---|---|
| `set(10, "p1", "code", "A7", 5)` | `None` | It expires at 15. |
| `set(10, "p1", "city", "Reno", 0)` | `None` | It never expires. |
| `get(14, "p1", "code")` | `"A7"` | |
| `list_attr_by_parcel_id(14, "p1")` | `["city(Reno)", "code(A7)"]` | |
| `get(15, "p1", "code")` | `None` | It has expired. |
| `list_attr_by_parcel_id(15, "p1")` | `["city(Reno)"]` | |
| `list_attr_by_parcel_id_with_attr_prefix(15, "p1", "co")` | `[]` | |
| `update_if_match(16, "p1", "code", "A7", "B8", 0)` | `False` | An expired attribute cannot be updated. |
| `get(16, "p1", "code")` | `None` | |

**Example 4:** Updates that change the lifetime, on a new `TtlParcelStore`.

| Call | Result | Reason |
|---|---|---|
| `set(20, "p2", "code", "A7", 5)` | `None` | It would expire at 25. |
| `update_if_match(24, "p2", "code", "A7", "B8", 0)` | `True` | It is now permanent. |
| `get(25, "p2", "code")` | `"B8"` | |
| `update_if_match(1000, "p2", "code", "B8", "C9", 3)` | `True` | It now expires at 1003. |
| `get(1002, "p2", "code")` | `"C9"` | |
| `get(1003, "p2", "code")` | `None` | |
| `set(1004, "p2", "code", "D1", 0)` | `None` | A plain `set` may create the attribute again. |
| `get(1004, "p2", "code")` | `"D1"` | |

**Example 5:** The first practice form of level 4. The calls are `set(5, "p1", "city", "Reno", 0)`, `update_if_match(10, "p1", "city", "Reno", "Elko", 5)` and `set(20, "p1", "city", "Boise", 0)`.

| `at` in `get_at(21, "p1", "city", at)` | Result | Reason |
|---|---|---|
| 4 | `None` | Nothing was written yet. |
| 5 and 9 | `"Reno"` | |
| 10 and 14 | `"Elko"` | |
| 15 and 19 | `None` | `"Elko"` expired, and `"Reno"` does not come back. |
| 20 and 21 | `"Boise"` | |

**Example 6:** The second practice form of level 4, on a new store.

| Call | Result | Reason |
|---|---|---|
| `set(1, "p1", "code", "A7", 10)` | `None` | It would expire at 11. |
| `backup(4)` | `1` | One parcel is saved, and `code` has 7 units left. |
| `set(5, "p1", "code", "B8", 0)` | `None` | |
| `restore(100, 50)` | `True` | The latest backup at or before 50 is the one from 4. |
| `get(106, "p1", "code")` | `"A7"` | |
| `get(107, "p1", "code")` | `None` | The 7 units ran from 100. |
| `restore(108, 3)` | `False` | No backup is that old. |

## Constraints

- The source states no limits on the number of calls, parcels or attributes.
- The time limit is 90 minutes for all four levels, and the language is free.
- Credit is given for each passing test, and speed is not scored. One reported result was 410 of 600 points, with 25 of 35 tests passing on level 3.
- In this bank, a timestamp and a `ttl` are integers of at least 0. On level 3, timestamps never decrease from one call to the next. These limits are ours.

## Variants

The source shows no variants. Both forms below are our own practice for the unknown level 4. They follow level 4 tasks that were reported for similar storage assessments.

**Read in the past (coded as `HistoryParcelStore`):** Keep every level 3 method, and add `get_at(timestamp, parcel_id, attr, at)`. It returns the value that the attribute had at the earlier time `at`.

**Backup and restore (coded as `SnapshotParcelStore`):** Keep every level 3 method, and add two more. `backup(timestamp)` saves the visible contents and returns the number of parcels saved. `restore(timestamp, timestamp_to_restore)` replaces the contents with the latest backup made at or before `timestamp_to_restore`. A restored attribute keeps the lifetime that it had left at the time of the backup.

## Follow-ups

In the source, the later levels act as the follow-ups. The questions below are ours.
1. The `timestamp` argument does nothing on levels 1 and 2. Should you store old versions there to be ready for later levels?
2. Attributes that expire and are never read again stay in memory. How would you remove them?
3. One parcel has a million attributes, and it is listed by prefix very often. What would you change?
4. Many clients call the store at the same time. How do you keep `update_if_match` correct?
5. A client reads `A`, and another client changes the value to `B` and then back to `A`. The first client's `update_if_match` succeeds. When is this a problem, and how would you fix it?
6. What changes if calls can arrive with timestamps out of order?
7. You have 90 minutes, and a full test run takes about a minute. How do you plan the work?

## Assumptions

1. **Expiry endpoint:** An attribute written at `t` with a positive `ttl` is visible from `t` up to, but not at, `t + ttl`. The source leaves this open.
2. **Return values:** `set` returns `None`. `update_if_match` returns `True` when it wrote and `False` otherwise. The source does not state either one.
3. **Missing results:** `get` returns `None` for an unknown parcel, an unknown attribute or an expired attribute. The empty string is a normal value. A listing with no matches is `[]`.
4. **Failed update:** It never creates an attribute, and it changes neither the value nor the lifetime.
5. **Exact match:** Values are strings, and they are equal only when every character is equal. So `"5"` does not match `"5.0"`, and `"a"` does not match `"A"`.
6. **Same value:** An update whose `new_value` equals `expected` still counts as a write. It returns `True` and sets the new lifetime.
7. **Lifetime of a write:** Each successful write replaces the lifetime, which counts from that write. Reads do not extend it.
8. **Left-out `ttl`:** The `ttl` argument defaults to `0`, so a write without it makes the attribute permanent. The source does not say whether the argument is optional.
9. **Order:** Names compare as plain Python strings, so `"B"` comes before `"a"`, and `"a10"` comes before `"a2"`. The order uses the name alone and not the finished `attrName(value)` text.
10. **Prefix:** It is literal text. The empty prefix matches every name, and a name matches itself.
11. **Timestamps on levels 1 and 2:** They are checked to be integers of at least 0. They have no other effect, so they may even go down.
12. **Timestamps on level 3 and later:** A timestamp below the latest accepted one raises `ValueError`. Equal timestamps are fine, and the calls take effect in call order.
13. **Bad arguments:** An empty or non-string parcel id or attribute name raises `ValueError`. So do a non-string value, `expected` or prefix, a negative or non-integer number, and a boolean used as a number. Such a call changes nothing, and it does not move the clock.
14. **`get_at`:** The value of `at` must not be later than `timestamp`. When the latest write at or before `at` has expired by `at`, the answer is `None`, and older values do not come back.
15. **Backups:** A restore does not delete any backup. When two backups have the same time, the later call wins. A `timestamp_to_restore` later than `timestamp` raises `ValueError`. A `restore` that returns `False` keeps the contents.
