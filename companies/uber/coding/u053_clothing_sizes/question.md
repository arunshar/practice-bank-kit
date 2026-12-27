# u053: Sort clothing sizes

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE, level new grad, round video interview (45 minutes of coding, then 10 minutes of behavioral questions), interview in May 2026 and reported Jul 2026, difficulty untagged, 1 mention. The source is a reported Uber interview (Jul 2026).

## Problem

A shop describes its stock with clothing sizes. Write a function that puts the sizes in order from small to large.

In the interview, the prompt was only one sentence about a list of clothing sizes, and the candidate had to ask for the input format. The answers were that the input is a string and that the sizes are S, M and L.

Write `sort_sizes(sizes)`. Each character of the string `sizes` is one garment. `S` is small, `M` is medium and `L` is large. Return a string with every `S` first, then every `M`, then every `L`. Leave out any other character.

## Examples

Examples 1 to 3 come from the source. Examples 4 and 5 are mine.

| Example | `sizes` | Result | Note |
| --- | --- | --- | --- |
| 1 | `"MSLMS"` | `"SSMML"` | |
| 2 | `"LLSSMM"` | `"SSMMLL"` | |
| 3 | `"MXLZS"` | `"SML"` | `X` and `Z` are not sizes. |
| 4 | `""` | `""` | |
| 5 | `"smlXZ"` | `""` | Lowercase letters are not sizes here. |

## Constraints

- `0 <= len(sizes) <= 100000`.
- `sizes` can contain characters other than `S`, `M` and `L`.
- The written version reads `sizes` from one input line and prints the sorted string.
- These limits come from the written version of the problem in the source. The interviewer stated no limits.

## Variants

The interviewer asked for no variants. The candidate added the first two without being asked. The interfaces are mine, so that you can practice them in code.

1. **Any size order:** Write `sort_size_labels(labels, order)`. `labels` holds size names such as `XS` or `XL`, and `order` lists the valid names from first to last. Return a list of the valid labels in that order, and leave out the rest. For example, `["L", "XS", "XL", "M", "XS", "??"]` with the order `["XS", "S", "M", "L", "XL"]` gives `["XS", "XS", "M", "L", "XL"]`.
2. **Check the output:** Write `is_correct_result(labels, result, order)`. Return `True` when `result` is the correct answer to variant 1, and `False` otherwise. The candidate checked only that the output was in order. This version must also notice lost or invented labels.

## Follow-ups

The source reports no follow-ups from the interviewer. These four are mine.

1. **In place:** The sizes arrive as a list of single letters. Write `sort_sizes_in_place(sizes)`, which reorders that list without building a second one.
2. **Whole garments:** Each item is now a pair of a name and a size. Write `sort_garments(garments, order)`, which returns the pairs in size order. Two garments of the same size keep their input order.
3. **Large data:** What changes when the sizes come as an endless stream, or from many machines?
4. **Packed string:** Suppose that the input is still one string, but the sizes now include `XS` and `XL`. How do you read `"XLSXSM"`?

## Assumptions

- **Unknown sizes:** They are dropped. This was the candidate's own choice, and the written version of the problem adopted it. Ask the interviewer first, because an error can be the better behavior for real stock.
- **Case and spaces:** Matching is exact. `s`, a space and `" S"` are all unknown.
- **Ties:** Equal labels are identical strings, so their relative order cannot be seen in `sort_sizes` or `sort_size_labels`. It can be seen in `sort_garments`, where ties keep the input order.
- **Empty input:** An empty input gives an empty result. An empty `order` is allowed, and every label is then unknown.
- **Valid order:** `order` holds distinct, non-empty strings. A repeated, empty or non-string entry raises `ValueError`.
- **Valid types:** `sizes` in `sort_sizes` must be a string. In the other functions, every label must be a string. Anything else raises `ValueError`.
- **Plain strings as lists:** Passing a plain string as `labels`, `result` or `order` raises `ValueError`, because Python would split `"XL"` into `X` and `L`.
- **Input safety:** Only `sort_sizes_in_place` changes its argument.
- **In-place unknowns:** `sort_sizes_in_place` returns `None`. An entry other than `S`, `M` or `L` raises `ValueError`, and the list stays as it was. A plain string in place of the list also raises `ValueError`, because Python cannot change a string.
- **Garments of unknown size:** `sort_garments` drops them, like variant 1.
