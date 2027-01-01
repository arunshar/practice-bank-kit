# w069: Turn raw CSV text into a form that other teams can use

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE, and one related report is for a machine learning role | **Level:** not stated | **Round:** phone screen, 45 minutes (one related report describes an onsite) | **Reported:** Dec 2025, Mar 2026 and Apr 2026 (last asked 22 Apr 2026) | **Mentions:** 3 (frequency label: low) | **Difficulty:** medium

**Source:** a reported Waymo interview (Apr 2026). The source gives the open prompt, one input string, the follow-up on damaged rows and notes on what is graded. The function names, the rules and the other examples are mine.

## Problem

You receive one string that holds CSV data. The first line has the column names, and each other line is a row. Turn it into a form that other engineering teams can use.

The interviewer does not say what those teams need, even when you ask. You are expected to propose an output, name its advantages and disadvantages, and watch how the interviewer reacts. The source says that the questions you ask and your comparison of the options decide almost the whole result.

- **Part 1, clean data:** At first you may assume that every row is correct. Propose at least two output shapes and write them.
- **Part 2, damaged rows:** The header is always correct, but a row can have too few fields, too many fields or a value of the wrong type. Your code must work for any CSV, so you may not hard-code the types of this one.

To make the task testable, this drill fixes three functions:

- `parse_rows(text)` returns one dict per row, from column name to text.
- `parse_columns(text)` returns one dict, from column name to the list of its values.
- `parse_checked(text, schema=None, quoted=False)` returns one `CheckedRow` for every data row, and it drops none. The argument `schema` maps column names to `"int"`, `"float"`, `"bool"`, `"date"` or `"str"`. Variant 3 explains `quoted`.

```python
class RowError(NamedTuple):
    kind: str              # "missing_field", "extra_field" or "wrong_type"
    column: str | None     # None when the number of fields is wrong
    detail: str            # a sentence for people

class CheckedRow(NamedTuple):
    line_number: int       # 1 is the first line of the text
    is_valid: bool
    errors: tuple[RowError, ...]
    values: dict[str, object]
    raw: tuple[str, ...]   # the fields as they stood in the text
```

## Examples

**Example 1 (the input is from the source, the outputs are mine):** The text is `"col1,col2,col3,col4\nvalue1,value2,value3,value4\n"`.

- `parse_rows` returns `[{"col1": "value1", "col2": "value2", "col3": "value3", "col4": "value4"}]`.
- `parse_columns` returns `{"col1": ["value1"], "col2": ["value2"], "col3": ["value3"], "col4": ["value4"]}`.

**Example 2 (mine):** The schema is `{"trip_id": "int", "miles": "float", "night": "bool"}`.

```text
trip_id,city,miles,night
1,Phoenix,3.5,true
2,Tempe,7
3,Mesa,4.1,false,x
four,Mesa,2.0,true
5,,2.5,maybe
```

| line | valid | errors (kind, column) | values |
|---|---|---|---|
| 2 | yes | none | `{"trip_id": 1, "city": "Phoenix", "miles": 3.5, "night": True}` |
| 3 | no | `missing_field`, `None` | `{}` |
| 4 | no | `extra_field`, `None` | `{}` |
| 5 | no | `wrong_type`, `trip_id` | `{"trip_id": None, "city": "Mesa", "miles": 2.0, "night": True}` |
| 6 | no | `missing_field`, `city` and `wrong_type`, `night` | `{"trip_id": 5, "city": None, "miles": 2.5, "night": None}` |

Without a schema, line 5 is valid, because every column is then text.

## Constraints

The source states no limits. I chose these.

- The text has up to $10^6$ characters.
- The header has at least one column.

## Variants

The source asks whether the data comes as a stream or as one batch, and it lists quoting as something to name and postpone. The functions are mine.

1. **Stream:** The lines arrive one by one, and the input may never end. Write `iter_checked(lines, schema=None)`, which yields each `CheckedRow` as soon as its line has arrived.
2. **No schema is given:** Write `infer_schema(text, min_share=0.9)`, which proposes a type for each column from the data. Some fields can be wrong, so a type is accepted when at least `min_share` of the non-empty fields fit it.
3. **Quoted fields:** A field in double quotes may hold commas, line ends and `""`, which means one quote. Write `read_quoted_records(text)`, which returns all records as lists of fields. `parse_checked(..., quoted=True)` uses the same rules.

## Follow-ups

The source mentions the topics of the first four. The others are likely ones that I chose.

1. Who uses the result, and how does the answer change your output?
2. Do you return damaged rows or drop them?
3. Why not simply return a DataFrame?
4. Which CSV features do you leave out, and how do you say so?
5. How can you know that a type is wrong when nobody gives you a schema?
6. The file has 50 GB. What changes?
7. A new column appears in next week's file. What should happen?
8. How would other teams learn that the quality of the data got worse?

## Assumptions

- **Lines:** A line ends with `\n` or `\r\n`. Empty lines are skipped, but they still count for the line numbers. In a file with one column, an empty line is therefore skipped and is not a missing value.
- **Header:** The source says that the header is correct. The code still raises `ValueError` when there is no header, when a name is empty or only spaces, or when a name repeats, because a dict would lose a column.
- **Clean functions:** `parse_rows` and `parse_columns` keep every value as text. They raise `ValueError` for a row with the wrong number of fields.
- **Wrong number of fields:** It is not possible to know which field is missing or extra. The row gets one error without a column, `values` is empty, and `raw` holds the fields.
- **Empty field:** In `parse_checked`, an empty field is a missing value in every column, and its value is `None`.
- **Spaces:** Spaces are part of a field, so `" 5"` is not an `int`.
- **Types:** An `int` has an optional sign and the digits 0 to 9. A `float` is a finite decimal number, with or without an exponent. A `bool` is `true` or `false` in any case. A `date` has the form `2026-02-28` and must exist. An `int` with more digits than Python converts by default, which is 4300, counts as a wrong type.
- **Schema:** Columns without an entry are `str`. An unknown column or an unknown type raises `ValueError`.
- **Inference:** The best type is the one that fits the most fields. When `int` and `float` fit equally often, the answer is `int`. A field with extra zeros in front, such as `00123`, does not count as a number. A column without values is `str`. `min_share` must be above 0 and at most 1, or the call raises `ValueError`.
- **Broken quotes:** In variant 3, a quote that never closes and text after a closing quote raise `ValueError`. A quote inside a field that does not start with one is an ordinary character.
- **Not handled:** A byte order mark at the start, other separators and other encodings are not handled.
