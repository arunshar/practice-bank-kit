# e004: Explain and speed up a byte tokenizer, then estimate token counts

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** not stated | **Round:** online assessment, 240 minutes | **Reported:** month not shown (the trend guide places the mentions in the six months before 7 May 2026) | **Mentions:** 3 | **Difficulty:** untagged

**Source:** a reported Perplexity interview (month not shown). Only a short summary was available. It gives the three stages: describe a slow reference, write a faster `tokenize` with the same output, and estimate token counts under a sampling budget. It shows no reference code, no example and no limits. The reference code below is my reconstruction, and every part that is mine is marked.

## Problem

You receive a byte tokenizer that is correct but slow. You work through three stages.

**Stage 1, read the code:** Describe exactly what the reference does. Your description should let another engineer rebuild it and get the same ids on every input. This listing is mine, because the source does not show the real one.

```python
class SlowByteTokenizer:
    def __init__(self, merges):
        self.table = {tuple(pair): 256 + k for k, pair in enumerate(merges)}

    def tokenize(self, text):
        ids = list(text.encode("utf-8"))
        while True:
            best_id, best_pos = None, None
            for pos in range(len(ids) - 1):
                new_id = self.table.get((ids[pos], ids[pos + 1]))
                if new_id is not None and (best_id is None or new_id < best_id):
                    best_id, best_pos = new_id, pos
            if best_id is None:
                return ids
            ids[best_pos:best_pos + 2] = [best_id]
```

**Stage 2, make it fast:** Write a class `ByteTokenizer(merges)` with a method `tokenize(text)`. It must return exactly the same list of ids as the reference on every text, and it must stay practical on long texts.

**Stage 3, estimate the count:** Write `estimate_token_count(text, tokenize, budget, piece_size=256, rng=None)`. It returns an estimate of `len(tokenize(text))`.

- `tokenize` is a function that you may call but not look into. You must not write the tokenizer rules a second time here.
- All calls together may pass at most `budget` characters to `tokenize`.
- When the whole text fits in the budget, return the exact count.
- When it does not fit, no single call may receive more than `piece_size` characters. Each call receives a slice of the text.

## Examples

The source shows no examples. All of these are mine.

`merges[k]` creates the id `256 + k`. Table A is `[(97, 98), (256, 99), (256, 256)]`. Its new ids are 256 for `ab`, 257 for `abc` and 258 for `abab`.

| Merges | Text | Ids |
|---|---|---|
| Table A | `"abab"` | `[258]` |
| Table A | `"ababc"` | `[256, 257]` |
| `[(97, 97)]` | `"aaa"` | `[256, 97]` |
| `[(98, 99), (97, 98)]` | `"abc"` | `[97, 256]` |
| `[]` | `"hé"` | `[104, 195, 169]` |
| Table A | `""` | `[]` |

For stage 3, take a tokenizer that returns one id per character, a text of 1000 characters and a budget of 8. The estimate is 1000. With a budget of 1000 or more, the function makes one call and returns the exact count.

## Constraints

The source states no limits. These are my working limits for practice.

- The text has up to $10^6$ characters, and it may be empty.
- There are up to $10^5$ merges.
- The budget is at least 1 character.
- A text of 20,000 characters should take well under a second in stage 2.

## Variants

The listing titles show the stages as separate items: understand the code, implement `tokenize`, estimate the token count, and one combined item. A candidate may therefore meet one stage alone.

These practice variants are mine, and the code covers all of them.

1. **Go back to bytes:** `ByteTokenizer.decode(ids)` returns the bytes that the ids stand for. A token may be built from thousands of nested merges.
2. **Find safe cuts:** `ByteTokenizer.safe_cuts(text)` returns the increasing list of byte offsets `i` for which no token of the vocabulary holds byte `i - 1` and byte `i` of the text side by side. With Table A, `"ababcab"` gives `[5]`. Then explain why tokenizing the pieces between such cuts gives the same ids as the whole text.
3. **Remove the cutting error:** `estimate_token_count_corrected(text, tokenize, budget, piece_size=256, rng=None)` follows the rules of stage 3. It also corrects for the extra tokens that appear because a slice starts and ends at an arbitrary place.
4. **Report the uncertainty:** `estimate_with_error(text, tokenize, budget, piece_size=256, rng=None)` returns `(estimate, standard_error)`. When the text does not fit, cut it into $N$ consecutive slices of `piece_size` characters and draw $m$ = `budget // piece_size` different slices at random. Let slice $j$ have $s_j$ characters and $c_j$ tokens, and let $r = \sum c_j / \sum s_j$ over the drawn slices. The estimate is $r$ times the text length. The standard error is $N \sqrt{(1 - m/N)\, v / m}$ with $v = \sum (c_j - r s_j)^2 / (m - 1)$.

## Follow-ups

The source lists no follow-ups. These are mine.

1. How do you convince a reviewer that the fast version always matches the reference?
2. Why can you not take the longest matching token at each position?
3. How do you use several cores on one very long text?
4. Many requests repeat the same words. How do you use that?
5. How do you choose the slice length for a fixed budget?
6. On which texts does the estimator fail, and what would you do about it?
7. The text arrives as a stream. When can you send out a token?
8. The caller must never exceed a context limit. Is the estimate good enough?

## Assumptions

- **Merge rule:** The reference joins one adjacent pair per round. It chooses the pair with the smallest new id, which is the earliest entry of `merges`.
- **Tie rule:** When the same pair occurs at several positions, the leftmost one is joined first. So `"aaa"` with the merge `(97, 97)` gives `[256, 97]`.
- **Text:** The input is a `str`, and it is turned into UTF-8 bytes. Another type raises `TypeError`. A lone surrogate has no UTF-8 form, so it raises `UnicodeEncodeError`, which is a kind of `ValueError`.
- **Characters and bytes:** A merge may join bytes inside one character, so a token need not be valid text. This is why `decode` returns `bytes`.
- **Merge list:** Each entry holds two ids that already exist at that point of the list. An unknown id, a negative id, a repeated pair, a wrong length or a value that is not an `int` raises `ValueError`. Booleans are rejected too.
- **Decode input:** An id that is negative, too large or not an `int` raises `ValueError`. An empty list gives `b""`.
- **Budget unit:** The budget counts characters over all calls. The source does not state the unit.
- **Budget boundary:** A text with exactly `budget` characters fits, so it gets the exact count.
- **Accuracy:** The source states no target. My tests ask for an error below 10% on long texts, including a text whose token rate changes halfway.
- **Randomness:** `rng` is a `random.Random` object. The same seed gives the same estimate.
- **Return value:** Both integer estimators return 0 for an empty text and at least 1 for any other text that does not fit. `estimate_with_error` returns two floats.
- **Bad sizes:** A `budget` or `piece_size` that is not an `int` of at least 1 raises `ValueError`. The corrected version needs `piece_size` of at least 2, and a budget of at least 4 when the text does not fit. The version with an error needs a budget of at least two slices when the text does not fit.
- **AI tools:** Assume that they are not allowed in the assessment unless the platform says so.
