# x017: Billboard title picker without an immediate repeat

**Metadata:** kind: coding | topic: heaps, top-k, intervals and sweep line | roles: Software Engineer, ML Infra | level: not stated | round: onsite round 1, 60 minutes | reported month: Mar 2026 | mentions: 1 | difficulty: not stated

**Source:** This is a reported Netflix interview (Mar 2026). The candidate's own summary gives the two methods and the five rules. The page adds a fuller statement, the examples and the text format. A trend guide from the same source lists the question once under coding and once under machine learning, and both rows point to this one report.

## Problem

A user's home page has one large billboard that shows a single movie or show. You are building the service that decides which title goes there. Every title has an id and a score that says how relevant the title is to this user.

Write a class with two methods.

- `upsertTitleScore(title_id: str, score: float)` stores a new title, or replaces the score of a title that is already stored.
- `getTopTitle() -> str` returns the id of the title to show now.

The service follows these rules.

1. **Score order:** Among the titles that may be shown, the highest score wins.
2. **No immediate repeat:** Two `getTopTitle` calls in a row must return different titles whenever a second title exists.
3. **Coming back:** A title that was shown can be shown again in a later call, as long as rules 1 and 2 hold.
4. **Single title:** When only one title is stored, every call may return it.
5. **Updates:** The same title can be upserted many times. The newest score counts, and later calls must reflect it.

Any fixed rule for equal scores is fine. You are also asked to explain your choice of data structures and to give the time and space cost of both methods.

**Class to write:** `BillboardPicker()` with the two methods above. The class name is this bank's.

## Examples

These five examples come from the source. `GET` stands for `getTopTitle()`.

| Calls | Titles returned | Source's remark |
|---|---|---|
| `A=10`, `B=9`, then 4 times `GET` | A, B, A, B | one valid output |
| `A=10`, then 3 times `GET` | A, A, A | none |
| `A=10`, `B=9`, `GET`, `B=100`, `GET`, `GET` | A, B, A | B must come first after its update |
| `A=10`, `B=9`, `C=8`, then 5 times `GET` | A, B, A, B, A | one valid output |
| `A=10`, `B=10`, then 3 times `GET` | A, B, A | depends on the tie rule |

The next three examples were written for this bank.

| Calls | Titles returned | Reason |
|---|---|---|
| `A=10`, `B=9`, `GET`, `A=1000`, `GET`, `GET` | A, B, A | A new score does not lift the block on A. |
| `A=10`, `B=9`, `C=8`, `GET`, `A=1`, then 4 times `GET` | A, B, C, B, C | A falls to the last place. |
| `A=10`, `A=10`, `B=9`, `B=9`, then 4 times `GET` | A, B, A, B | A repeated upsert does not add a second copy. |

## Constraints

The source gives no size limits. This bank uses the limits below.

- There are up to $10^5$ titles and up to $10^5$ calls, in any mix.
- Memory must stay proportional to the number of stored titles, even after many updates of the same title.
- Titles are non-blank strings. Scores are finite numbers, and they can be negative.

## Variants

1. **Text commands:** The source tests the service through lines of text. `UPSERT id score` calls the first method, and `GET` calls the second one. Write `run_commands(lines) -> list[str]`, which returns the titles of the `GET` lines. The function name is this bank's.

The guide's machine learning list describes the same task as a service design that is based on scores and avoids repeats. It adds no new rule.

The next variants were added for this bank and were not reported.

2. **Longer gap:** A title must not come back within the last `k` calls. Write `CooldownBillboardPicker(cooldown)`. With `A=10`, `B=9`, `C=8`, `D=7` and a cooldown of 2, six calls return A, B, C, A, B, C.
3. **Everyone gets a turn:** Under the base rules, the third-best title is not shown while the scores stay fixed. The candidate's summary speaks of a descending order with a rotation rule, so an interviewer could mean full rounds. Write `RoundBillboardPicker()`. With `A=10`, `B=9`, `C=8`, seven calls return A, B, C, A, B, C, A.
4. **Mostly reads:** `getTopTitle` is called far more often than `upsertTitleScore`. Write `ReadHeavyBillboardPicker()`, which returns the same titles as the base class and makes the read as cheap as you can.

## Follow-ups

The source lists no follow-ups. These were written for this bank.

1. What does each method cost, and can both be faster?
2. A title loses its license and has to disappear. Add `removeTitle(title_id) -> bool` to `BillboardPicker`.
3. Many threads call the service for the same user. What can go wrong, and how do you fix it?
4. The service has to serve hundreds of millions of users. Where does the state live?
5. A client times out and calls `getTopTitle` again. The user never saw the first title. What should happen?
6. How would you test this class during the interview?

## Assumptions

- **No titles:** The written rules do not cover a `getTopTitle` call with no titles. The page's sample code raises an error, so this bank raises `ValueError`. That call does not count as a showing.
- **Equal scores:** The smaller `title_id` in Python string order wins. This rule gives A, B, A for the fifth source example.
- **What counts as in a row:** Only `getTopTitle` calls count. An upsert between two of them changes nothing, so the title of the previous call stays blocked even when its score rises.
- **Meaning of the rotation:** The base problem blocks one title for one call. The fourth source example (A, B, A, B, A) supports this reading. Full rounds are Variant 3.
- **Bad input:** A title that is not a string or is blank raises `ValueError`. So does a score that is NaN, infinite, a bool or not a number. A refused call changes nothing.
- **Zero:** `0.0` and `-0.0` are equal scores.
- **Removal:** A removed title is still remembered as the title of the previous call. If it is inserted again before the next call, the block still applies.
- **Text commands:** Words are split at whitespace, so an id has no spaces there. Blank lines are skipped. Any other malformed line raises `ValueError`. Scores use the ten ASCII digits, with an optional sign, decimal point and exponent.
- **Longer gap, all blocked:** When every stored title was shown in the last `k` calls, the one with the oldest latest showing comes back. A cooldown of 0 means no block at all.
- **Full rounds:** A new title joins the current round. A new score does not give a title a second turn in the round. The first title of a new round must differ from the previous title when another title exists. A blocked title keeps its turn for later in that round.
