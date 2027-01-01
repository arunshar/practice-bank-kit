# x002: Remove repeated titles across home page shelves

**Metadata:** kind: coding | topic: arrays, hashing and prefix sums | roles: Software Engineer (Member, Commerce and Games) | level: L4 and L5, one report not stated | round: technical phone screen, problem solving round of about 60 minutes | reported month: Jan 2026, Feb 2026, Mar 2026 (two reports), Apr 2026 (guide) | mentions: 4 | difficulty: untagged

**Source:** four reported Netflix interviews (Jan 2026, Feb 2026 and two in Mar 2026). The Feb 2026 report describes an interview from late 2025. The source also tags the public problem Find All Duplicates in an Array as related. The answer was written for this bank.

## Problem

A streaming home page is a list of shelves. Each shelf is an ordered list of titles. One title can repeat inside a shelf, and it can also appear on several shelves. Return the shelves without the unwanted repeats, and keep the remaining titles in their original order. Ranking and recommendation are out of scope.

The interviewer states this task vaguely on purpose. You must ask for the input, the output and the meaning of a repeat. The reports describe two versions.

**Part 1, the whole page is unique:** Inside a shelf, the first copy of a name stays and the later copies go. Across shelves, a name stays only on the earliest shelf that has it. The user can scroll in both directions, so every title counts.

**Function to write:** `dedupe_everywhere(shelves) -> list[list[T]]`

**Part 2, only the visible part is unique:** Each shelf shows at most `x` titles before the user scrolls sideways. This visible part is the viewport. Ignore vertical scrolling, so every shelf counts as on screen. Build each output shelf from left to right with two rules:

- While the output shelf holds fewer than `x` titles, skip a title that is already visible on this shelf or on an earlier shelf. Otherwise, keep it, and it becomes visible.
- Once the output shelf holds `x` titles, skip a title only when this same output shelf already holds it. A title kept under this rule is hidden, so it does not restrict other shelves.

**Function to write:** `dedupe(titles: list[list[int]], x: int) -> list[list[int]]`

## Examples

Part 1. All five examples come from the source.

| # | Shelves | Answer |
|---|---|---|
| 1 | `[A B C A]`, `[B D E]`, `[E F A]` | `[A B C]`, `[D E]`, `[F]` |
| 2 | `[X X X]`, `[X Y X Z]` | `[X]`, `[Y Z]` |
| 3 | `[]`, `[A]`, `[A A A]`, `[B A C]` | `[]`, `[A]`, `[]`, `[B C]` |
| 4 | `[A B C]` | `[A B C]` |
| 5 | `[A]`, `[]`, `[A]` | `[A]`, `[]`, `[]` |

Part 2. The source gives the inputs of examples 6 and 7. Examples 8 and 9 were written for this bank.

| # | `titles` | `x` | Answer |
|---|---|---|---|
| 6 | `[[1,2,2,3,4],[1,2,5,6,4]]` | 3 | `[[1,2,3,4],[5,6,4]]` |
| 7 | `[[5,5,1,2],[1,1,1,2,3]]` | 1 | `[[5,1,2],[1,2,3]]` |
| 8 | `[[1,2,3],[3,1,4]]` | 2 | `[[1,2,3],[3,4]]` |
| 9 | `[[1],[1,5,6,1,1]]` | 2 | `[[1],[5,6,1]]` |

The source prints `[[5],[1,2,3]]` for example 7. That output breaks the source's own rules, and the source's own code returns the answer in the table. The assumptions below explain the choice.

## Constraints

All limits come from the source.

- **Part 1:** The page has 1 to 2000 shelves, and each shelf has 0 to 2000 names. The page has at most $2 \times 10^6$ names in total. A name uses visible ASCII characters and has no spaces.
- **Part 2:** $1 \le x \le 100$. Each shelf has 1 to 100 titles, and each title is an integer from 1 to 1000.

## Variants

The first three variants come from the source.

1. **Text input:** Line 1 holds the shelf count R. Each of the next R lines holds one shelf, with names separated by spaces. An empty line is an empty shelf. Print R lines. Write `dedupe_text(text) -> str`.
2. **Readings of the vague prompt:** One candidate worked through several readings before reaching part 2. For each one, find a small page that separates it from part 2.
   - Every repeat on the whole page goes, as in part 1.
   - The page-wide rule holds only until the page has collected about `x` different titles, and no rule applies after that.
   - The page-wide rule covers the first `x` titles of each shelf, and the rest of a shelf is compared only with the rest of that same shelf.
3. **Open design talk:** The page loads content while the user scrolls, and no title may appear twice anywhere. The written prompt asks for no code, but the candidate reported that the interviewer did ask for some. Cover these points:
   - Define a duplicate. It may be the same title id, or the same show with different episodes.
   - Keep titles unique across shelves that choose their candidates independently, across lazy loading and paging, and across A/B experiments and different candidate sources.
   - Name the data structures and the APIs.
   - Decide when to remove repeats: before candidate retrieval, after ranking, or before rendering. Explain how a shelf that lost titles is refilled.
   - Compare removal on the client with removal on the server. Cover caching, concurrent requests and layout jumps.

   The code part was chosen for this bank. Write `ScrollSession(identity=None)` with `load(page_key, candidates, size) -> list`. It returns up to `size` candidates that this visit has not served yet. A repeated `page_key` returns its first answer again.

## Follow-ups

The first three follow-ups come from the source. The signatures and the last follow-up were written for this bank.

1. **Insert a shelf:** A new shelf arrives at any position in the middle of the page. Update the answer, and write passing tests on the spot. Write `UniquePage(shelves)` for part 1 and `ViewportPage(shelves, x)` for part 2. Both have `insert(position, shelf)` and `shelves()`.
2. **Different devices:** Devices show a different number of titles per shelf. Write `dedupe_by_device(titles, widths) -> dict`, where `widths` maps a device name to its width. Also write `dedupe_by_shelf_width(titles, widths)`, where shelf `i` has its own width. It raises `ValueError` when `widths` does not hold exactly one width per shelf.
3. **Production scale:** A cache inside one server is not enough. Which shared store do you use, and what does it cost?
4. **Remove a shelf:** What changes when a shelf leaves the page? A discussion is enough.

## Assumptions

- **Two versions:** Part 1 and part 2 are different products. Ask which one the interviewer wants before you write code.
- **Same title:** Two titles are the same when they are equal. Names are case-sensitive, so `a` and `A` differ.
- **Empty results:** A shelf that loses all of its titles stays in the answer as an empty list. The answer has one shelf per input shelf.
- **The exact boundary in part 2:** The count is the number of titles already kept on this output shelf. The title that makes the count reach `x` is still visible. The next kept title is hidden.
- **Skipped titles:** A skipped title is not saved for later. If another copy of it comes after the shelf holds `x` titles, that copy can stay, as example 9 shows.
- **Short shelves:** A shelf may end with fewer than `x` titles. The function never invents a replacement.
- **Example 7:** The stated rules win over the printed output.
- **Invalid width or size:** Any width, `x` or `size` that is not an integer of at least 1 raises `ValueError`. `True` is also rejected.
- **Larger input:** The list functions accept empty shelves, an empty page and values beyond the limits. They do not check the title values.
- **Text input:** The shelf count uses only the digits 0 to 9 and lies in 1 to 2000. Missing lines at the end are empty shelves. Extra non-empty lines, tabs and other characters outside visible ASCII raise `ValueError`. Extra spaces are ignored, and Windows line endings are accepted.
- **Insert position:** The position is the index of the new shelf after the insertion. It lies in 0 to the current shelf count, and both ends are allowed. Any other value raises `ValueError` and changes nothing.
- **Input safety:** No function changes its input, and the page classes copy what they receive.
- **Scrolling:** A repeated `page_key` returns its first answer even when the new candidates or the new size differ. An empty first answer is also kept.
- **Collapsed panels:** The source's hint and test panels were closed, and its design answer was empty. The part 2 rules come from the candidate's final version and the source's own code.
