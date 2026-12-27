# h019: Account merge and duplicate user records

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE | **Level:** untagged | **Round:** 45 minutes, stage not shown | **Reported:** month not shown | **Mentions:** 2 | **Difficulty:** medium (our estimate) | **Frequency:** low

**Source:** a reported Airbnb interview. Only a short summary was available, and its last sentence was cut off. The core task comes from that summary. The signatures, examples, variants and follow-ups are ours.

## Problem

You receive a list of user records in the order in which they arrived. Each record has attributes such as `name`, `email` and `phone`. Some attributes are identifiers, which means that one value should belong to one person. Email and phone are identifiers, and the caller may add others.

Two records collide when they hold the same value for the same identifier. One shared identifier is enough. The earliest record wins, and a later record that collides with it is a duplicate.

Write `label_records(records, identifiers=("email", "phone"))`. It returns one label per record, in input order. The label is `"new"` for a fresh registration and `"duplicate"` for a record that collides with an earlier one.

A record is a dictionary from attribute name to string. A value may be missing.

## Examples

The source shows no examples. All of these are ours.

**Example 1:** a mix of collisions.

| Index | name | email | phone | Label |
|---|---|---|---|---|
| 0 | Ana | a@x.com | 100 | new |
| 1 | Ben | b@x.com | 200 | new |
| 2 | Ana Lee | a@x.com | 300 | duplicate |
| 3 | Cy | c@x.com | 300 | duplicate |
| 4 | Ben | d@x.com | 400 | new |

Record 2 shares an email with record 0. Record 3 shares a phone with record 2, which is itself a duplicate. Record 4 shares only a name with record 1, and a name is not an identifier.

**Example 2:** a late record touches two earlier ones.

| Index | email | phone | Label |
|---|---|---|---|
| 0 | a@x.com | 100 | new |
| 1 | b@x.com | 200 | new |
| 2 | a@x.com | 200 | duplicate |

**Example 3:** missing values. Two records that both lack a phone and have different emails are both `"new"`.

**Example 4:** an extra identifier. With `identifiers=("email", "phone", "passport")`, the records `{"email": "a@x.com", "passport": "P1"}` and `{"email": "b@x.com", "passport": "P1"}` get the labels `"new"` and `"duplicate"`.

## Constraints

The source states no limits. We plan for these:
- There can be up to about $10^5$ records and a handful of identifiers.
- A chain of linked records can be as long as the whole input.
- The input records must not be changed.

## Variants

The title also names account merge, so a second part that merges linked accounts is likely. The exact variants below are ours.

1. **Only registered records count:** `label_records_registered_only` compares each record with earlier records labeled `"new"`, and it ignores the values of duplicates. Example 1 becomes new, new, duplicate, new, new.
2. **Which record did it hit:** `first_collisions` returns, for each record, the index of the earliest earlier record that it collides with directly, or `None`. Example 1 gives None, None, 0, 2, None.
3. **Group the accounts:** `group_records` puts two records in one group when a chain of collisions links them. Groups are ordered by their smallest index, and indices rise inside a group. Example 1 gives [[0, 2, 3], [1], [4]].
4. **Labels after the whole list is known:** `label_records_final` marks only the earliest record of each group as `"new"`. Example 2 becomes new, duplicate, duplicate, because record 2 shows that records 0 and 1 are linked.
5. **Merge the accounts:** `merge_records` returns one profile per group. A profile maps each attribute to its distinct values, in record order.
6. **Records arrive one at a time:** `UserDirectory` has `register(record)`, which returns the label at once, and `group_of(index)`, which returns the smallest index in the current group of that record.
7. **Messy input:** `normalize_value(attribute, value)` puts an email or a phone into one standard form before comparison.

## Follow-ups

These are ours, because the source shows none.

1. Two members of a family share a phone. How do you avoid merging them?
2. Two servers register the same email at the same moment. How do you keep only one `"new"` label?
3. The input has billions of records and does not fit on one machine. What changes?
4. A user changes a phone number or deletes an account. Can you undo a merge?
5. Home phone and work phone are separate attributes, but the same number in either one should collide. What changes?

## Assumptions

1. **Duplicates also count:** A record is compared with every earlier record, including duplicates. The summary defines a collision between any two records, so this is the direct reading. Variant 1 covers the other reading, so ask about it first.
2. **Labels are final when given:** In the base problem, a later record never changes an earlier label. Variant 4 covers the other rule.
3. **Same attribute only:** An email never collides with a phone, even when the two strings are equal.
4. **Name is not an identifier:** An equal name alone is not a collision. The caller can still pass `"name"` as an identifier.
5. **Missing values:** An absent key, `None` and the empty string all mean missing. A string of spaces is a value until `normalize_value` cleans it. Missing values never collide.
6. **Exact comparison:** Strings are compared character by character, including case and spaces. Only `normalize_value` cleans them.
7. **No usable identifier:** A record with no identifier value is `"new"`, and it forms its own group.
8. **Bad input:** A value that is not a string or `None` raises `ValueError` when its attribute is an identifier. `merge_records` applies this check to every attribute. An identifier list that is empty, has repeats, has an entry that is not a non-empty string, or is one bare string also raises `ValueError`.
9. **Empty list:** The result is an empty list.
10. **Merged profiles:** An attribute with no value in the whole group is left out. Attributes appear in the order in which their first value is met.
11. **Directory rules:** Records get indices 0, 1, 2 and so on. A rejected record uses no index and changes nothing. `group_of` raises `ValueError` for an index that is negative, unknown or not an integer.
12. **Standard forms:** An email is trimmed and lowercased. A phone keeps only the digits 0 to 9, after spaces, `+`, `-`, `.` and parentheses are dropped. Any other character in a phone raises `ValueError`. Other attributes are only trimmed. No country code is guessed. A value that is not a string raises `ValueError`.
