# h019: Account merge and duplicate user records

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding and tech screen, 45 minutes | **Reported:** Apr 2026 (last asked 28 Apr 2026), also Mar 2026 | **Mentions:** 2 | **Difficulty:** medium | **Frequency:** low

**Source:** a reported Airbnb interview (Apr 2026). The task, the ownership rule, the output, Example 1 and the first two variants come from the source. The source gives no function names, so the signatures are ours. Every other item is labeled as ours.

## Problem

You receive a list of user records in the order in which they arrived. Each record is a dictionary from attribute name to string, such as `{"name": ..., "email": ..., "phone": ...}`, and more attributes may appear.

Read the records from first to last. When a record registers, it becomes the owner of every value that it holds, attribute by attribute. A later record is a duplicate when it holds a value that another record already owns under the same attribute. One shared value is enough.

A duplicate is not a registration, so it does not come to own any value.

Write `find_duplicates(records, identifiers=None)`. It returns the indices of the duplicate records, smallest first. `identifiers` names the attributes that count. `None` means that every attribute of a record counts, which is how the source states the rule.

## Examples

**Example 1 (from the source):**

| Index | name | email | phone |
|---|---|---|---|
| 0 | john | john@e.com | 800 800 8800 |
| 1 | amy | amy@e.com | 800 800 8800 |
| 2 | johnny | john@e.com | 800 800 8888 |

The answer is `[1, 2]`. Record 1 uses the phone of record 0, and record 2 uses the email of record 0. The answer is the same with `identifiers=("email", "phone")`.

**Example 2 (ours):** a duplicate owns nothing.

| Index | name | email | phone |
|---|---|---|---|
| 0 | Ana | a@x.com | 100 |
| 1 | Ben | b@x.com | 200 |
| 2 | Ana Lee | a@x.com | 300 |
| 3 | Cy | c@x.com | 300 |
| 4 | Ben | d@x.com | 400 |

With `identifiers=("email", "phone")` the answer is `[2]`. Record 3 shares a phone only with record 2, and record 2 is a duplicate. With `identifiers=None` the answer is `[2, 4]`, because the name Ben then counts as well.

**Example 3 (ours):** more attributes.

| Index | name | region | ssn |
|---|---|---|---|
| 0 | Ana | MN | 1 |
| 1 | Ben | MN | 2 |
| 2 | Ana | WI | 1 |

With `identifiers=None` the answer is `[1, 2]`, because records 0 and 1 share a region. With `identifiers=("email", "phone", "ssn")` the answer is `[2]`.

**Example 4 (ours):** missing values. The records `{"email": "a@x.com", "phone": None}` and `{"email": "b@x.com"}` give `[]`, because missing values never match.

## Constraints

The source states no limits. We plan for these:
- There can be up to about $10^5$ records with a handful of attributes each.
- A chain of linked records can be as long as the whole input.
- The input records must not be changed.

## Variants

The source reports the first two. The others are this bank's own practice. Every function takes the same `identifiers` argument with the same meaning.

1. **More attributes (reported):** New attributes arrive, such as a region or an SSN. The same code must work for any set of attributes that a schema lists, with no attribute name written into it. Example 3 shows the effect of the list.
2. **Merge linked records (reported):** `group_records` puts two records in one group when a chain of shared values links them. In this variant every record counts, including duplicates. Groups are ordered by their smallest index, and indices rise inside a group. Example 1 gives `[[0, 1, 2]]`. Example 2 with email and phone gives `[[0, 2, 3], [1], [4]]`.
3. **Who owns the value (ours):** `find_owners` returns one entry per record. The entry is `None` for a registered record. For a duplicate it is the smallest index among the registered records that own one of its values. Example 2 with email and phone gives `[None, None, 0, None, None]`.
4. **Duplicates also count (ours):** `label_records` returns `"new"` or `"duplicate"` for each record. Here a record is a duplicate when it shares a value with any earlier record, even with a duplicate. `first_collisions` returns the smallest such index, or `None`. Example 2 with email and phone gives new, new, duplicate, duplicate, new, and None, None, 0, 2, None.
5. **Labels after the whole list is known (ours):** `label_records_final` marks only the earliest record of each group as `"new"`. Take the (email, phone) records (a, 100), (b, 200), (a, 200). The base answer is `[2]`, and the final labels are new, duplicate, duplicate, because record 2 shows that records 0 and 1 are linked.
6. **Merge the accounts (ours):** `merge_records` returns one profile per group. A profile maps each attribute to its distinct values, in record order.
7. **Records arrive one at a time (ours):** `UserDirectory` has `register(record)`, which returns the label of variant 4 at once, and `group_of(index)`, which returns the smallest index in the current group of that record.
8. **Messy input (ours, from two points that the source says to clarify):** `normalize_value(attribute, value)` puts an email or a phone into one standard form before the comparison.

## Follow-ups

The source reports variants 1 and 2 as its follow-ups, and it asks for the time and space cost in terms of the record count and the attribute count. These further questions are ours.

1. Two members of a family share a phone. How do you avoid merging them?
2. Two servers register the same email at the same moment. How do you keep only one registration?
3. The input has billions of records and does not fit on one machine. What changes?
4. A user changes a phone number or deletes an account. Can you undo a merge?
5. Home phone and work phone are separate attributes, but the same number in either one should collide. What changes?

## Assumptions

The source names three points to clarify: a missing attribute, the letter case of emails, and spaces in phones. Items 4, 5 and 9 settle them here. One version of the question says that the data is uniform and that nothing is missing.

1. **Only registered records own values:** The source registers the values of a record only when the record is not a duplicate. Variant 4 covers the other reading.
2. **Answers are final when given:** In the base problem, a later record never changes an earlier answer. Variant 5 covers the other rule.
3. **Same attribute only:** An email never collides with a phone, even when the two strings are equal.
4. **Missing values:** An absent key, `None` and the empty string all mean missing. A string of spaces is a value until `normalize_value` cleans it. Missing values never collide.
5. **Exact comparison:** Strings are compared character by character, including case and spaces. Only `normalize_value` cleans them.
6. **Nothing usable:** A record with no value that counts is never a duplicate, and it forms its own group.
7. **Bad input:** A value that is not a string or `None` raises `ValueError` when its attribute counts. An attribute name that counts and is not a non-empty string also raises `ValueError`. `merge_records` applies both checks to every attribute. An identifier list that is empty, has repeats, has an entry that is not a non-empty string, or is one bare string raises `ValueError`.
8. **Empty input:** An empty list of records gives an empty list.
9. **Standard forms:** An email is trimmed and lowercased. A phone keeps only the digits 0 to 9, after spaces, `+`, `-`, `.` and parentheses are dropped. Any other character in a phone raises `ValueError`. Other attributes are only trimmed. No country code is guessed. A value that is not a string raises `ValueError`.
10. **Merged profiles:** An attribute with no value in the whole group is left out. Attributes appear in the order in which their first value is met.
11. **Directory rules:** Records get indices 0, 1, 2 and so on. A rejected record uses no index and changes nothing. `group_of` raises `ValueError` for an index that is negative, unknown or not an integer.
