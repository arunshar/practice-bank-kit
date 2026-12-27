# k012: In-memory database in levels

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** not stated, treated as SWE | **Level:** not stated | **Round:** online assessment on CodeSignal, 90 minutes, four levels | **Reported:** May 2026 | **Mentions:** 1 | **Difficulty:** not stated

**Source:** a reported Coinbase interview (May 2026). Only a title and a few keywords were available. The source guide lists this problem in one row with cloud storage (k004), and that row has 6 mentions with no split. This entry counts 1. The keywords that fit this problem are scan, backup and TTL (time to live). The content of each level, the method names and the examples below follow the well-known standard form of the problem, so they may differ from the real assessment. The answer is reused from the meta bank (m027).

## Problem

You write an in-memory database in four levels. The database holds records. A record has a key, and it holds many fields. Each field has one string value. The assessment is progressive, so your code from one level carries over to the next.

**Level 1:** Basic operations.
- `set(key, field, value)` stores a value and replaces the old one.
- `get(key, field)` returns the value, or `None` when it is missing.
- `delete(key, field)` removes the field. It returns `True` when a field was removed and `False` otherwise.

**Level 2:** Scans.
- `scan(key)` returns all fields of the key with their values, ordered by field name.
- `scan_by_prefix(key, prefix)` does the same for the fields whose name starts with `prefix`.

**Level 3:** Time. Every method from levels 1 and 2 now takes an integer `timestamp` as its first argument.
- `set_with_ttl(timestamp, key, field, value, ttl)` stores a value that lives for `ttl` time units. The time counts from this write, and reads do not extend it.
- After the value expires, `get` treats the field as missing and scans leave it out.

**Level 4:** Backup and restore of the whole database.
- `backup(timestamp)` saves the current contents.
- `restore(timestamp, timestamp_to_restore)` replaces the current contents with a saved backup. A restored value keeps the lifetime that it had left at the time of the backup, and that lifetime starts to run again at the restore.

The source confirms only the word backup for this level. Another common version of level 4 reads one old value. It is under Variants, and you should practice both.

In code, write levels 1 and 2 as `BasicDatabase`, level 3 as `TimedDatabase` and level 4 as `SnapshotDatabase`.

## Examples

The source gives no examples. All five examples below were written for this bank. They follow the choices in the Assumptions section. A value written at time `t` with lifetime `ttl` is visible at `t + ttl - 1` and gone at `t + ttl`.

**Example 1:** Levels 1 and 2, without timestamps.

| Call | Result |
|---|---|
| `set("car", "color", "red")` | `None` |
| `set("car", "code", "x1")` | `None` |
| `set("car", "seats", "4")` | `None` |
| `get("car", "color")` | `"red"` |
| `get("car", "wheels")` | `None` |
| `get("bus", "color")` | `None` |
| `scan("car")` | `[("code", "x1"), ("color", "red"), ("seats", "4")]` |
| `scan_by_prefix("car", "co")` | `[("code", "x1"), ("color", "red")]` |
| `delete("car", "color")` | `True` |
| `delete("car", "color")` | `False` |
| `scan_by_prefix("car", "col")` | `[]` |

**Example 2:** Level 3, on a new database.

| Call | Result | Reason |
|---|---|---|
| `set(1, "car", "color", "red")` | `None` | |
| `set_with_ttl(2, "car", "code", "x1", 5)` | `None` | It is gone at 7. |
| `get(6, "car", "code")` | `"x1"` | |
| `scan(6, "car")` | `[("code", "x1"), ("color", "red")]` | |
| `get(7, "car", "code")` | `None` | It has expired. |
| `scan(7, "car")` | `[("color", "red")]` | |
| `delete(8, "car", "code")` | `False` | An expired field counts as missing. |

**Example 3:** Level 4 with backups, on a new database.

| Call | Result | Reason |
|---|---|---|
| `set_with_ttl(1, "car", "code", "x1", 10)` | `None` | It would be gone at 11. |
| `set(2, "car", "color", "red")` | `None` | |
| `backup(4)` | `1` | One key is saved, and `code` has 7 units left. |
| `set(5, "car", "color", "blue")` | `None` | |
| `set(6, "bus", "color", "green")` | `None` | |
| `restore(100, 50)` | `True` | The latest backup at or before 50 is the one from 4. |
| `scan(100, "car")` | `[("code", "x1"), ("color", "red")]` | |
| `get(100, "bus", "color")` | `None` | `bus` was not in the backup. |
| `get(106, "car", "code")` | `"x1"` | |
| `get(107, "car", "code")` | `None` | The 7 units ran from 100. |
| `restore(108, 3)` | `False` | No backup is that old. |
| `get(108, "car", "color")` | `"red"` | The failed restore changed nothing. |

**Example 4:** The historical-read variant, on a new database. The calls are `set(5, "car", "color", "red")`, `set_with_ttl(10, "car", "color", "blue", 5)`, `set(20, "car", "color", "green")` and `delete(30, "car", "color")`.

| `at` in `get_when("car", "color", at)` | Result | Reason |
|---|---|---|
| 4 | `None` | Nothing was written yet. |
| 5 and 9 | `"red"` | A write counts at its own time. |
| 10 and 14 | `"blue"` | |
| 15 and 19 | `None` | `"blue"` expired, and `"red"` does not come back. |
| 20 and 29 | `"green"` | |
| 30 and 99 | `None` | The field was deleted at 30. |

**Example 5:** The key-prefix variant. The writes are `set(1, "user:2", "name", "bo")`, `set(2, "user:1", "name", "ana")`, `set(3, "user:1", "age", "30")`, `set(4, "item:1", "name", "pen")` and `set_with_ttl(5, "user:3", "name", "cy", 2)`.

| Call | Result |
|---|---|
| `scan_records(6, "user:")` | `[("user:1", [("age", "30"), ("name", "ana")]), ("user:2", [("name", "bo")]), ("user:3", [("name", "cy")])]` |
| `scan_records(7, "user:")` | The same list without `user:3`, which has expired. |
| `scan_records(7, "x")` | `[]` |

## Constraints

- The source states no limits on the number of calls, keys, fields or backups.
- The limit is 90 minutes for all four levels. The source says that a nearly perfect score is expected.
- Timestamps are integers of at least 0, and they never decrease from one call to the next. A `ttl` is an integer of at least 1. These limits were written for this bank.

## Variants

The source describes no variants of this problem. The first two below come from other versions of the standard problem.

**Historical read (coded as `HistoryDatabase`):** This form of level 4 keeps every level 3 method and adds `get_when(key, field, at)`. It returns the value that one field had at the earlier time `at`. It does not roll back the database. It has no `timestamp` argument.

**Scan by key prefix (coded as `scan_records(timestamp, key_prefix)`):** The source keyword is only scan, so a scan could also select whole records by a prefix of the key. The method name and the output format here were written for this bank. The method is part of `TimedDatabase`.

**Related problems in this bank:** Cloud storage (k004) shares the row in the source guide, and it adds users, capacity and compression. One report says that the rollback level of recipe management (k013) is similar to this problem but much simpler.

## Follow-ups

The source reports no follow-ups, so all of these were written for this bank.

1. Level 4 asks for historical reads after you have finished level 3. What would you have to change, and how could you prepare for it?
2. What changes if one database needs both `restore` and `get_when`?
3. Backups are frequent and the database is large. How would you make them cheaper?
4. Expired values that nobody reads stay in memory. How would you remove them?
5. What changes if writes can arrive with timestamps out of order?
6. One key has a million fields and is scanned by prefix very often. What would you change?
7. How would you make the database safe for many threads?
8. How would you spend the 90 minutes?

## Assumptions

1. **Missing results:** The source does not state them. `get` and `get_when` return `None`. The empty string is a normal value, so it is never used for "missing".
2. **Return of `set` and `delete`:** Both `set` methods return `None`. `delete` returns `True` only when a visible field was removed. The source does not state either one.
3. **Scan output:** A scan returns a list of `(field, value)` tuples. The real assessment may ask for text in a fixed format. An unknown key gives an empty list.
4. **Order and prefix:** Names compare as plain Python strings, so `"B"` comes before `"a"` and `"a10"` comes before `"a2"`. A prefix is literal text. The empty prefix matches every name, and a name matches itself as a prefix.
5. **Expiry endpoint:** A value written at `t` is visible from `t` up to, but not at, `t + ttl`. A read at exactly `t + ttl` finds nothing. The source leaves this open.
6. **Overwrites:** Each write replaces both the value and the lifetime. A plain `set` removes an earlier lifetime.
7. **Equal timestamps:** Calls with the same timestamp take effect in call order, so the last one wins. This also holds for `get_when` and for two backups at the same time.
8. **Clock:** A timestamp below the latest one raises `ValueError`. Reads move the clock too, including a `restore` that returns `False`.
9. **Bad arguments:** An empty or non-string key or field raises `ValueError`. So do a non-string value or prefix, a negative or non-integer number, a boolean used as a number and a `ttl` below 1. Such a call changes nothing, and it does not move the clock.
10. **Return of `backup`:** It returns the number of keys that have at least one visible field. The source states no return value. An empty database can be backed up.
11. **Choice of backup:** `restore` uses the latest backup made at or before `timestamp_to_restore`. It returns `True` on success. It returns `False` and keeps the contents when no such backup exists.
12. **Later restore target:** A `timestamp_to_restore` later than `timestamp` raises `ValueError`.
13. **Backups stay:** A restore does not delete any backup, so the same backup can be restored again, and newer backups stay usable.
14. **Range of `at`:** `get_when` accepts any integer of at least 0 and does not move the clock. For an `at` later than the last call, it answers as if no more writes will happen.
15. **No fallback:** When the latest write at or before `at` has expired or is a deletion, `get_when` returns `None`. It never returns an older value.
16. **One form at a time:** `SnapshotDatabase` has no `get_when`, and `HistoryDatabase` has no `restore`, because we assume that one assessment asks for only one of them.
