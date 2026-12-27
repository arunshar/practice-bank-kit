# n009: Four-level in-memory database with TTL and time travel

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE, MLE, Infra Eng | **Level:** not stated | **Round:** online assessment on CodeSignal, 90 minutes, four levels | **Reported:** Jul 2026 (last asked 18 Jul 2026) | **Mentions:** 6 | **Difficulty:** medium

**Source:** a reported Anthropic interview (Jul 2026). A full page with the command rules, three examples and preparation notes was available. It shows no follow-up questions.

## Problem

You build a small database in memory. It holds records, and a string key names each record. A record maps field names to values, and both are strings.

Your program receives a list of commands. Each command is a list of strings that starts with the operation name, and the next string is always the timestamp `ts` in milliseconds. You return one result string for each command, in the same order.

The assessment has four levels. A level opens only after the level before it passes, and your code carries over from level to level.

**Level 1:** Single fields.
- `SET ts key field value` stores the value. It creates the record when needed and replaces an old value. It returns `""`.
- `GET ts key field` returns the value, or `""` when the record or the field does not exist.
- `DELETE ts key field` removes the field. It returns `"true"` when it removed something and `"false"` otherwise.
- `COMPARE_AND_SET ts key field expected newValue` stores `newValue` only when the current value equals `expected`. It returns `"true"` when it stored the value and `"false"` otherwise.
- `COMPARE_AND_DELETE ts key field expected` removes the field only when the current value equals `expected`. It returns `"true"` or `"false"` in the same way.

The two compare commands appear only in older versions of the assessment.

**Level 2:** Scans.
- `SCAN ts key` returns the whole record as text such as `f1(v1), f2(v2)`. The fields are in lexicographic order of their names. A missing or empty record gives `""`.
- `SCAN_BY_PREFIX ts key prefix` does the same for the fields whose name starts with `prefix`.

**Level 3:** Lifetimes.
- `SET_WITH_TTL ts key field value ttl` stores a value that exists from `ts` up to, but not at, `ts + ttl`. It returns `""`. Some versions call it `SET_AT_WITH_TTL`.
- A later write to the field replaces the old lifetime.
- Every command from levels 1 and 2 now treats an expired field as if it did not exist.

**Level 4, backup version:** The database can return to an earlier state.
- `BACKUP ts` saves a full copy of the database. The remaining lifetimes in the copy stand still.
- `RESTORE ts at_ts` loads the most recent backup that was made at or before `at_ts`. The loaded fields continue with the lifetime that they had left, counted from `ts`.

A second version of level 4 exists. It is under Variants, and one assessment never contains both. Practice both.

In code, write `run_commands(commands, rotation="backup", alive_at_expiry=False)`. It uses `Database` for levels 1 to 3 and `BackupDatabase` for level 4. The methods of these classes return Python values, which the variant on return types describes. The two optional arguments also belong to the variants.

## Examples

Examples 1 to 3 come from the source. Examples 4 to 6 are ours, and they follow the Assumptions section.

**Example 1:** Level 1 with the compare commands (source).

| Command | Result |
|---|---|
| `["SET", "0", "A", "B", "4"]` | `""` |
| `["SET", "1", "A", "C", "6"]` | `""` |
| `["COMPARE_AND_SET", "2", "A", "B", "4", "9"]` | `"true"` |
| `["COMPARE_AND_SET", "3", "A", "C", "4", "9"]` | `"false"` |
| `["COMPARE_AND_DELETE", "4", "A", "C", "6"]` | `"true"` |
| `["GET", "5", "A", "C"]` | `""` |
| `["GET", "6", "A", "B"]` | `"9"` |

**Example 2:** Level 2 (source).

| Command | Result |
|---|---|
| `["SET", "1", "A", "BC", "1"]` | `""` |
| `["SET", "2", "A", "BD", "2"]` | `""` |
| `["SET", "3", "A", "C", "3"]` | `""` |
| `["SCAN_BY_PREFIX", "4", "A", "B"]` | `"BC(1), BD(2)"` |
| `["SCAN", "5", "A"]` | `"BC(1), BD(2), C(3)"` |
| `["SCAN_BY_PREFIX", "6", "B", "B"]` | `""` |

**Example 3:** Level 3 (source). The second write moves the end of `BC` from 10 to 15.

| Command | Result |
|---|---|
| `["SET_WITH_TTL", "1", "A", "BC", "1", "9"]` | `""` |
| `["SET_WITH_TTL", "5", "A", "BC", "2", "10"]` | `""` |
| `["SET", "6", "A", "BD", "3"]` | `""` |
| `["SCAN_BY_PREFIX", "14", "A", "B"]` | `"BC(2), BD(3)"` |
| `["SCAN_BY_PREFIX", "15", "A", "B"]` | `"BD(3)"` |

**Example 4:** Level 4, backup version (ours).

| Command | Result | Reason |
|---|---|---|
| `["SET_WITH_TTL", "1", "car", "code", "x1", "10"]` | `""` | It would end at 11. |
| `["SET", "2", "car", "color", "red"]` | `""` | |
| `["BACKUP", "4"]` | `""` | `code` has 7 milliseconds left. |
| `["SET", "5", "car", "color", "blue"]` | `""` | |
| `["SET", "6", "bus", "color", "green"]` | `""` | |
| `["RESTORE", "100", "50"]` | `"true"` | The backup from 4 is the latest one at or before 50. |
| `["SCAN", "101", "car"]` | `"code(x1), color(red)"` | |
| `["GET", "102", "bus", "color"]` | `""` | `bus` is not in the backup. |
| `["GET", "106", "car", "code"]` | `"x1"` | |
| `["GET", "107", "car", "code"]` | `""` | The 7 milliseconds ran from 100. |
| `["RESTORE", "108", "3"]` | `"false"` | No backup is that old. |
| `["GET", "109", "car", "color"]` | `"red"` | The failed restore changed nothing. |

**Example 5:** Level 4, look-back version (ours). The writes are `SET 5 car color red`, `SET_WITH_TTL 10 car color blue 5` and `SET 20 car color green`. Look-back commands then run at times 21 to 28.

| `at_ts` in `GET_WHEN` | Result | Reason |
|---|---|---|
| 4 | `""` | Nothing was written yet. |
| 5 and 9 | `"red"` | A write counts at its own time. |
| 10 and 14 | `"blue"` | |
| 15 | `""` | `blue` has expired, and `red` does not come back. |
| 20 | `"green"` | |
| 0 | `"green"` | Zero asks for the current value. |

After `DELETE 30 car color`, an `at_ts` of 29 still gives `"green"`. An `at_ts` of 30 gives `""`, and so does 0.

**Example 6:** The other expiry rule (ours). After `SET_WITH_TTL 1 A B v 4`, a `GET` at 4 gives `"v"` and a `GET` at 6 gives `""`. A `GET` at 5 gives `""` under the normal rule and `"v"` with `alive_at_expiry=True`.

## Constraints

- Timestamps are unique, and each one is larger than the one before it.
- `at_ts` is never later than `ts` in a look-back command.
- The source states no limits on the number of commands, records, fields or backups.
- The limit is 90 minutes for all four levels.
- Some recent versions say that the visible tests are all the tests.

## Variants

**Look-back (coded as `LookBackDatabase` and `rotation="look_back"`):** This version of level 4 replaces `BACKUP` and `RESTORE` with one command. `GET_WHEN ts key field at_ts` returns the value that the field had at time `at_ts`. An `at_ts` of 0 means the same as a plain `GET` at `ts`.

**Other expiry rule (coded as `alive_at_expiry=True`):** Some versions still show a field at exactly `ts + ttl`. Read the visible sample tests to learn which rule applies.

**Other return types (coded as the methods of the classes):** Some versions return tuples where this one returns text, and some return `None` for a missing value. Our methods return `None`, `True` or `False`, and scans return a list of `(field, value)` tuples. The method names are `set`, `get`, `delete`, `compare_and_set`, `compare_and_delete`, `scan`, `scan_by_prefix`, `set_with_ttl`, `backup`, `restore` and `get_when`. The arguments keep the order of the commands, and numbers are integers.

**Other command names (coded in `run_commands`):** The list of names in the source also has `GET_AT`, `DELETE_AT` and `SCAN_AT`. It does not describe them.

**No compare commands:** Newer versions leave out `COMPARE_AND_SET` and `COMPARE_AND_DELETE`. Skip them when you practice such a version.

## Follow-ups

The source shows no follow-ups, so all of these are ours.
1. You finish level 3 and do not know which level 4 will open. How do you prepare for both?
2. What changes if one database needs both `RESTORE` and `GET_WHEN`?
3. Backups are frequent and the database is large. How would you make them cheaper?
4. Expired values that nobody reads stay in memory. How would you remove them?
5. One record has a million fields and is scanned by prefix very often. What would you change?
6. How would you make the database safe for many threads?
7. How would you spend the 90 minutes?

## Assumptions

1. **Expiry endpoint:** A field written at `ts` is visible while the time is below `ts + ttl`, and it is gone at exactly `ts + ttl`. The source says this and Example 3 shows it. The other rule is a variant.
2. **Compare and lifetimes:** A successful `COMPARE_AND_SET` counts as a plain `SET`, so the new value never expires. A failed one changes nothing, so the old lifetime continues. The source does not say this.
3. **Missing and empty:** A missing or expired field equals nothing, so a compare with an `expected` of `""` fails on it. The empty string is a normal stored value. `GET` returns `""` in both cases, but the `get` method returns `None` only for a missing field.
4. **Return of `BACKUP`:** The source does not state it. We return `""`, like the other commands that only store something.
5. **Return of `RESTORE`:** The source does not state it. We return `"true"` when a backup was loaded. We return `"false"` and keep the contents when no backup is old enough.
6. **Scope of `RESTORE`:** It replaces everything, so a record that was created after the backup disappears. All backups stay usable afterward, and the same one can be loaded again. The source limits `at_ts` only for `GET_WHEN`, so a `RESTORE` with an `at_ts` after `ts` loads the latest backup.
7. **Expired fields and backups:** A backup leaves out a field that has already expired.
8. **Look-back and overwrites:** When the latest change at or before `at_ts` has expired or is a deletion, the result is empty. An older value never comes back.
9. **Look-back to time zero:** An `at_ts` of 0 always means the current value, even if a write happened at time 0. That old value cannot be read with `GET_WHEN` after it is overwritten.
10. **Extra names:** `GET_AT`, `DELETE_AT` and `SCAN_AT` behave exactly like `GET`, `DELETE` and `SCAN`, with the same arguments.
11. **Order and prefix:** Names compare as plain Python strings, so `"B"` comes before `"a"` and `"a10"` comes before `"a2"`. The order uses the field name alone. A prefix is literal text, and the empty prefix matches every name.
12. **Special characters:** Scan output does not escape commas or parentheses inside names and values.
13. **Empty names:** The empty string is allowed as a key or a field.
14. **Clock:** A timestamp that is equal to or below the last one raises `ValueError`. The first timestamp may be 0. Every accepted command moves the clock, and that includes reads and a failed `RESTORE`.
15. **Bad input:** An unknown command or rotation, a wrong number of arguments and a non-string argument raise `ValueError`. So does a level 4 command from the other version. A number in a command must use only the ASCII digits 0 to 9. A `ttl` must be at least 1. The `at_ts` of `GET_WHEN` must not be later than `ts`.
16. **Rejected calls:** A method call that raises `ValueError` changes nothing and does not move the clock. `run_commands` stops at the first bad command and returns no list.
