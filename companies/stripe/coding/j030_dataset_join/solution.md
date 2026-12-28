# j030: Dataset join over CSV-style rows, solution

**Notation:** $L$ and $R$ are the total sizes of the two tables in characters, and each string counts one more for its end. $l$ and $r$ are their row counts. $O$ is the size of the output, counted the same way.

**Clarifying questions:**

- Is the first string of each table a header, and is `key` a column name or a column position?
- Which columns appear in the output, and does the key column appear once or twice?
- What fills the right columns when there is no match: an empty field, `NULL`, or something else?
- Can a key repeat on the right, on the left, or on both sides?
- In which order must the output rows appear?
- Do two empty keys match each other?
- Can a field hold a comma inside quotes? Should spaces around fields be trimmed?
- Does `skipUnmatched` drop only left rows, and what is its default?

In an assessment there is nobody to ask, so read the sample tests for these answers before writing code.

**Brute force:** For every left row, scan every right row and compare the keys. This is correct, and it takes $O(l \cdot r)$ key comparisons plus the time to write the output. With $10^5$ rows on each side, that is $10^{10}$ comparisons, which is too slow.

**Optimal approach:** The key insight is that the scan over the right table always asks the same question: which right rows have this key? One pass over the right table can answer it for every key in advance.

1. Split both headers and find the position of the key column in each.
2. Read the right table once and build a dictionary from key value to the list of its rows, in input order. Leave out rows with an empty key.
3. Write the output header, which is the left names and then the right names without the key.
4. Walk through the left rows in order and look up each key. Write one combined row for each right row in the list.
5. When the list is empty, write the left row with empty fields, or write nothing when `skip_unmatched` is true.

The dictionary holds a list for each key from the start, so Part 3 needs no rewrite. A dictionary that holds a single row silently keeps only the last match. Part 4 is one condition on the no-match branch.

`inner_join` and `left_join` call the same private function and also check that right keys are unique. This keeps one copy of the join logic for all four parts.

**Why it is optimal:** Take the rules in the Assumptions, where every row must have the right number of fields. Changing one character of any row into a comma can turn a valid input into an invalid one, so a correct function must read all of both tables in the worst case. It must also write the whole output. So any solution needs $\Omega(L + R + O)$ time, and the approach reaches this bound in expected time.

**Complexity:** The time is $O(L + R + O)$ expected, because dictionary operations take expected constant time after a key is hashed. The extra space is $O(R)$ for the right table and $O(O)$ for the returned list, plus space linear in the longest left row while that row is being processed. The output can hold up to $l \cdot r$ rows when all rows share one key, and no algorithm can avoid writing them.

**Variants:**

- **General join (`join_tables`):**
  - A key with several columns becomes a tuple. Do not glue the parts into one string, because `("ab", "c")` and `("a", "bc")` would then look equal.
  - The right and full joins need one flag per right row that records whether it matched. After the left pass, the rows with a false flag are written in right order. Their key values go into the left key columns.
  - Quoted mode reads each row with `csv.reader(..., strict=True)`. The output must be quoted again, or a field such as `Acme, Inc.` becomes two fields.
- **Large sorted inputs (`join_sorted_streams`):** This is a merge join.
  - Hold one right group in memory, which is all right rows with the current key. For each left row, move the right side forward past the smaller keys and collect the group that equals the left key.
  - Several left rows with the same key reuse the held group. A version that moves both sides forward after one match gets many-to-many keys wrong.
  - The time is $O(L + R + O)$. The memory is linear in the two headers, the longest left row, the longest right row and the largest right group.

**Follow-ups:**

1. **Neither table fits in memory:** Hash the key of each row and write the rows into $P$ partition files per side, with the same hash function on both sides. Equal keys land in the same partition, so each pair of partitions can be joined alone in memory. This is a partitioned hash join. The other choice is to sort both files on disk and run the merge join, which is better when the output must be sorted by key anyway. Partitioning loses the left order, so store the left row number and sort at the end if the order matters.
2. **Small left table and huge right table:** Build the dictionary on the left table and stream the right table past it. Only right rows whose key is in the dictionary need to be kept. For an inner join with no fixed order, each pair can be written at once. To keep the left order, collect the matches per left key and write them at the end.
3. **One very common key:** If a key has $a$ left rows and $b$ right rows, the output has $a \cdot b$ rows for that key. First count the keys on both sides and add up the products. This gives the exact number of matching pairs before any row is written, so the caller can stop early. In a distributed job, that key also overloads one worker. A common fix is to spread its left rows over several workers and copy its right rows to each of them.
4. **The same join in SQL:** Parts 1 and 4 (with the flag on) are `INNER JOIN`. Parts 2 and 3 are `LEFT JOIN`. SQL adds no order by itself, so keep a row number in each table and write `ORDER BY l.n, r.n`. In SQL, `NULL = NULL` is not true, so null keys never match. In PostgreSQL an empty string is an ordinary value and two empty strings do match, so load the key as `NULLIF(k, '')` to get the rule used here. The tests run this query in SQLite, which treats empty strings the same way.
5. **Left join with a filter on the right:** Filter the right rows before the join, which in SQL means putting `r.country = 'US'` in the `ON` clause. In the `WHERE` clause, the test runs after the join. The filled rows have a null country, so the test removes them and the left join behaves like an inner join.
6. **Hidden expected output:** Print the input, the header and the first rows for the failing test. Then check the likely causes in order: the column order, the filler, the key column appearing twice, spaces around fields, and the row order. Compare against a tiny case that you worked out by hand. Change one thing at a time.

**Pitfalls:**

- A dictionary from key to a single row loses all matches except one. Part 3 exists to expose this.
- The key may sit at a different position in each table, so find both positions from the headers.
- The number of filler fields is the number of right columns minus the key columns. A right table that has only the key column needs no filler at all.
- `line.split(",")` keeps trailing empty fields in Python. Java's `split(",")` drops them, so Java code needs `split(",", -1)`.
- A test such as `if not right_fields` confuses a matched row that is empty with a missing match. Test the list of matches instead.
- An empty key must be kept out of the dictionary, or two unrelated rows with missing keys get joined.
- Building the right dictionary and then looping over the right rows changes the output order. Loop over the left rows.
- The sorted version needs both inputs sorted by the same rule. Text order puts `m10` before `m9`, and a database collation can differ from Python's code point order.
- `csv.reader` rejects a field longer than its limit, which is 131072 characters by default. `csv.field_size_limit` raises it.

**How to say it in the interview:**

1. "This is a SQL join on text rows. I will first confirm the header, the output columns, the filler and the row order."
2. "The direct way compares every pair of rows. I would rather read the right table once and store its rows by key."
3. "I will store a list of rows for each key now, because one-to-many is a natural next step."
4. "Then I go through the left rows in order, look up the key, and write one row for each match."
5. "A left row with no match goes through one branch. That branch writes empty fields, or nothing when the skip flag is on."
6. "The time is linear in the input plus the output. I will test a repeated key, a missing key, an empty key and a header-only table."

**About the source:** The source gave a one-line summary and no examples, so there is no source example to check. All examples in question.md are mine, and the tests cover each one.
