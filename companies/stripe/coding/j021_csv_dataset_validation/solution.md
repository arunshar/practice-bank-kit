# j021: Solution

**Clarifying questions:**

- Does the first line hold column names, and can names repeat?
- Can fields be quoted, and can a quoted field hold a comma or a line break?
- Is a field with only spaces empty?
- Do you want the invalid rows reported, dropped, or both? What happens to a row with the wrong number of fields?
- Are banned words deleted or masked? Must they match whole words, and does case matter?
- What is a word? In particular, how do you treat `don't` and `scam-free`?
- Does Part 3 read the original text or the cleaned text, and does it include invalid rows?
- Does Part 3 return one total or a count for each stop word?

The source leaves most of these open, and it reports that the interviewer explained the requirements when asked. The answers used here are in the Assumptions of `question.md`. If the prompt comes with tests, the tests decide.

**Brute force:** For each row and each text column, loop over the banned list and run one search-and-replace per banned word. Then loop over the stop words and scan both columns once per stop word. With $T$ characters of text, $B$ banned words and $S$ stop words, this takes $O(T(B + S))$ time. A plain `text.replace` is also wrong here, because it cuts `scam` out of `scammers`.

**Optimal approach:** The key insight is to turn the question around. The brute force asks, "where does this banned word occur?" once per listed word. It is cheaper to walk through the text once and ask, "is this word on the list?" A hash set answers that question in expected constant time per word, plus the cost of hashing its characters.

1. **Read the CSV one character at a time:** Four states are enough: at the start of a field, inside a plain field, inside quotes, and just after a closing quote. The last state exists because a quote inside a quoted field can be the end of the field or the first half of `""`, and only the next character decides.
2. **Validate each record against the header:** Pad a short record with empty strings, count the surplus of a long one, and collect the names of the empty columns.
3. **Put comparison in one helper:** `_normalizer` returns either `str.casefold` or the identity. Both word lists and all text go through it, so a change to the case rule touches one line.
4. **Clean the text columns:** Find each word with `\w+` and look it up in the set. The replacement function returns the word itself, nothing, or the mask. Whitespace is tidied only when a word was removed.
5. **Count stop words:** Find the words of both columns with the same pattern, look each one up and add to its counter. The total is the sum of the counters.

Removing a word cannot create a new banned word. A matched word is bounded by non-word characters or by the ends of the field, and at least one separator stays between its neighbors. Two neighbors therefore never join, and one pass is enough. The random test checks this by cleaning twice.

**Why it is optimal:** Take the one-column text made of $n$ copies of `x` with spaces between them, and the stop word `x`. The answer is $n$. If an algorithm skips one of these letters, changing that letter to `y` changes the answer but not the output, so the algorithm is wrong on one of the two inputs. Every correct algorithm must read all $n$ letters, which is $\Omega(T)$. The same argument covers the word lists: with the one-word text `x` and a list of $k$ letters that are not `x`, an unread entry could be `x`. On the inputs used in this argument, the approach above matches this bound in expected time.

**Complexity:** Let $T$ be the length of the CSV text, $W$ the total length of both word lists, $C$ the number of columns in the header, $R$ the number of rows and $K$ the number of columns that a call names. Reading the text takes $O(T)$ time. Validation pads every short row to $C$ fields and lists its empty columns, so it takes $O(T + RC)$ time. The output can be that large. For example, a header of 500 columns with 500 one-field rows has only 3,390 characters, but the report lists 249,500 empty columns. Cleaning and counting take $O(T + W)$ expected time, because set lookups take expected constant time after hashing. The code also looks up each named column in the list of column names, which adds $O(KC)$ name comparisons. A set of the column names would reduce this to $K$ lookups of expected constant time. Space is $O(T + W + RC)$, because the rows and the report of invalid rows are kept.

**Variants:**

1. **Report or drop:** `validate_rows` returns the valid rows and a list of `InvalidRow` records. A caller that wants to drop ignores the second value.
2. **Remove or mask:** The `mask` argument is `None` or one character. A mask such as `x` is rejected, because `xxxx` would be a new word that Part 3 could count.
3. **Count per word:** `count_stop_words_by_word` does the real work, and `count_stop_words` sums it. One total cannot be split back into counts, so the finer result is the better base.
4. **Input in pieces:** `iter_csv` keeps its state between chunks. A chunk can end inside a quoted field, between two quotes, or between `\r` and `\n`. The tests cut one text at every pair of positions.
5. **All parts together:** `process_dataset` chains validate, clean and count, in that order.

**Follow-ups:**

1. **50 GB file:** I would open the file with `newline=""`, feed chunks to `iter_csv`, and handle one record at a time. Each valid record is cleaned, counted and written out, so memory holds one record plus the word sets. The current `validate_rows` keeps all rows, so it would become a generator. For parallel work I cannot cut the file at any newline, because a newline may sit inside quotes. I would find record boundaries first or ask for files that are already split. The counts from the workers add up at the end.
2. **Banned phrases:** I would split each phrase into words and store the phrases in a trie whose edges are words. At each word of the text I follow the trie and take the longest match. The rule for the text between the words must be agreed, for example whether `wire-fraud` matches `wire fraud`. With long overlapping phrases, Aho-Corasick keeps the scan linear in the text plus the number of matches.
3. **Matches inside words:** Aho-Corasick over characters finds all listed strings in one scan. The risk is false hits, where a short banned string damages an innocent longer word. I would ask for an allow list and would log hits before deleting anything. Removal can also join the two sides into a new banned word, so the one-pass argument above no longer holds and the rule must say whether to repeat.
4. **Evasion:** I would add steps to the normalizer, such as mapping `4` to `a`. For `s c a m` I would flag a run of single letters for review. Each step raises false hits, so I would measure precision on labeled rows and send doubtful rows to a person. Exact lists alone do not solve this problem.
5. **Other languages:** `\w` covers letters in all scripts and `casefold` handles pairs such as `ß` and `ss`. I would also normalize text and lists to NFC, because an accent stored as a separate mark splits a word. Chinese, Japanese and Thai do not put spaces between words, so they need a real word segmenter.
6. **Field that becomes empty:** I keep the row, because Part 1 describes the input as it was submitted. I would tell the interviewer about this case and offer a second check after cleaning. Masking avoids the case.
7. **Testing:** I would write one small dataset with a valid row, an empty field, a quoted comma and a short row. Then I add a banned word inside a longer word, mixed case, and a word on both lists. After that I compare random inputs with the slow version. For the reader, Python's `csv` module in strict mode is a ready reference, and the test file uses it that way.

**Notes from the report:**

- One candidate read the input with `BufferedReader` in Java. In Python, a string or `io.StringIO` fills the same role.
- The page rates this round as plain string handling with no real algorithm in it. The time goes into reading the prompt.
- For practice, write the CSV reader from memory, split text with `\w+` and `casefold`, and finish a three-part prompt in less than 45 minutes.

**Pitfalls:**

- `text.split("\n")` followed by `line.split(",")` breaks on quoted commas and quoted line breaks. Use it only if the interviewer says that quotes never occur, and say so aloud.
- `str.replace` removes parts of longer words.
- Tidying whitespace in every field changes fields that held no banned word.
- `mask * len(word.casefold())` can have the wrong length, because `ß` folds to two characters. Use the length of the original word.
- `zip(columns, record)` silently cuts long rows and drops missing columns. Check the width first.
- An entry such as `don't` can never equal one `\w+` word. The code rejects it, so the caller does not get a silent zero.
- Passing the string `"scam"` where a list is expected would ban the letters `s`, `c`, `a` and `m`.
- The last line may have no line end, so the reader needs a final flush.

**How to say it in the interview:**

1. "Let me restate the three parts, and then I will ask about quoting, blank fields, case and whole-word matching before I write code."
2. "I will separate reading from the rules. The reader turns text into records, and each part is a small function over rows."
3. "For Part 1, I compare each record with the header, and I return both the valid rows and the reasons for rejection. You can then report or drop."
4. "For Part 2, I scan each field once and look up each word in a set. The cost then does not grow with the length of the banned list."
5. "For Part 3, I reuse the same word rule and the same case helper, and I count per word so that a total or a breakdown is one line."
6. "I will run a small dataset with a quoted comma, a missing field and a banned word inside a longer word. The time is linear in the input, apart from the check of the column names and the report for short rows."
