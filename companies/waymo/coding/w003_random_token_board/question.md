# w003: Random board with four connected token regions

**Kind:** coding | **Topic:** shortest paths and grid search | **Roles:** SWE | **Level:** not stated | **Round:** onsite coding round 1, 60 minutes | **Reported:** Aug 2026 | **Mentions:** 2 (a floor chosen for this bank, while the Q4 2026 trend guide counts 1 from May to Oct 2026) | **Difficulty:** hard

**Source:** a reported Waymo interview (Aug 2026). One question page gives the detailed rules. One short onsite report describes the same task in three lines.

## Problem

You are writing the setup step of a board game. You receive two integers, `m` and `n`, and there are four kinds of token, labeled 1, 2, 3 and 4.

Return an `m` by `n` board that follows these rules:

1. Every cell holds exactly one token.
2. Each token fills exactly `m * n / 4` cells.
3. The cells of each token form one connected group. Two cells touch when one is directly above, below, left or right of the other.
4. The board is random. Repeated calls should give different boards when more than one board is possible.
5. Long and narrow boards must work as well as square ones.

The drill uses these functions:

- `random_board(rows, cols, rng, max_attempts)` returns a board for the base problem.
- `random_board_with_quotas(rows, cols, quotas, rng, max_attempts)` accepts any number of tokens with their own sizes.
- `random_board_free_sizes(rows, cols, token_count, rng)` handles the variant without fixed sizes.
- `is_valid_board(board, quotas)` checks a finished board.

Follow-up 2 adds two more functions and explains `max_attempts`. Leave that argument alone until then.

## Examples

The source shows no sample output. It only suggests a 4 by 4 board for stress tests. All the boards below are mine.

Example 1 is valid for a 4 by 4 board, where each token fills 4 cells:

```
1 1 2 2
1 1 2 2
3 3 4 4
3 3 4 4
```

Example 2 is also valid, although its regions wind around each other:

```
1 1 1 1
2 2 2 3
2 4 3 3
4 4 4 3
```

Example 3 is invalid. The three 1s and the 1 in the third row do not touch, and the 3 in the second row is also cut off:

```
1 1 2 2
1 3 2 2
3 1 4 4
3 3 4 4
```

Example 4 breaks the equal size rule, because token 1 fills 5 cells and token 2 fills 3. It is valid for the sizes `[5, 3, 4, 4]`:

```
1 1 1 2
1 1 2 2
3 3 4 4
3 3 4 4
```

Example 5 is the board with 1 row and 8 columns. Every valid board is four blocks of two equal tokens, such as `1 1 3 3 4 4 2 2`. There are 24 of them.

## Constraints

- `m * n` is divisible by 4. The source says to assume this and to confirm it with the interviewer.
- The source gives no limit on `m` or `n`.

## Variants

1. **Sizes are not fixed:** The onsite report asks for four connected groups on a random board, and it does not mention equal sizes. The question page lists this as the less common version. Ask about sizes before you write code.
2. **Rare shapes:** The onsite report adds that unusual boards, with a snake given as the example, should ideally be handled. The wording could mean a snake-shaped region or a long narrow board.

## Follow-ups

1. Show that the algorithm finishes with probability one.
2. Estimate how often an attempt must be repeated on a narrow board. Write `try_build_board(rows, cols, quotas, rng)`, which makes one random attempt and returns a board or `None`. Write `attempt_success_rate(rows, cols, quotas, trials, rng)`, which measures how often one attempt succeeds. `max_attempts` is the largest number of attempts that one call may make.
3. Extend the method to `k` tokens whose sizes may differ.

## Assumptions

- **Touching:** Only the four side neighbors count. A shared corner does not connect two cells, and the board does not wrap around at its edges.
- **Meaning of random:** Calls are independent, and every valid board should be possible. The boards do not need to be equally likely, because the source does not ask for a uniform distribution.
- **Repeated boards:** Two calls may return the same board by chance. The function does not remember earlier results.
- **Random source:** The caller may pass a `random.Random` object. The same seed and inputs give the same board. When none is passed, a new generator is created.
- **Illegal sizes:** A dimension that is not a positive integer raises `ValueError`. An area that is not divisible by 4 also raises `ValueError` in the base problem.
- **Quotas:** Each quota is a positive integer, and the quotas sum to `m * n`. Anything else raises `ValueError`, including a quota of zero.
- **Free sizes:** Every token fills at least one cell, so more tokens than cells raises `ValueError`. A `token_count` that is not a positive integer raises it too.
- **Attempt counts:** `max_attempts` must be an integer of zero or more, and `trials` must be a positive integer. Any other value raises `ValueError`.
- **Bool values:** A `bool` does not count as an integer in any argument, including the dimensions and the quotas.
- **Labels:** Tokens are numbered from 1. The checker returns `False` for a label of zero, a negative label, a label above `k` or a label that is not an integer. It also returns `False` for an empty board, for rows of different lengths, and for positive quotas that do not add up to the number of cells. It still raises `ValueError` for an empty list of quotas and for a quota that is not a positive integer.
- **Always an answer:** `random_board` must return a valid board for every legal size. It may not give up or run forever, even with `max_attempts = 0`.
- **Snake wording:** The solution covers both readings, so narrow boards work and winding regions are possible.
