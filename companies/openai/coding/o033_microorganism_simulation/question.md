# o033: Online assessment: microorganisms that eat smaller neighbors

**Kind:** coding (topic arrays, hashing and prefix sums). **Roles:** SWE (new grad). **Level:** new grad. **Round:** online assessment. **Reported month:** Oct 2026. **Mentions:** 1 linked discussion, and 1 in the trend count for Aug to Oct 2026. **Difficulty:** medium. **Source:** a reported OpenAI interview (Oct 2026).

The full question page was available. It gives the rules but no sample input, no sample output and no function signature.

## Problem

Microorganisms stand in a row. Each one has a family, which is a letter, and a size, which is an integer. They eat their neighbors in rounds until the row stops changing.

These rules hold in every round:

- An organism may eat the one directly to its left or right when that neighbor has a different family and is strictly smaller.
- If it could eat on both sides, it eats the left neighbor.
- The round is resolved from left to right. When one organism is a target from both sides, its left neighbor gets the meal.
- A meal adds the size of the eaten organism to the eater. The eaten organism leaves the row, and the gap closes.
- Within one round, an organism may eat or be eaten, but never both. The left-to-right order decides which of the two happens.
- An organism that has eaten does not act again until the next round.

The simulation ends when no organism can eat another. Return the largest organism as the text `"<family> <size>"`, with one space between the two parts.

Write these functions. The names and the input format were chosen for this bank:

- `largest_organism(organisms: list[tuple[str, int]]) -> str`
- `round_history(organisms) -> list[list[tuple[str, int]]]`, which returns the starting row and then the row after each round with a meal. It helps you check a trace by hand.

## Examples

The source gives no examples. All of these were made for this bank. `A4` means `("A", 4)`.

| # | Row, then the row after each round | Answer | What it shows |
|---|---|---|---|
| 1 | `A5 B3 C4`, `A8 C4`, `A12` | `"A 12"` | B is a target from both sides, and the left neighbor eats it. |
| 2 | `A1 B3 C5`, `B4 C5`, `C9` | `"C 9"` | B eats first, so C cannot eat B in the same round. |
| 3 | `A4 A1 B2 A1`, `A4 B3 A1`, `A7 A1` | `"A 7"` | B has two targets and eats only the left one. |
| 4 | `A1 A1 B2 A5`, `A1 B3 A5`, `B4 A5`, `A9` | `"A 9"` | A5 waits two rounds, because B eats before A5 acts. |
| 5 | `A2 B3 A4 B2`, `B5 A6`, `A11` | `"A 11"` | A4 finds that its left neighbor has already eaten, so it eats on the right. |
| 6 | `A3 A2 B2` (no round has a meal) | `"A 3"` | Equal sizes and members of one family leave each other alone. |

## Constraints

- The row holds at most 20 organisms.
- The tests guarantee that one organism is the unique largest at the end.

## Variants

The source reports no variants. These three were added for this bank.

1. **Named targets:** Each organism names one target at the start of the round, and it prefers the left one. If that target is no longer available when its turn comes, it eats nothing in that round. Write `largest_organism_fixed_targets(organisms)`. Example 5 then becomes `A2 B3 A4 B2`, `B5 A4 B2`, `B9 B2`, and the answer is `"B 9"`.
2. **Largest family:** The one-line statement quoted on the page asks for the largest family and its size, while the detailed rules ask for the largest organism. Write `largest_family(organisms)`, which adds up the sizes inside each family in the final row. For `C6 C2 A2 A2 A2 A2 A2`, nobody can eat, so `largest_organism` returns `"C 6"` and `largest_family` returns `"A 10"`.
3. **Long row:** The row may hold 200,000 organisms. Write `largest_organism_long_row(organisms)`, which returns the same text as `largest_organism`.

## Follow-ups

The source reports no follow-ups. These are likely questions, added for this bank.

1. Does it matter whether a round uses the sizes and neighbors from its start or the updated ones?
2. How do you know that the simulation ends, and after how many rounds?
3. Can the final row hold more than one organism?
4. How would you test this when the assessment shows no sample cases?

## Assumptions

- **Input format:** The input is a list of `(family, size)` pairs from left to right. The source does not show the real format.
- **Sizes and neighbors inside a round:** Updated values are used, and neighbors are found again after each removal. The source gives the advice about neighbors. It does not say which sizes to use.
- **One meal per round:** An organism eats at most once per round.
- **Second choice:** If the left neighbor cannot be eaten, for example because it has already eaten, the organism may eat the right neighbor. Variant 1 covers the other reading.
- **Equal sizes:** Two organisms of equal size never eat each other.
- **Tie at the end:** The source rules this out. The code returns the leftmost of the largest organisms.
- **Tie in the family variant:** The code returns the family whose first member in the final row stands furthest left.
- **Family letters:** A family is exactly one letter, and upper and lower case are different families.
- **Invalid input:** An empty row, a family that is not one letter, or a size that is not a positive integer raises `ValueError`.
- **Row length:** The limit of 20 is not enforced.
- **Input safety:** The functions do not change the input list.
