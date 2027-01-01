# w069: Solution

**Clarifying questions:**

- Who uses the result: a person in a notebook, a service that reads one record at a time, or a program that loads settings?
- Is the set of columns fixed, and does a schema exist?
- Does the data come as one batch or as a stream, and how large is it?
- Should damaged rows be returned with a mark, collected elsewhere or dropped?
- Can fields contain commas, quotes or line ends?
- Is an empty field allowed?

The interviewer may answer none of these. Then make a proposal aloud, such as "I assume that several teams read this, so I return one record per row with its errors." A reaction to a proposal is an answer too. The source warns that silence in the first ten minutes is the most common way to fail this round.

**Output shapes to compare:**

| Shape | Good for | Weak for |
|---|---|---|
| Dict of columns | Statistics on one column, and a direct step to a table library | Reading or removing one row touches every column |
| List of dicts | Streams and services, because each row stands alone and can carry a mark | It repeats the column names for each row and uses more memory |
| DataFrame | Analysts in a notebook | Every user of the result then depends on that library |
| Row plus verdict | Damaged data, because each team can filter on one flag | Users have to know the record type |

I would start with the list of dicts, because part 2 adds to it without a change for existing users. I would offer the dict of columns as a second function.

**Brute force:** For each column, go through the whole text again, split every line and collect one field. With $C$ columns and $T$ characters, this takes $O(CT)$ time. Another simple plan lets every team check the raw text itself. Then every team writes the same checks, and the results differ.

**Optimal approach:** Split the work into three steps that do not know each other.

1. *Read records:* A generator turns lines into pairs of a line number and a list of fields.
2. *Check and convert:* A second generator compares the number of fields with the header. If it fits, it converts each field with the function for the type of its column. Every problem becomes a `RowError`, and the loop goes on with the next field.
3. *Shape:* A last step builds the list or the dict of columns.

The key decision is that a damaged row is data and not an exception. One bad row must not stop the other rows, and no row may disappear without a trace. So each row carries `is_valid`, its errors, the values that could be converted and the original fields.

When the number of fields is wrong, the code assigns no field to a column. In the row `2,Tempe,7`, the value `7` may be the miles or the flag. A guess would put wrong values into a column that looks healthy.

**Why it is optimal:** The output holds the text of all fields, so any method that builds it must read all $T$ characters. Each step reads each character a constant number of times.

**Complexity:** Let $T$ be the number of characters in the text and $C$ the number of columns.

| Function | Time | Extra space |
|---|---|---|
| `parse_rows`, `parse_columns`, `read_quoted_records` | $O(T)$ expected | $O(T)$ |
| `parse_checked` | $O(T)$ expected, plus the conversion of long numbers | $O(T)$ |
| `iter_checked` | the same in total | one row, plus the header and the schema |
| `infer_schema` | $O(T)$ for the four types, plus the conversion of long numbers | $O(T)$ for the split lines |

A row with the right number of fields has at least $C - 1$ commas, so the work per column is covered by $T$. A row with the wrong number gets a single error, so a file with many columns and short rows does not produce a huge report. Python converts an integer of $k$ digits in more than linear time, but it accepts at most 4300 digits by default.

**Variants:**

1. **Stream:** The check is already a generator, so `iter_checked` only connects it to an iterable of lines. A file object fits directly. A bad header raises its error when the first row is requested, because a generator does nothing before that.
2. **No schema is given:** For each column, count how many non-empty fields fit each type. Take the type with the highest count, and accept it when its share is large enough. Every `int` also fits `float`, so a column with 99 whole numbers and one `2.5` becomes `float`. Numbers with extra zeros in front stay text, because `00123` is probably an id.
3. **Quoted fields:** The line is no longer the unit, because a quoted field can hold a line end. The reader walks through the text and handles one field at a time. Inside quotes it jumps to the next quote. Two quotes in a row mean one quote character, and a single quote ends the field. Only the first step changes, and the checks stay the same. In real code I would use Python's `csv` module, and the tests compare with it.

**Follow-ups:**

1. *Users of the result.* A notebook user wants typed columns. A streaming service wants one record at a time, and it must be able to go on after a bad one. A settings loader wants the opposite: it should stop at the first error. The same checked rows serve all three, and only the last step differs.
2. *Return or drop.* I return all rows with a flag, and the common filter is one line:

   ```python
   good = [row.values for row in parse_checked(text, schema) if row.is_valid]
   ```

   Dropping inside the parser hides a loss of data. A team that cannot use bad rows can send them to a separate place, and the `raw` fields allow a later repair.
3. *DataFrame.* It is the most comfortable form for analysts. It also forces the library and its version on every service that reads the result. The dict of columns leaves the choice open, because `pandas.DataFrame(parse_columns(text))` is one more line on the side of the user. I did not run this line here.
4. *Features left out.* I name them aloud and write them in the docstring: quoted commas, line ends inside fields, other separators, encodings and Unicode normalization. The source advises against building them unless the interviewer asks. A quoted comma in the plain reader gives an `extra_field` error in most cases, so the gap becomes visible and is not silent. It stays hidden only when the row also lacks a field.
5. *Wrong type without a schema.* Nobody can know for certain. I infer a type from the majority, show it to the owner of the data and store it. After that it is a schema, and later files are checked against it. If each file gets its own guess, a column can change its type from one week to the next.
6. *50 GB.* I use `iter_checked` and write results in batches, so memory holds one batch. For several machines I cut the file at line ends. With quoted fields that is not safe, because a line end may stand inside quotes, so I ask for files that are already split. Line numbers then need the offset of each part.
7. *New column.* Names make this harmless for readers that look up columns by name. I report the change, and I let the schema decide whether unknown columns are allowed. A removed or renamed column must fail early, because rows would otherwise look valid and miss data.
8. *Quality over time.* I publish counts per file: rows, valid rows and errors by kind and column. An alert on the share of valid rows finds a broken export on the same day.

**Preparation notes from the source:**

- Write the three versions in advance: the dict of columns, the list of dicts, and the rows with a verdict. Practice changing from one to another in less than five minutes.
- Keep a short list of the questions about users, columns, damaged rows and streaming.
- Practice naming the trade-offs aloud while you type.

**Pitfalls:**

- `dict(zip(columns, fields))` cuts a long row and shortens a short one without any sign. Compare the lengths first.
- `int(text)` accepts `1_000`, spaces and digits of other scripts. `float(text)` accepts `nan` and `inf`. Check the form before you convert.
- Stopping at the first error of a row hides the others, and the owner of the file has to repair it several times.
- `text.split("\n")` gives an empty last piece when the text ends with a line end. Without a check it becomes a damaged row.
- A repeated column name silently overwrites a value in a dict.
- Hard-coded types for the example miss the point of part 2. The source asks for a generic solution.
- A parser with every CSV feature can use up the time that the discussion needs.

**How to say it in the interview:**

1. "Before I write code, I want to know who reads the result. If you leave it open, I assume several teams with different needs."
2. "I see three shapes: a dict of columns, a list of records and a DataFrame. Columns are good for statistics, and records are good for streams and for marking bad rows."
3. "I start with records for clean data. I note that quotes and line ends inside fields are not handled yet."
4. "For damaged rows I keep every row and add a flag and a list of errors. Each team can filter, and nothing gets lost."
5. "If the number of fields is wrong, I do not guess the column, because a guess would put wrong values into good columns."
6. "For types I take a schema. If there is none, I infer one from the majority and ask the owner to confirm it."
