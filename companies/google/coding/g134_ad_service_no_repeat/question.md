# g134: Ad service that never serves the same ad twice in a row

**Metadata:** kind coding, topic heaps, top-k, intervals and sweep line, roles SWE, level L3, round onsite coding (45 minutes), last asked November 2026 (8 Nov 2026), mentions 1, difficulty medium, frequency single report.

**Source:** a reported Google interview (Nov 2026). The page gives the two methods, the three rules and a list of points to clarify. It gives no worked example and no size limit. It names three situations to test: one ad, two ads with equal scores, and an insert between two reads.

## Problem

Build a small service that decides which ad to show next. Write the class `AdService()` with two methods.

- `InsertAd(content: str, score: int)` adds one ad with a starting score.
- `GetAd()` serves one ad and returns its content.

`GetAd` follows three rules.

1. **Highest score:** It serves the ad whose current score is the highest.
2. **No immediate repeat:** It never serves the same ad in two consecutive servings. When the best ad was the last one served, it serves the best of the other ads.
3. **Lower score after serving:** The score of the served ad goes down by 1.

`InsertAd` and `GetAd` calls can arrive in any order.

## Examples

The source gives no examples, so these are all mine. `GET` stands for `GetAd()`, and `None` means that no ad may be served.

| Calls | Results | Reason |
|---|---|---|
| `A=10`, `B=8`, then 5 times `GET` | A, B, A, B, A | A keeps the higher score, but B fills every second place. |
| `A=5`, `B=5`, then 3 times `GET` | A, B, A | A and B tie at the start, and the ad that was added first wins. |
| `A=3`, `B=3`, `C=2`, then 5 times `GET` | A, B, A, B, C | C wins once A and B have fallen to 1. |
| `A=10`, `B=9`, `GET`, `C=100`, `GET`, `GET` | A, C, A | C arrives between two reads. C is then blocked, and A wins the tie at 9. |
| `A=4`, `GET`, `GET`, `B=1`, `GET`, `GET` | A, None, B, A | The only ad may not repeat, so the second call serves nothing. |

## Constraints

The source states no limits. I use these:

- There are up to $10^5$ ads and up to $10^5$ calls of `GetAd`, in any order.
- Scores are integers. They may be zero or negative.

## Variants

The source raises the first two as points to clarify. The last two are mine, for practice.

1. **The only ad may repeat:** `AdService(repeat_only_ad=True)` serves the single ad again when no other ad exists.
2. **Ads run out at zero:** `AdService(remove_at_zero=True)` deletes an ad as soon as its score reaches 0. A score then equals the number of servings that are left. `InsertAd` raises `ValueError` for a score below 1 in this mode.
3. **One ad per content:** Write `KeyedAdService()`. Two ads with the same content are now the same ad, so a second `InsertAd` replaces the score. Add `RemoveAd(content) -> bool`, which returns whether the ad existed.
4. **A longer gap:** Write `GapAdService(gap)`. After an ad is served, at least `gap` other ads must be served before it comes back. With `A=10`, `B=9`, `C=8` and a gap of 2, four calls return A, B, C, A.

## Follow-ups

The source lists no follow-ups. These are mine, for practice.

1. What does each method cost? Can `GetAd` avoid the logarithmic factor?
2. Several threads call the service. What can go wrong?
3. One pool of ads serves many users, and the no-repeat rule applies to each user separately. What changes?
4. A client times out and calls `GetAd` again. What should happen to the score?
5. How would you test this class?

## Assumptions

- **Blocked with no other ad:** When the only ad is the last one served, `GetAd` returns `None`. This keeps the word "never" in rule 2. Ask first, because repeating the ad is also a sensible choice (variant 1).
- **A call that returns `None`:** It serves nothing, so it changes no score and does not lift the block.
- **No ads:** `GetAd` returns `None`.
- **Equal scores:** The ad that was added earlier wins. The source asks you to agree on a rule.
- **Identity:** In `AdService` and `GapAdService`, each `InsertAd` call adds a separate ad, even when the content matches an older one. Two such ads may be served one after the other.
- **Scores below zero:** Scores may become negative, and no ad is removed, except in variant 2.
- **Keyed ads:** In `KeyedAdService`, a new score does not lift the block on the last served content. Removing that ad and adding it again does not lift it either. A replaced score keeps the original place in ties, and an ad that is added again after a removal counts as new.
- **Gap of zero:** A `gap` of 0 means no block, and a gap of 1 is the base problem. When every ad is blocked, `GetAd` returns `None`. A `gap` that is not an integer of at least 0 raises `ValueError`.
- **Bad input:** Content that is not a string raises `ValueError`. So does a score that is not an integer, and `True` and `False` do not count as integers. A refused call changes nothing. The empty string is allowed as content.
