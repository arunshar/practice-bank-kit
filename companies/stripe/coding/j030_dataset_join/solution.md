# j030: Dataset join over CSV-style rows, solution

**Notation:** $L$ and $R$ are the total sizes of the customer file and the processor file in characters, and each string counts one more for its end. $l$ and $r$ are their row counts. $O$ is the size of the output, counted the same way.

**Clarifying questions:** In an assessment there is nobody to ask, so find these answers in the statement before you write code.

- Does the join column appear once or twice in the output? It appears twice, because both headers are copied whole.
- Is the join column at the same position in both files? It may not be.
- What fills the processor columns when there is no match? An empty string fills each one.
- In which order must the rows appear? Customer order comes first, and processor order breaks the tie.
- Can a key repeat on the customer side? It can, and each row gets all matches.
- Do two empty keys match each other? They do here. SQL null values would not.
- Can a field hold a comma inside quotes? The statement says only that columns are separated by commas.

**Brute force:** For every customer row, scan every processor row and compare the keys. This is correct, and it takes $O(l \cdot r)$ key comparisons plus the time to write the output. With $10^5$ rows on each side, that is $10^{10}$ comparisons, which is too slow.

**Optimal approach:** The scan over the processor file always asks the same question: which rows have this key? One pass over that file can answer it for every key in advance.

1. Split both headers and find the position of the join column in each one.
2. Read the processor file once and build a dictionary from key value to the list of its rows. Appending keeps the file order, so no sort is needed later.
3. Write the output header, which is the two headers side by side.
4. Walk through the customer rows in order and look up each key. Write one combined row for each processor row in the list.
5. When the list is empty, write the customer row and one empty field for every processor column. Write nothing when `skip_unmatched` is true.

The dictionary holds a list for each key from the start, so Part 3 needs no rewrite. Part 2 is the branch for an empty list, and Part 4 is one condition on that branch. One function therefore passes the tests of all four parts.

**Why it is optimal:** Take the rules in the Assumptions, where every row must have the right number of fields. Changing one character of any row into a comma can turn a valid input into an invalid one, so a correct function must read all of both files in the worst case. It must also write the whole output. So any solution needs $\Omega(L + R + O)$ time, and the approach reaches this bound in expected time.

**Complexity:** The time is $O(L + R + O)$ expected, because dictionary operations take expected constant time after a key is hashed. The extra space is $O(R)$ for the processor rows and $O(O)$ for the returned list, plus space linear in the longest customer row while that row is being processed. The output can hold up to $l \cdot r$ rows when all rows share one key, and no algorithm can avoid writing them.

**Variants:**

- **General join (`join_tables`):**
  - A key with several columns becomes a tuple. Do not glue the parts into one string, because `("ab", "c")` and `("a", "bc")` would then look equal.
  - A key with an empty part stays out of the dictionary, so it never matches.
  - The right and full joins need one flag per right row that records whether it matched. After the left pass, the rows with a false flag are written in right order. Their key values go into the left key columns.
  - Quoted mode reads each row with `csv.reader(..., strict=True)`. The output must be quoted again, or a field such as `Acme, Inc.` becomes two fields.
  - The time is linear in both tables plus the output, in expectation.
- **Large sorted inputs (`join_sorted_streams`):** This is a merge join.
  - Hold one processor group in memory, which is all rows with the current key. For each customer row, move the processor side forward past the smaller keys and collect the group that equals the customer key.
  - Several customer rows with the same key reuse the held group. A version that moves both sides forward after one match gets repeated keys wrong.
  - The time is $O(L + R + O)$. The memory is linear in the two headers, the longest row of each file and the largest processor group.

**Follow-ups:**

1. **Neither file fits in memory:** Hash the key of each row and write the rows into $P$ partition files per side, with the same hash function on both sides. Equal keys land in the same partition, so each pair of partitions can be joined alone in memory. This is a partitioned hash join. The other choice is to sort both files on disk and run the merge join. Both methods lose the customer order, so I store the row numbers and sort the output at the end.
2. **Small customer file and huge processor file:** Build the dictionary on the customer file and stream the processor file past it. Only processor rows whose key is in the dictionary need to be kept. To keep the customer order, collect the matches per key and write them at the end.
3. **One very common key:** If a key has $a$ customer rows and $b$ processor rows, the output has $a \cdot b$ rows for that key. First count the keys on both sides and add up the products. This gives the exact number of matching pairs before any row is written, so the caller can stop early. In a distributed job, that key also overloads one worker. A common fix is to spread its customer rows over several workers and copy its processor rows to each of them.
4. **The same join in SQL:** Part 1, and Part 4 with the flag on, are `INNER JOIN`. Parts 2 and 3 are `LEFT JOIN`. SQL adds no order by itself, so keep a row number in each table and write `ORDER BY c.n, p.n`. In SQL, `NULL = NULL` is not true, so null keys never match. An empty string is an ordinary value in PostgreSQL and SQLite, and two empty strings match, which is the rule here. Load the key as `NULLIF(k, '')` if empty keys must not match. The tests run the query in SQLite.
5. **Left join with a filter on the processor side:** Filter the processor rows before the join, which in SQL means putting `p.status = 'SETTLED'` in the `ON` clause. In the `WHERE` clause, the test runs after the join. The filled rows have a null status, so the test removes them and the left join behaves like an inner join.
6. **Hidden expected output:** The number of the failing test tells you the part. Print the input, the header and the first rows for that test. Then check the likely causes in order: the join column missing on the processor side, the number of empty fields, the position of the join column, and the row order. Compare against a tiny case that you worked out by hand. Change one thing at a time.

**Pitfalls:**

- Do not remove the second copy of the join column. A SQL `USING` clause would, and the tests here expect both copies.
- The number of empty fields is the full number of processor columns, with the join column included.
- A dictionary from key to a single row loses all matches except one. Part 3 exists to expose this.
- The join column may sit at a different position in each file, so find both positions from the headers.
- Building the dictionary and then looping over the processor rows changes the output order. Loop over the customer rows.
- Do not write `if row_key:` before the lookup. An empty key is valid and can match.
- A test such as `if not processor_fields` confuses a matched row that is empty with a missing match. Test the list of matches instead.
- `line.split(",")` keeps trailing empty fields in Python. Java's `split(",")` drops them, so Java code needs `split(",", -1)`.
- The sorted version needs both inputs sorted by the same rule. Text order puts `m10` before `m9`, and a database collation can differ from Python's code point order.

**How to say it in the interview:**

1. "This is a SQL join on text rows. I will first write down the column order and the row order, because the tests check both."
2. "The direct way compares every pair of rows. I would rather read the processor file once and store its rows by key."
3. "I will store a list of rows for each key now, because one-to-many comes in Part 3."
4. "Then I go through the customer rows in order, look up the key, and write one row for each match."
5. "A customer row with no match goes through one branch. That branch writes empty fields, or nothing when the skip flag is on."
6. "The time is linear in the input plus the output. I will test a repeated key, a missing key, an empty key, different column positions and a header-only file."
