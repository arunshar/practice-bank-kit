# j030: Dataset join over CSV-style rows (joinDataSet)

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level untagged | round online assessment, 60 minutes | reported April 2026 | mentions 2 | difficulty medium

**Source:** a reported Stripe interview (Apr 2026). The source labels the frequency as low. The signature, the four parts, the order rules and Examples 2 and 3 come from it. Assumptions marks the rules that are mine.

**Round context:** The statement is long. Look for the order of the columns and the order of the rows first, because candidates overlook them and the tests check both. One candidate finished all four parts in 60 minutes. Another one did not reach the end of Part 4.

## Problem

You receive two files, and each file is a list of strings. The first string is the header, and every later string is one data row. Columns are separated by commas. Write one function that joins the two files on a column that both of them have.

```python
def join_data_set(field_name, customer_file, processor_file, skip_unmatched): ...
```

The Java form is `joinDataSet(fieldName, customerFile, processorFile, skipUnmatched)`. The function returns a list of strings, with the header first.

**Columns of the output:** All customer columns come first, and all processor columns follow. Both headers are copied as they are. The join column therefore appears twice, once from each side. Every output row has as many columns as the two headers together.

**Order of the output:** Rows follow the order of the customer file. When one customer row has several matches, those follow the order of the processor file.

The join column is present in both headers, but it may stand at a different position in each one.

The work arrives in four parts, and the test cases follow the parts.

| Part | Test cases | Rule |
|---|---|---|
| 1, inner join | 0 to 3 | Output one combined row for each key that appears in both files. The input promises exactly one processor match for every customer row. |
| 2, left join | 4 to 7 | A customer row may have no match. Output it with an empty string in every processor column. |
| 3, one-to-many | 8 to 11 | A customer row may have several matches. Output one combined row for each of them. |
| 4, skip unmatched | 12 to 15 | When `skip_unmatched` is true, leave out the customer rows that have no match. Nothing else changes. |

## Examples

**Example 1, Part 1 (mine):** the join column is `payment_id`.

```text
customer file            processor file             output
payment_id,amount        processor_ref,payment_id   payment_id,amount,processor_ref,payment_id
p_1,100                  r_2,p_2                    p_1,100,r_1,p_1
p_2,50                   r_1,p_1                    p_2,50,r_2,p_2
```

**Example 2, Part 2 (from the source):**

```python
join_data_set(
    "payment_id",
    ["payment_id,customer_name,amount", "p_001,Alice,100", "p_999,Orphan,50"],
    ["processor_ref,payment_id,status", "r_a1,p_001,SETTLED"],
    False,
) == [
    "payment_id,customer_name,amount,processor_ref,payment_id,status",
    "p_001,Alice,100,r_a1,p_001,SETTLED",
    "p_999,Orphan,50,,,",
]
```

The last row ends with three commas, because the processor file has three columns.

**Example 3, Part 3 (the order comes from the source, and the headers are mine):** The customer rows are `p_001` and `p_002`. The processor rows are `r_b1` for `p_002`, `r_a1` for `p_001`, `r_b2` for `p_002` and `r_a2` for `p_001`, in this order. The output lists the matches as `r_a1`, `r_a2`, `r_b1`, `r_b2`.

**Example 4, Part 4 (mine):** Example 2 with `skip_unmatched` set to true returns the header and the `p_001` row.

**Edge cases that the source names:**

- A file may hold nothing but its header. It adds no data rows, and the output still begins with the combined header.
- With an empty processor file and `skip_unmatched` set to true, the output is only the combined header.
- A key may repeat in the customer file. Each of those rows gets its own full set of matches.
- An empty string in the join column matches another empty string, like any other value.

## Constraints

The source states no limits. These are my choices:

- Each file has up to $10^5$ rows, and the output has up to $10^6$ rows.
- Checking every customer row against every processor row is too slow at this size.
- Use only the standard library, and no data frame or join library.

## Variants

The source shows no variants beyond the four parts. I wrote these two:

1. **General join:** Write `join_tables(left, right, left_keys, right_keys=None, how="inner", quoted=False)`. An earlier edition of this entry used its output rules for the base problem, and they differ from the real ones.
   - Only the left key columns appear in the output. The right key columns are left out, so a key appears once.
   - An empty key matches nothing, not even another empty key. With several key columns, one empty part is enough.
   - The key may be several columns, and its columns may have different names in the two tables. When `right_keys` is `None`, the names are the same.
   - `how` is `"inner"`, `"left"`, `"right"` or `"full"`. The right and full joins also keep right rows that have no match. These rows come last, in the order of `right`.
   - With `quoted=True`, a field may be wrapped in double quotes and may then hold commas, as in `m1,"Acme, Inc.",US`.
2. **Large sorted inputs:** Both files are already sorted by the join column and are too large for memory. Write `join_sorted_streams(field_name, customer_file, processor_file, skip_unmatched=False)`, which reads two iterables of strings and yields the output strings one at a time. The result equals that of `join_data_set`.

## Follow-ups

The source shows no follow-ups. These are likely ones that I wrote:

1. Neither file fits in memory, and neither one is sorted. What changes?
2. The customer file is small and the processor file is huge. What changes?
3. One key value holds half of all the rows on both sides. What happens?
4. How would you write each part in SQL, and what does SQL do with empty keys?
5. A caller wants a left join, and only with processor rows where `status` is `SETTLED`. Where does the filter go?
6. A test fails in the assessment, and the tool hides the output that it wanted. How do you find the mistake?

## Assumptions

Each line states a choice that the code and the tests use. The source does not settle these points.

- **Default flag:** `skip_unmatched` is `False` when the caller leaves it out.
- **Missing header or column:** A file with no strings raises `ValueError`. So does a header without the join column, although the source promises that this does not happen.
- **Repeated column name:** When one header holds the join column twice, the first one counts. Other names may repeat freely.
- **Fields:** A row is cut at every comma, and a double quote is an ordinary character. Fields are never trimmed. An empty string is a row with one empty field.
- **Row shape:** A row whose field count differs from its header raises `ValueError`. A line break in a row also raises `ValueError`, except inside a quoted field of variant 1.
- **Key comparison:** Keys are equal only when their text is exactly the same. So `m1`, `M1`, ` m1` and `01` against `1` are all different keys.
- **Unmatched processor rows:** They never appear in Parts 1 to 4.
- **Empty fields:** `skip_unmatched` does not drop a row that matched a processor row with empty fields. The output cannot show whether a field was empty in the file or had no match.
- **Bare string as a file:** This raises `ValueError`, because Python would read it one character at a time.
- **Input safety:** No function changes its input lists.
- **Column names in Variant 1:** An empty or repeated column name in one table raises `ValueError`. A right column that shares its name with any left column, and is not a key, appears as `right_<name>`. When the new name is also taken, the call raises `ValueError`. A right row with no match puts its own key values into the left key columns and leaves the other left columns empty.
- **Key lists in Variant 1:** Both lists must have the same length of at least 1, with no repeated name. A bare string in place of a list raises `ValueError`, and so does an unknown `how`.
- **Quoted mode in Variant 1:** Inside quotes, `""` means one quote character. An unclosed quote, or text after a closing quote, raises `ValueError`. An output field is quoted only when it holds a comma, a double quote or a line break. A field longer than the limit of Python's `csv` module (131072 characters by default) raises `ValueError`.
- **Sorted order in Variant 2:** Keys never decrease under Python string order, which compares code points. So `m10` comes before `m9`. A key that decreases raises `ValueError` when the row is read. Both inputs are read to the end.
