# j021: CSV dataset validation with banned words and stop words

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level untagged | round tech screen and phone screen, 45 minutes | reported Aug 2026 (last asked 13 Aug 2026) | mentions 3 | difficulty easy

**Source:** a reported Stripe interview (Aug 2026). The page gives only a short summary of the three parts. It shows no signatures, no examples and no limits, so those are mine and are marked as mine.

## Problem

You receive a whole dataset as one string of CSV text with many lines. You read it row by row, and the rules arrive in three parts that share the same input. The real prompt is reported to be long and hard to read, and careful reading is a large part of the work.

- **Part 1:** Check every row. A row is invalid when any of its fields is an empty string. Report the invalid rows or leave them out, as the prompt asks.
- **Part 2:** You also receive a list of banned words. Remove or mask each banned word in the text columns that the prompt names.
- **Part 3:** You also receive a set of stop words. Split two named columns into words, and count how many times stop words occur across both columns in total.

The source advises practicing with a CSV reader written by hand and without `pandas`. This drill follows that advice.

Write these names. The source gives no signatures, so they are mine:

```python
class Dataset(NamedTuple):
    columns: list[str]
    rows: list[dict[str, str]]

class InvalidRow(NamedTuple):
    row_number: int                 # 1 is the first row after the header
    empty_columns: tuple[str, ...]  # in header order
    extra_fields: int               # fields beyond the header width

def parse_csv(text): ...            # list of records, each a list of strings
def to_csv(dataset): ...            # CSV text that parse_csv can read back

def validate_rows(text, blank_is_empty=True): ...   # (Dataset of valid rows, list of InvalidRow)
def remove_banned_words(dataset, columns, banned_words, mask=None, case_sensitive=False): ...  # new Dataset
def count_stop_words(dataset, columns, stop_words, case_sensitive=False): ...  # total, an int
```

## Examples

The source shows no examples. All of the examples below are mine.

**Input text:**

```text
id,business,summary,notes
1,Acme Shop,The best scam shop in town,Ships to the US
2,,Handmade soap,Small batch
3,Blue Cafe,"Coffee, tea and the scam-free pastry",Open at noon
4,Corner Books,Used books,"  "
```

**Part 1:** Rows 1 and 3 are valid. The invalid rows are:

| row_number | empty_columns | extra_fields |
|---|---|---|
| 2 | `("business",)` | 0 |
| 4 | `("notes",)` | 0 |

**Part 2:** The banned list is `["scam"]` and the text column is `summary`.

| row | word removed (`mask=None`) | word masked (`mask="*"`) |
|---|---|---|
| 1 | `The best shop in town` | `The best **** shop in town` |
| 3 | `Coffee, tea and the -free pastry` | `Coffee, tea and the ****-free pastry` |

A field that holds `Scammers beware` does not change, because `Scammers` is a different word.

**Part 3:** The stop words are `the`, `to`, `at`, `in` and `and`, and the columns are `summary` and `notes`. Row 1 has 4 matches (`The`, `in`, `to`, `the`) and row 3 has 3 matches (`and`, `the`, `at`). The answer is `7`.

## Constraints

The source states no limits. These are my choices:

- The text has up to $10^6$ characters.
- Each word list has up to $10^4$ words.
- Time should grow with the size of the input and must not grow with the number of rows times the number of listed words.

## Variants

The source hints at the first two choices, because it says "report or drop" and "strip or mask" without picking one. The other variants are mine.

1. **Report or drop:** Return the invalid rows with the reason, or return only the valid rows. `validate_rows` returns both.
2. **Remove or mask:** Delete the banned word, or replace each of its characters with a mask character. The `mask` argument selects the behavior.
3. **Count per word:** Return a count for each stop word that occurs. Write `count_stop_words_by_word(dataset, columns, stop_words, case_sensitive=False)`, which returns a dict.
4. **Input in pieces:** The text arrives in chunks of any size, as from a file or a socket. Write `iter_csv(chunks)`, which yields one record at a time.
5. **All parts together:** Write `process_dataset(text, banned_columns, banned_words, count_columns, stop_words, mask=None, case_sensitive=False)`, which returns a `Report` with `dataset`, `invalid_rows` and `stop_word_total`.

## Follow-ups

The source shows no follow-ups. These are likely ones that I wrote:

1. The file is 50 GB. What changes?
2. A banned entry can be a phrase of several words, such as `wire fraud`. What changes?
3. The banned rule should match inside words too, so `scam` also hits `scammers`. What is the risk?
4. Someone writes `sc4m` or `s c a m` to avoid the filter. What would you do?
5. How should text in other languages be handled?
6. Removing a banned word can leave a field empty. Is the row still valid?
7. How would you test this in the interview?

## Assumptions

The source leaves these points open. Each line states the choice that the code and tests use.

- **Header:** The first record is the header. Text with no record at all raises `ValueError`. An empty or repeated column name also raises `ValueError`.
- **Row numbers:** Row 1 is the first record after the header. Blank lines are skipped and get no number.
- **Quoting:** A field may be wrapped in double quotes. A quoted field may hold commas, line breaks and `""`, which means one quote character. A quote in the middle of an unquoted field is an ordinary character.
- **Broken quoting:** A quoted field that never closes raises `ValueError`. Text after a closing quote also raises `ValueError`.
- **Line ends:** `\n`, `\r\n` and a lone `\r` each end a row. A final line end adds no extra row. A byte order mark at the very start is ignored.
- **Empty field:** A field with only whitespace counts as empty. With `blank_is_empty=False`, only the zero-length string counts. A quoted `""` is empty in both modes. Field text is never trimmed in the output.
- **Wrong field count:** A short row is invalid, and each missing column counts as empty. A long row is invalid, and `extra_fields` holds the surplus.
- **Word:** A word is a longest run of letters, digits and underscores in any script, which matches `\w+`. So `scam-free` is two words, and `don't` is the two words `don` and `t`.
- **Matching:** Only whole words match. Case is ignored by default, through `str.casefold`. `case_sensitive=True` turns this off.
- **Word lists:** Every listed word must be exactly one word by the rule above, or the call raises `ValueError`. Repeated entries have no extra effect. A bare string in place of a list raises `ValueError`.
- **Removing:** When a word is removed from a field, each run of whitespace in that field becomes one space and the ends are trimmed. A field with no banned word stays exactly as it was. Punctuation stays.
- **Masking:** Each character of the word becomes the mask character, so the length is kept. The mask must be one character that is neither whitespace nor part of a word, or the call raises `ValueError`.
- **Columns:** Any number of columns may be named. An unknown or repeated column name raises `ValueError`.
- **Order of the parts:** Part 2 reads only the valid rows from Part 1, and Part 3 reads the result of Part 2. A word on both lists is therefore gone before it can be counted. Validation is not repeated after Part 2.
- **Counting:** Every occurrence counts, so the same word twice in one field adds 2.
- **Input safety:** No function changes the dataset that it receives.
