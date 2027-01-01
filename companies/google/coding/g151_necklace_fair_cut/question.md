# g151: Cut a circular necklace at most twice so both pieces hold equal counts of each letter

**Metadata:** kind coding, topic two pointers and sliding window, roles SWE and MLE, level L4 (AI/ML loop), round onsite coding (fourth round), 45 minutes, single report, last asked 3 May 2026, mentions 1, difficulty hard.

**Source:** a reported Google interview (May 2026). The source links one related discussion, which is also dated May 2026.

## Problem

A necklace is a circular string `s` that holds only the letters `D` and `R`. It has as many `D`s as `R`s.

Cut the necklace at no more than two positions so that you get two pieces. The two pieces must hold equal counts of each letter, so each one gets half of the `D`s and half of the `R`s.

Return the positions of the cuts. Say so when a single cut does the job, and say so when no such split exists. You also have to explain why two cuts are enough, and the interviewer asks for that argument before the code.

The function to write is `find_cuts(s) -> list[int] | None`.

- Position `p` lies between `s[p - 1]` and `s[p]`.
- `[p]` means that one cut is enough. The pieces are `s[:p]` and `s[p:]`.
- `[i, j]` with `i < j` means two cuts. The pieces are `s[i:j]` and `s[j:] + s[:i]`, because the two outer parts are joined on the necklace.
- `None` means that no split exists.

A small helper, `pieces(s, cuts)`, returns the two pieces for a list of cut positions. It raises `ValueError` when a position is not between 1 and `len(s) - 1`, when two positions do not rise, when there are more than two positions, or when a non-empty necklace has no cut.

## Examples

These examples come from the source.

| `s` | Result | Why |
|---|---|---|
| `"DRDR"` | `[2]` | One cut gives `"DR"` and `"DR"`. |
| `"DDRR"` | `[1, 3]` | One cut in the middle gives `"DD"` and `"RR"`, which is not fair. Two cuts give `"DR"` and `"RD"`. |
| `"DDDRRR"` | `None` | Each piece would need one and a half `D`s. |

These examples are mine.

| `s` | Result | Why |
|---|---|---|
| `"DR"` | `None` | There is only one `D`, so the pieces cannot match. |
| `"DDDDRRRR"` | `[2, 6]` | The pieces are `"DDRR"` and `"RRDD"`. |
| `""` | `[]` | Both pieces are empty and no cut is needed. |

## Constraints

The source states no limit on the length. This entry assumes up to $2 \cdot 10^5$ letters.

## Variants

These variants are mine.

1. **Different totals:** The number of `D`s and the number of `R`s may differ. The two pieces must still hold equal counts of each letter. The function is `find_cuts_any_counts(s)`.
2. **Balance inside each piece:** Read the task in another way. Each piece must be non-empty and must hold as many `D`s as `R`s, and the two pieces may have different lengths. The function is `find_balanced_cuts(s)`.

## Follow-ups

The source names the first one. The others are mine.

1. Why are two cuts enough, and when does no split exist?
2. Suppose the running count of `D`s is already stored. Can you find a split without reading the whole string? The function is `find_cuts_from_counts(d_before)`, where `d_before[i]` is the number of `D`s among the first `i` letters.
3. What changes with three or more letters?
4. Is the answer unique, and which one do you return?

## Assumptions

- **Where the string starts:** The source says that one cut is enough for `"DRDR"`. That is true only if the place where the written string starts and ends is already open. On a closed ring, one cut gives a single piece, so you would also cut at that place. Say this to the interviewer.
- **Choice of answer:** One cut wins when it works. Otherwise the code returns the pair with the smallest `i`. The source accepts any valid pair.
- **Bad input:** A letter other than `D` or `R` raises `ValueError`. In `find_cuts`, different totals of `D` and `R` also raise `ValueError`.
- **Balanced variant:** It needs equal totals and raises `ValueError` otherwise. It returns one cut if one is enough, with the smallest position. Otherwise it returns a pair with the smallest `j`. It returns `None` when no split into two non-empty pieces exists.
- **Stored counts:** `find_cuts_from_counts` trusts its list and may return any valid pair. It returns one cut when the two halves of the written string already match.
