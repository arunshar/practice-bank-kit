# n008: Longest-match tokenizer with unknown-token handling

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE, MLE | **Level:** not stated | **Round:** phone screen and onsite coding, 55 minutes | **Reported:** Jun 2026 | **Mentions:** 7 | **Difficulty:** medium

**Source:** a reported Anthropic interview (Jun 2026). The source gives the steps, one example block, three follow-ups and one variant. It states no size limits and no rules for bad input, so those parts are mine and are marked.

## Problem

A vocabulary is a dictionary from token strings to integer ids. It also holds one special key, `"UNK"`, whose id stands for text that no token covers.

Write `tokenize(text, vocab)`. It reads the text from left to right and returns a list of ids. At each position it follows these rules.

- Look at every vocabulary token that the remaining text starts with, and choose the longest one. Add its id to the output and move past it.
- When no token fits, add `vocab["UNK"]` to the output and move forward by one character.
- The key `"UNK"` is only a label for the unknown id. It never matches text, even when the text contains the letters `UNK`.

The interviewer then asks for these improvements, one at a time.

1. **Long text:** The work at one position must not grow with the length of the text.
2. **Merged unknowns:** `tokenize_merged(text, vocab)` returns one unknown id for each run of adjacent unknown ids. Be ready to do it in two ways. One way is a separate step, `collapse_unknown(ids, unknown_id)`, on a finished list. The other way merges while the text is read.
3. **Prepared vocabulary:** `Tokenizer(vocab).encode(text)` returns the same ids as `tokenize`. It may prepare the vocabulary once and must stop reading at a position as soon as no longer token is possible there.

You are expected to write and run your own tests during the round.

## Examples

**Examples from the source:** The vocabulary is `{"app": 1, "apple": 2, "UNK": -1}`.

| Text | `tokenize` | `tokenize_merged` |
|---|---|---|
| `"apple"` | `[2]` | `[2]` |
| `"bbb"` | `[-1, -1, -1]` | `[-1]` |
| `"appbbbapp"` | `[1, -1, -1, -1, 1]` | `[1, -1, 1]` |

The source shows the merged result only for the last row. I filled in the other two merged results from the rule.

**Examples that I added:**

| Vocabulary | Text | `tokenize` |
|---|---|---|
| `{"app": 1, "apple": 2, "UNK": -1}` | `"appl"` | `[1, -1]` |
| `{"app": 1, "apple": 2, "UNK": -1}` | `""` | `[]` |
| `{"UNK": 0}` | `"UNK"` | `[0, 0, 0]` |
| `{"ab": 1, "abc": 2, "cd": 3, "UNK": -1}` | `"abcd"` | `[2, -1]` |

The last row shows that the rule looks at one position at a time. It takes `abc` even though `ab` and `cd` would cover the whole text.

## Constraints

The source states no limits. These are my working limits for practice.

- The text has at most $10^6$ characters, and it may be empty.
- The vocabulary has at most $10^5$ tokens, and most tokens have fewer than 50 characters.
- Text and tokens may hold any Unicode characters. Matching is exact, so upper and lower case differ.

## Variants

**Variant 1, a bug hunt (from the source):** The interview starts with working files that hold `tokenize(text, vocab)` and `detokenize(tokens, vocab)`. The given `tokenize` is wrong. It grows a key by one character at a time, emits an id at the first vocabulary hit, and starts again with an empty key.

1. Explain why it fails on `vocab = {"a": 1, "ab": 2}` with `text = "ab"`. The source says that the output is `[1, ?]` and that the code then breaks.
2. Rewrite it so that it follows the longest-match rule.
3. Continue with the unknown-token steps and the prepared vocabulary.

The source describes the faulty code only in words. This is my reconstruction.

```python
def tokenize(text, vocab):
    ids, key = [], ""
    for char in text:
        key += char
        if key in vocab:
            ids.append(vocab[key])
            key = ""
    if key:
        ids.append(vocab["UNK"])
    return ids
```

The source does not show `detokenize`. In this bank, `detokenize(ids, vocab, unknown_text="UNK")` joins the token strings and writes `unknown_text` for the unknown id.

**Variant 2, a stream (this turns follow-up 2 into code):** `StreamTokenizer(vocab, merge_unknown=False)` has `feed(chunk)`, which takes bytes and returns the ids that are settled, and `finish()`, which returns the rest.

**Variant 3, many texts (this turns follow-up 3 into code):** `balanced_batches(sizes, batch_count)` splits work into batches of similar total size. `tokenize_many(texts, vocab, batch_count, run_map)` encodes all texts and keeps the input order.

## Follow-ups

1. Compare a large vocabulary with a short text against a small vocabulary with a long text. Which method do you choose in each case?
2. The text arrives as a stream of bytes. How do you emit tokens as the bytes arrive, without reading old text again?
3. You have many strings to tokenize. How do you run the work in parallel, and what can go wrong?

## Assumptions

1. **The sentinel:** The text `"UNK"` gives three unknown ids unless other tokens cover it. A different token that contains those letters, such as `"UNKNOWN"`, matches as usual.
2. **Ties:** Two different tokens that fit at one position have different lengths, so the longest one is unique.
3. **Missing UNK:** The bug-hunt vocabulary has no `"UNK"` key. A missing key is allowed, and `ValueError` is raised only when an unknown id is needed.
4. **Ids:** An id is any integer, including zero and negative numbers. A `bool` is rejected. Two keys may not share an id, because decoding would be ambiguous and a real token could be merged as an unknown. A shared id raises `ValueError`.
5. **Empty token:** An empty token string raises `ValueError`, because it would match without moving forward.
6. **Empty text:** The result is `[]`. The vocabulary is still checked.
7. **What merges:** Only adjacent unknown ids merge. A real token that repeats is kept each time. The unknown id is `vocab["UNK"]`, which need not be `-1`.
8. **Decoding:** An id that is not in the vocabulary raises `ValueError`. Decoding cannot restore the characters that became unknown.
9. **Stream units:** The bytes are UTF-8, and one unknown id covers one character, not one byte. Bytes that are not valid UTF-8 raise `ValueError`. So does a stream that ends inside a character.
10. **When the stream emits:** An id comes out as soon as no later character can change it. After `"app"` the stream waits, because `"apple"` is still possible. After `"apple"` it emits at once, because no longer token starts that way. A merged unknown comes out at the start of its run.
11. **Batches:** A batch may be empty. The largest batch total is at most $4/3$ of the best possible largest total. `batch_count` below 1 and negative sizes raise `ValueError`.
