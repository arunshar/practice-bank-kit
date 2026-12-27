# e020: List the citations in paragraphs and order the sources by first use

- **Kind:** coding
- **Topic:** arrays, hashing and prefix sums
- **Roles:** not stated
- **Level:** not stated
- **Round:** not stated
- **Difficulty:** not tagged
- **Reported month:** not shown
- **Mentions:** 1
- **Source:** a reported Perplexity interview (month not shown). A full statement was available, but it leaves several rules open.

## Problem

You receive two inputs.

- `paragraphs` is a list of text strings. Each string holds zero or more citation numbers, written in one fixed text pattern.
- `sources` is a list of sources. A citation number points to one entry of this list. The interviewer says whether numbering starts at 0 or at 1.

**Task 1:** Output the citation numbers that appear in `paragraphs`. The same number may appear many times. The source does not say whether to keep repeats, so ask.

**Task 2:** Produce a new source list without repeated sources. Order it by the first time each source is cited in `paragraphs`. When several numbers point to the same source, keep one copy.

**Possible extension:** Renumber the citations in the text so that they match the new list. Also return the mapping from old numbers to new numbers.

```python
def extract_citations(paragraphs: list[str], unique: bool = False) -> list[int]: ...
def reorder_sources(paragraphs: list[str], sources: list[str], base: int = 1) -> list[str]: ...
def renumber_citations(
    paragraphs: list[str], sources: list[str], base: int = 1
) -> tuple[list[str], list[str], dict[int, int]]: ...
```

`renumber_citations` returns the new paragraphs, the new source list and the mapping, in that order.

The signatures and the rules below are my practice choices. The tests rely on them.

- A citation is `[n]`, where `n` is one or more of the digits `0` to `9`. Other bracketed text is ordinary text. A citation never crosses two paragraphs.
- `base` is 0 or 1 and defaults to 1. Any other value raises `ValueError`, including the float `1.0`.
- With `unique=True`, each number is listed once, at the place where it first appears.
- Two sources are the same when their strings are exactly equal. A source that no paragraph cites is left out.
- `reorder_sources` and `renumber_citations` raise `ValueError` for a number that has no entry in `sources`. `extract_citations` reports every number it finds.
- New numbers use the same `base`. The mapping has one key for each cited old number. The inputs are not changed.

## Examples

**Example 1 (from the source, which calls it illustrative):**

```text
paragraphs = ["A[2] B[1]", "C[2] D[3]"]
sources    = ["src1", "src2", "src2", "src3"]
extract_citations(paragraphs)              -> [2, 1, 2, 3]
extract_citations(paragraphs, unique=True) -> [2, 1, 3]
```

The source orders the sources by the numbers 2, then 1, then 3, and then removes repeats. It does not write out the final list. With my default `base=1`, my result is `["src2", "src1"]`.

**Example 2 (from the source, empty input):**

```text
paragraphs = []
sources    = []
citations   -> []
new sources -> []
```

**Example 3 (mine, Example 1 read with `base=0`):**

```text
reorder_sources(paragraphs, sources, base=0) -> ["src2", "src3"]
```

**Example 4 (mine, renumbering Example 1 with `base=1`):**

```text
new paragraphs -> ["A[1] B[2]", "C[1] D[1]"]
new sources    -> ["src2", "src1"]
mapping        -> {2: 1, 1: 2, 3: 1}
```

**Example 5 (mine, text that only looks like a citation):**

```text
extract_citations(["x[a] y[] z[ 1] w[-1] v[1, 2] [[3]][4][05]"]) -> [3, 4, 5]
```

## Constraints

- The source gives no size limits and says to clarify them in the interview.
- For practice, assume that the whole input fits in memory.

## Variants

- **Keep or drop repeats (from the source):** Task 1 may return every appearance or each number once.
- **Numbering base (from the source):** The numbers may start at 0 or at 1.
- **Renumbering (from the source):** The text and the mapping are updated to match the new source list.

## Follow-ups

The source showed no follow-ups. These are mine.

1. Two sources are the same page written in slightly different ways. How do you treat them as one?
2. The text may also hold grouped citations such as `[1, 3]`. What changes?
3. The answer arrives as a stream of small text pieces. How do you renumber it while it arrives?
4. A language model cites a number that has no source. What should the product do?
5. After renumbering, a sentence may end in `[1][1]`. How do you clean that up?

## Assumptions

- **Pattern:** The `[n]` form comes from the source's illustrative example. The real pattern is not confirmed. I accept ASCII digits only, so `[05]` means 5 and is rewritten in the new form.
- **Very long numbers:** By default, Python refuses to convert more than 4,300 digits to an integer. Such a marker therefore raises `ValueError`.
- **Nested brackets:** In `[[3]]` the inner `[3]` is a citation, and the outer brackets are ordinary text.
- **Numbering base:** The source leaves it to the interviewer. I default to 1.
- **Task 1 output:** I keep repeats in appearance order by default. I never sort the numbers.
- **Equal sources:** Exact string equality decides. Case and spaces count.
- **Uncited sources:** They are dropped, because no first use exists for them.
- **Bad numbers:** I raise `ValueError`. With `base=1`, the number 0 is bad.
- **Renumbering:** All citations are replaced in one step, so a new number is never renumbered again.
