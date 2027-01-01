# g137: Compact storage for a repetitive vector, and its dot product

**Metadata:** kind coding, topic two pointers and sliding window, roles SWE and infrastructure engineer, level L4 (AI infrastructure loop), round phone screen and onsite coding (45 minutes), last asked January 2026 (21 Jan 2026), mentions 1, difficulty medium, frequency single report.

**Source:** a reported Google interview (Jan 2026). The page describes one coding round in the style of a phone screen, and its stage line names both stages. It says that the interviewer cared more about a clean storage choice and a clear dot product than about the last bit of speed. It gives one worked example and no limits.

## Problem

You have a very long vector of integers. The same value often repeats many times in a row, as in `[7, 7, 7, 0, 0, 0, 0, 5, 5]`.

**Part 1:** Design a compact way to store such a vector, so that you do not store every entry. Compare at least three options:

- pairs of a value and the length of its run,
- pairs of an index and a value, for the entries that are not zero,
- one default value, plus the entries that differ from it.

**Part 2:** Two vectors of equal full length are stored in that form. Write a function for their dot product, which is the sum of the products of entries at the same position. Aim for the case in which both stored forms are much shorter than the full vectors.

The source leaves the interface to you. This bank uses pairs `(value, run length)` as the main format, with these names:

- `encode_runs(values)` returns the list of pairs.
- `dot_product(first, second)` takes two lists of pairs.
- `RunLengthVector(values)` wraps both. It has the methods `runs()`, `length()` and `dot(other)`. The class method `RunLengthVector.from_runs(runs)` accepts stored pairs.

## Examples

The first two encodings and the first dot product come from the source. The other rows are mine.

| Vector | Pairs |
|---|---|
| `[3, 3, 3, 0, 0, 0, 4, 4]` | `[(3, 3), (0, 3), (4, 2)]` |
| `[1, 1, 1, 1, 2, 2, 2, 2]` | `[(1, 4), (2, 4)]` |
| `[7, 7, 7, 0, 0, 0, 0, 5, 5]` | `[(7, 3), (0, 4), (5, 2)]` |

| First | Second | Result | Reason |
|---|---|---|---|
| `[(3, 3), (0, 3), (4, 2)]` | `[(1, 4), (2, 4)]` | 25 | Three products of 3, three products of 0 and two products of 8 give 9 + 0 + 16. |
| `[(7, 3), (0, 4), (5, 2)]` | `[(1, 9)]` | 31 | The second vector is all ones, so this is the sum of the first. |
| `[(3, 2), (3, 2)]` | `[(5, 4)]` | 60 | Neighboring runs may hold the same value. |
| `[(2, 1000000000000)]` | `[(3, 999999999999), (-5, 1)]` | 5999999999984 | The full vectors have $10^{12}$ entries. |
| `[]` | `[]` | 0 | Both vectors are empty. |

## Constraints

The source states no limits. I use these:

- Each list has up to $10^5$ pairs.
- One run length can be as large as $10^{12}$, so the full vector may not fit in memory.
- Values are integers of any sign.

## Variants

The source names the first two formats as options to discuss. The third variant is mine.

1. **Mostly zeros:** Store a dictionary from index to value. Write `encode_sparse(values)` and `dot_product_sparse(first, second)`. For `{2: 5, 4: -1}` and `{0: 9, 4: 7}` the result is -7.
2. **Mostly one other value:** Store the most common value as a default, plus the entries that differ. Write `DefaultVector(values)` with the methods `length()` and `dot(other)`. Its field `default` holds the common value, and its field `changes` maps an index to the difference from the default. For `[7, 7, 1, 7, 9]` the default is 7 and the changes are `{2: -6, 4: 2}`. The dot product with `[2, 2, 2, 2, 3]` is 71.
3. **One large vector, many small queries:** One vector has very many runs, and each query vector has only a few. Write `RunLengthVector.dot_with_few_runs(runs)`, which must be much cheaper than reading the large vector again.

## Follow-ups

The source asks the first question. The others are mine.

1. When does each of the three formats win?
2. What can go wrong with number sizes in C++ or Java?
3. The pairs arrive as two streams that do not fit in memory. What changes?
4. How would you split the work over several machines?
5. How do you change one entry of a stored vector?

## Assumptions

- **Pair order:** The value comes first and the run length second, as in the source.
- **Different lengths:** The source promises equal lengths. I raise `ValueError` when they differ. `dot_product_sparse` cannot check this, because the dictionaries hold no length.
- **Run lengths:** A run length is an integer of at least 1. Anything else raises `ValueError`.
- **Equal neighbors:** `dot_product` accepts neighboring runs with the same value. `encode_runs` and `RunLengthVector` join them.
- **Input types:** Pairs must come in a list or a tuple, so a generator raises `ValueError`. Values must be integers, and `True` and `False` do not count as integers.
- **Empty vectors:** They are allowed, and their dot product is 0.
- **Default value:** When two values are equally common, the one that appears first becomes the default. An empty vector has the default 0.
