# j030: Dataset join over CSV-style rows (joinDataSet)

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level untagged | round online assessment, 60 minutes | reported month untagged (counted in the Q1 2026 trend report) | mentions 2 | difficulty medium

**Source:** a reported Stripe interview (Q1 2026). Only a short summary was available. It names the four parts, says that the inputs are two lists of CSV-style strings, and says that the join field is configurable. The signatures, the examples, the limits and all detailed rules below are mine.

## Problem

You receive two tables, `left` and `right`. Each table is a list of strings. The first string is the header, and every later string is one row with comma-separated fields. You also receive `key`, the name of a column that both tables have.

Combine the two tables the way a SQL join does. The work arrives in four parts, and each part builds on the one before it.

- **Part 1, inner join:** Each key value appears at most once in `right`. For every left row whose key also appears in `right`, output one combined row. Leave out the other left rows.
- **Part 2, left join:** Keep every left row. When a left row has no match, fill the columns that come from `right` with empty fields.
- **Part 3, one-to-many:** A key value may now appear on several right rows. Output one combined row for each matching pair.
- **Part 4, skip unmatched:** Add a flag. When it is true, leave out the left rows that have no match. When it is false, keep them as in Part 2.

A combined row holds all the left fields, followed by the right fields without the key column. The output is again a list of strings with a header first. Rows follow the order of `left`, and the matches of one left row follow the order of `right`.

Write these names, which are mine:

```python
def inner_join(left, right, key): ...                              # Part 1
def left_join(left, right, key): ...                               # Part 2
def join_data_set(left, right, key, skip_unmatched=False): ...     # Parts 3 and 4
```

## Examples

The source shows no examples. All of the examples below are mine.

**Left table, payments:**

```text
payment_id,merchant_id,amount
p1,m1,500
p2,m2,120
p3,m9,75
p4,m1,60
```

**Right table, merchants:**

```text
merchant_id,name,country
m1,Acme,US
m2,Blue Cafe,CA
m3,Corner Books,US
```

**Part 1:** `inner_join(payments, merchants, "merchant_id")` returns these rows:

```text
payment_id,merchant_id,amount,name,country
p1,m1,500,Acme,US
p2,m2,120,Blue Cafe,CA
p4,m1,60,Acme,US
```

**Part 2:** `left_join(payments, merchants, "merchant_id")` also keeps `p3`:

```text
payment_id,merchant_id,amount,name,country
p1,m1,500,Acme,US
p2,m2,120,Blue Cafe,CA
p3,m9,75,,
p4,m1,60,Acme,US
```

**Right table for Parts 3 and 4, contacts:**

```text
merchant_id,contact
m1,billing
m2,support
m1,legal
```

**Part 3:** `join_data_set(payments, contacts, "merchant_id")` returns these rows:

```text
payment_id,merchant_id,amount,contact
p1,m1,500,billing
p1,m1,500,legal
p2,m2,120,support
p3,m9,75,
p4,m1,60,billing
p4,m1,60,legal
```

**Part 4:** The same call with `skip_unmatched=True` returns the same rows without the `p3` row.

## Constraints

The source states no limits. These are my choices:

- Each table has up to $10^5$ rows, and the output has up to $10^6$ rows.
- Checking every left row against every right row is too slow at this size.
- Use only the standard library.

## Variants

The source shows no variants beyond the four parts. I wrote these two:

1. **General join:** Write `join_tables(left, right, left_keys, right_keys=None, how="inner", quoted=False)`.
   - The key may be several columns, and its columns may have different names in the two tables. When `right_keys` is `None`, the names are the same.
   - `how` is `"inner"`, `"left"`, `"right"` or `"full"`. The right and full joins also keep right rows that have no match. These rows come last, in the order of `right`.
   - With `quoted=True`, a field may be wrapped in double quotes and may then hold commas, as in `m1,"Acme, Inc.",US`.
2. **Large sorted inputs:** Both tables are already sorted by the key and are too large for memory. Write `join_sorted_streams(left, right, key, skip_unmatched=False)`, which reads two iterables of strings and yields the output strings one at a time. The result equals that of `join_data_set`.

## Follow-ups

The source shows no follow-ups. These are likely ones that I wrote:

1. Neither table fits in memory, and neither one is sorted. What changes?
2. The left table is small and the right table is huge. What changes?
3. One key value holds half of all the rows on both sides. What happens?
4. How would you write each part in SQL, and what does SQL do with empty keys?
5. A caller wants a left join, and only with right rows where `country` is `US`. Where does the filter go?
6. A test fails in the assessment, and the tool hides the output that it wanted. How do you find the mistake?

## Assumptions

The source leaves these points open. Each line states the choice that the code and the tests use.

- **Header:** The first string of each table is the header. A table with no strings raises `ValueError`. An empty or repeated column name in one table also raises `ValueError`. A table with only a header is valid and has no rows.
- **Missing key column:** A key name that is absent from either table raises `ValueError`.
- **Fields:** By default a row is cut at every comma, and a double quote is an ordinary character. Fields are never trimmed. An empty string is a row with one empty field.
- **Row shape:** A row whose field count differs from the header raises `ValueError`. A line break in a row also raises `ValueError`, except inside a quoted field.
- **Key comparison:** Keys are equal only when their text is exactly the same. So `m1`, `M1`, ` m1` and `01` against `1` are all different keys.
- **Empty key:** An empty key matches nothing, not even another empty key. Such a left row counts as unmatched. With several key columns, one empty part is enough.
- **Repeated right key:** `inner_join` and `left_join` raise `ValueError` when a non-empty key value appears twice in `right`, because Part 1 promises that this does not happen. `join_data_set` accepts it. A key may repeat in `left` in every part.
- **Filler:** A missing field is the empty string. The output cannot show whether a field was empty in `right` or had no match.
- **Skip flag:** `skip_unmatched` drops left rows with no match. It does not drop a row that matched a right row with empty fields. Unmatched right rows never appear in Parts 1 to 4.
- **Same column name on both sides:** A right column that shares its name with any left column, and is not a key, appears as `right_<name>`. When the new name is also taken, the call raises `ValueError`.
- **Key columns in the output:** Only the left key columns appear, under their left names. A right row with no match puts its own key values there and leaves the other left columns empty.
- **Key lists in Variant 1:** Both lists must have the same length of at least 1, with no repeated name. A bare string in place of a list raises `ValueError`, and so does an unknown `how`.
- **Quoted mode:** Inside quotes, `""` means one quote character. An unclosed quote, or text after a closing quote, raises `ValueError`. An output field is quoted only when it holds a comma, a double quote or a line break. A field longer than the limit of Python's `csv` module (131072 characters by default) raises `ValueError`.
- **Bare string as a table:** This raises `ValueError`, because Python would read it one character at a time.
- **Sorted order in Variant 2:** Keys never decrease under Python string order, which compares code points. So `m10` comes before `m9`. A key that decreases raises `ValueError` when the row is read. Both inputs are read to the end.
- **Input safety:** No function changes its input lists.
