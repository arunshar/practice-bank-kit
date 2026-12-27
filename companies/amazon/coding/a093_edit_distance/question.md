# a093: Edit Distance with a reversal follow-up

**Kind:** coding | **Topic:** dynamic programming on sequences, knapsack and intervals | **Roles:** SWE | **Level:** new graduate | **Round:** onsite coding, the coding half of one round in a four-round loop | **Reported:** Jul 2026 | **Mentions:** 1 | **Difficulty:** medium | **Frequency:** single report

**Source:** a reported Amazon interview (Jul 2026). A full question page was available. It names LeetCode 72 as the base problem. It shows no examples, limits or interface.

## Problem

You are given two strings, `word1` and `word2`. You may change `word1` with three operations:

- Insert one letter at any position.
- Delete one letter.
- Replace one letter by another letter.

Each operation counts as one step. Return the smallest number of steps that turns `word1` into `word2`.

The report says that the candidate had to write the full solution to this part in code and explain each of the three operations in it. The interface here is `edit_distance(word1, word2) -> int`.

**Round context (from the source):** The round also covered the resume, so keep the explanation short. The interviewer expected the base problem to go quickly and cleanly, and gave more weight to the discussion of the follow-up. A practice target is to write the base solution from a blank file in under ten minutes.

## Examples

The source shows no examples. All of these were chosen for this bank.

| `word1` | `word2` | Answer | One shortest way |
|---|---|---|---|
| `"horse"` | `"ros"` | 3 | Replace `h` by `r`, delete the second `r`, delete `e`. |
| `"intention"` | `"execution"` | 5 | Delete `t`, replace `i` by `e`, replace the first `n` by `x`, replace the next `n` by `c`, insert `u`. |
| `""` | `"abc"` | 3 | Insert all three letters. |
| `"ab"` | `"ba"` | 2 | Replace both letters. |
| `"same"` | `"same"` | 0 | Do nothing. |

## Constraints

The source gives no limits. This bank assumes the following:

- Each word has 0 to 500 letters in the base problem.
- Letters may be any characters, and uppercase and lowercase letters differ.
- The code should finish in well under a second at 500 letters per word.
- The rotation and swap variants are meant for short words of up to about 50 letters.

## Variants

Variants 1 and 2 are extra practice that this bank added. For variants 3 and 4, the source only advises practicing other whole-string operations such as swap or rotate. It does not define them, so their exact rules and examples are choices of this bank.

1. **Small memory:** Return the same number when one word is very long and the other is short. Write `edit_distance_small_memory(word1, word2) -> int`.
2. **Show the edits:** Return one shortest list of edits, and not only its length. Write `edit_script(word1, word2)`. The function returns a list of `(operation, index, letter)` tuples that you apply in list order. Each index refers to the word as it stands just before that edit. `("replace", index, letter)` puts the letter at the index, `("delete", index, "")` removes the letter there, and `("insert", index, letter)` puts the letter in front of the index, so an index equal to the current length appends it. The edits are listed from the right end of the word to the left end. Work from the right end and keep the last remaining letters when they are equal. Otherwise, among the choices that stay shortest, prefer replace, then delete, then insert. Raise `TypeError` when either argument is not a string.
3. **One rotation:** In place of the reversal from follow-up 1, you may rotate the whole current word once, at any moment. A rotation moves any number of letters from the front to the end and keeps their order. Write `edit_distance_with_rotation(word1, word2, rotation_cost=1) -> int`.
4. **One swap:** In place of the reversal, you may exchange the letters at any two positions of `word1` once, before the first edit. Write `edit_distance_with_swap(word1, word2, swap_cost=1) -> int`.

   | Function | `word1` | `word2` | Extra cost | Answer |
   |---|---|---|---|---|
   | rotation | `"abcde"` | `"cdeab"` | 1 | 1 |
   | rotation | `"abcde"` | `"cdeab"` | 9 | 4 |
   | swap | `"abcde"` | `"ebcda"` | 1 | 1 |
   | swap | `"abcde"` | `"ebcda"` | 9 | 2 |

## Follow-ups

1. **One reversal (from the source, discussion only, no code):** You may now also reverse the whole string, at most once. Explain how the formulation and the answer change. This bank adds a coded version, `edit_distance_with_reversal(word1, word2, reversal_cost=1) -> int`.

   | `word1` | `word2` | Reversal cost | Answer |
   |---|---|---|---|
   | `"abcd"` | `"dcba"` | 1 | 1 |
   | `"abcd"` | `"dcba"` | 9 | 4 |
   | `"abcde"` | `"edxba"` | 1 | 2 |
   | `"horse"` | `"ros"` | 1 | 3 |

   These examples were also chosen for this bank.

2. **Timing of the reversal (added here):** Does the answer change when the reversal may happen between two edits? Does it change when several reversals are allowed?
3. **Different costs (added here):** What changes when insert, delete and replace have different costs?
4. **Reversing one part (added here):** What changes when the reversal may cover any one contiguous part of the string?
5. **A small limit (added here):** The words are long, and you only need to know whether the distance is at most $k$. What would you do?

## Assumptions

- **Interface:** The functions take Python strings and return an `int`. A value that is not a string raises `TypeError`.
- **Letters:** One letter is one Python character (one code point). No alphabet is assumed, and comparison is case-sensitive.
- **Zero length:** Either word may be empty. The answer is then the length of the other word, and two empty words give 0.
- **Cost of the reversal:** The source does not state it. The default is 1, the same as any other step. The caller may pass any non-negative `int`, and 0 makes the reversal free. A negative cost raises `ValueError`. A value that is not an `int`, or that is a `bool`, raises `TypeError`.
- **Timing of the reversal:** The source does not state it. The reversal is optional, may be used at most once, and may happen before, between or after the edits.
- **Scope of the reversal:** It reverses the whole current string, as the source says.
- **Rotation:** It is optional, may be used at most once, and may happen before, between or after the edits. It may move any number of letters.
- **Swap:** It is optional, exchanges two positions of the original `word1`, and happens before the first edit. The two positions need not be neighbors.
- **One extra operation at a time:** Each variant allows only its own extra operation. The reversal, the rotation and the swap are never combined.
- **Cost of rotation and swap:** The rules for the reversal cost apply. The default is 1, 0 is allowed, a negative cost raises `ValueError`, and a non-`int` or a `bool` raises `TypeError`.
- **Ties in cost:** Only the number is returned, so it does not matter whether the best plan uses the reversal when both plans cost the same.
- **Ties in the edit list:** Work from the right end. Keep equal last letters. Otherwise prefer replace, then delete, then insert, among the choices that stay shortest.
