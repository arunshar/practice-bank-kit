# u012: Single-elimination tournament rounds

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE, full-stack or frontend | level untagged | round phone screen, 60 min | reported May 2026 | mentions 2 | difficulty easy

**Source:** Two reported Uber interviews (May 2026). One full problem page and one candidate report with a reconstructed statement were available.

## Problem

You get a list of integers, where `ranks[i]` is the rank of player `i`. The number of players is a power of two.

The players meet in a single-elimination tournament. In each round, the players at positions 0 and 1 play, then those at 2 and 3, and so on. The stronger player of each pair stays, and the loser leaves. The survivors keep their order, close up the gaps, and are paired the same way in the next round. The rounds go on until one player is left.

**Form 1:** Show the starting list, and then the list of survivors after every round, one list per line.

- `tournament_rounds(ranks, higher_wins=True, allow_byes=False)` returns these lists.
- `format_rounds(rounds)` returns the printed text, with `", "` between ranks.

**Form 2:** Report the champion's original index and rank, and every match of every round.

- `play_bracket(ranks, first_wins=None)` returns `(winner_index, winner_rank, rounds)`. Each match is `(a, b, w)`, which means that player `a` met player `b` and player `w` won. All three are original indices.
- `solve_text(text)` reads `n` on the first line and the `n` ranks on the second line. It returns `winner_index winner_rank` on the first line. Each round then gives one line with its number of matches `m`, followed by `m` triples written as `(a,b,w)`.

## Examples

Example 1 comes from the source. A larger number is stronger.

```text
ranks = [1, 2, 3, 4, 5, 6, 7, 8]

1, 2, 3, 4, 5, 6, 7, 8
2, 4, 6, 8
4, 8
8
```

Example 2 has the data of the source. The source shows the rounds with labels, and the line layout below follows its output rules.

```text
input:
4
5 1 3 7

output:
3 7
2 (0,1,0) (2,3,3)
1 (0,3,3)
```

Example 3 is mine. With one player there is no match, so `ranks = [7]` prints only `7` in Form 1, and Form 2 gives `0 7`.

Example 4 is mine. With `higher_wins=False`, `[4, 2, 1, 3]` gives `[4, 2, 1, 3]`, `[2, 1]`, `[1]`.

## Constraints

- `1 <= n <= 2^17`, and `n` is a power of two. The size limit comes from Form 2.
- `0 <= ranks[i] <= 10^9` in Form 2. Form 1 only says that ranks are integers.

## Variants

1. **Generate the starting order (reported as the harder second part of the same screen):** Given any `n >= 1`, return an order of the ranks `1..n`, where rank 1 is the strongest. Weaker players must leave earlier and the strongest must last longest. `n` need not be a power of two, so odd rounds must work. Write `seeding_order(n)`. For example, `[1, 3, 2]` works for `n = 3`, because 3 loses to 1 while 2 has a bye (my example).
2. **Balanced order (my sharper version):** The source calls variant 1 a general form of LeetCode 544, where the strongest remaining player meets the weakest, the second strongest meets the second weakest, and so on. Write `balanced_seeding_order(n)` with that rule in every round. For `n = 8`, the matches are 1-8, 2-7, 3-6, 4-5, then 1-4, 2-3, then 1-2 (my example).
3. **Groups of four:** Each round splits the players into consecutive groups of four, and the best two of each group advance. Write `group_rounds(ranks, group_size=4, advance=2)`. For example, `[1, 2, 3, 4, 8, 7, 6, 5]` gives `[3, 4, 8, 7]` and then `[8, 7]` (my example).
4. **Another win rule:** The report calls the question open-ended, and the rule that decides a match may change. `play_bracket` therefore takes the rule as an argument.

## Follow-ups

1. How would you build the starting order for any `n`, including odd sizes that appear only in a later round?
2. What changes when groups of four play and two advance?
3. How would you answer database queries on the match records? The report says that the screen ended this way. The full question is u062 in this bank.
4. How many matches are played in total? The source discusses this count.

## Assumptions

- **Which number is stronger:** A larger number wins by default, as in both examples. The source warns that rank 1 may be the best, so `higher_wins=False` covers that case. The generated orders in variants 1 and 2 use rank 1 as the strongest, as the source states.
- **Ties:** The source text gives no tie rule. The player listed first wins a tie, which agrees with the code shown on the page. A tie does not change the output of Form 1.
- **Starting list:** It is part of the Form 1 output, because the example prints it.
- **Sizes:** An empty list, or a length that is not a power of two, raises `ValueError`. `allow_byes=True` lifts the power-of-two rule in Form 1.
- **Byes:** The source gives no rule for an odd round. The last player in the list advances without a match.
- **Valid starting order:** When `m` players remain, the next survivors must be exactly the ranks `1..ceil(m/2)`. Many orders can qualify, and the tests accept each of them.
- **Balanced order with odd `m`:** Rank 1 has the bye, and every other rank `r` meets rank `m + 2 - r`.
- **Groups:** Survivors keep their list order, and an earlier player wins a tie. The last group may be short, and a group of at most two players advances whole. The rounds stop when at most two players remain. The source does not say how one champion is then chosen.
- **Bad values:** A rank that is not an integer raises `ValueError`, and `True` or `False` does not count as an integer. Negative ranks are legal in the list functions, but the text form rejects them.
- **Bad settings:** `seeding_order` and `balanced_seeding_order` raise `ValueError` unless `n` is a positive integer, and `True` does not count as one. `group_rounds` raises `ValueError` unless `1 <= advance < group_size`.
- **Text form:** Any whitespace separates numbers, and only the ten ASCII digits are legal. A wrong count, a value outside the limits or empty input raises `ValueError`.
