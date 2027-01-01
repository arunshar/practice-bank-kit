# m029: Letter order of an unknown alphabet

- **Kind:** coding
- **Topic:** graph traversal, topological order and union-find
- **Roles:** SWE, MLE, Infra Eng
- **Level:** not stated
- **Round:** phone screen or onsite coding, with a listed length of 40 minutes
- **Reported month:** Mar 2026 and Apr 2026
- **Mentions:** 2
- **Difficulty:** hard
- **Frequency:** low
- **Source:** a reported Meta interview (Mar 2026 and Apr 2026). The full question page was available. It cites the known problem LeetCode 269, and it gives the goal, three examples and one follow-up.

## Problem

A language uses familiar letters, but you do not know the order of its alphabet. You receive a list of words, and someone claims that the list is in dictionary order for that alphabet.

Dictionary order works as usual. Two words are compared at the first position where their letters differ. If one word is the beginning of the other, the shorter word comes first.

Write `letter_order(words)`. It returns a string that holds every letter in the words exactly once, in an order that makes the claim true. When several orders work, return any one of them. When no order works, return the empty string.

The goal, the free choice between valid orders and the empty string all come from the source. The function names in this file are mine.

## Examples

The first three examples come from the source. The others are mine.

| `words` | Result | Reason |
|---|---|---|
| `["wrt", "wrf", "er", "ett", "rftt"]` | `"wertf"` | Source example. Only one order fits. |
| `["z", "x", "z"]` | `""` | Source example. The letter z would have to come both before and after x. |
| `["abc", "ab"]` | `""` | Source example. A longer word comes before its own beginning. |
| `["ba", "bc", "ac"]` | `"bac"` | The list shows that a comes before c, and b comes before a. |
| `["kx", "kb", "xk", "xb"]` | `"kxb"` | Only one order fits. |
| `["za", "zb", "ca"]` | any order with a before b and z before c, such as `"zcab"` | Nothing links the two pairs. |
| `["dog"]` | any order of d, o and g | One word gives no information about order. |
| `["not", "note"]` | any order of n, o, t and e | The shorter word is correctly first. |
| `["note", "not"]` | `""` | A longer word comes before its own beginning. |
| `["m", "p", "m"]` | `""` | The letter m would have to come both before and after p. |

## Constraints

- The source assumes at most 26 different letters, and it gives no limit for the number of words.
- My own target is harder. The list may hold up to 20,000 words, and the number of different letters may reach several thousand, so do not assume a to z.
- The solution should handle these sizes within a few seconds. `all_letter_orders` is an exception, because its result can be far larger than its input.

## Variants

The first two variants come from the source. The other three are mine.

1. **All orders (the source calls this the common follow-up):** Write `all_letter_orders(words)`. It returns a list of every order that works, in ascending string order. For `["za", "zb", "ca"]` the result is `["abzc", "azbc", "azcb", "zabc", "zacb", "zcab"]`. A contradiction gives `[]`.
2. **A second method (the source says to be ready for this):** The interviewer may ask you to solve the base problem again in a different way. Write `letter_order_alternative(words)` with the same contract as `letter_order`.
3. **Smallest order:** Write `smallest_letter_order(words)`. When several orders work, return the one that comes first in ordinary string comparison. For `["za", "zb", "ca"]` the result is `"abzc"`. A contradiction still gives `""`.
4. **Exactly one order:** Write `has_unique_order(words)`. Return `True` when exactly one order works. The result is `True` for `["ba", "bc", "ac"]`. It is `False` for `["dog"]` and for `["m", "p", "m"]`.
5. **Check a known alphabet:** Write `is_sorted_by(words, order)`. The string `order` lists the alphabet from first to last. Return whether the list is in dictionary order for it. For `["ba", "bc", "ac"]` the result is `True` with `"bac"` and `False` with `"abc"`.

## Follow-ups

The first follow-up comes from the source. The others are mine.

1. Several orders may work. How would you return all of them, and how large can the result be? Variant 1 asks for the code.
2. Why does your method use all the information that the list contains?
3. The list contradicts itself. How would you show the user which words cause the problem?
4. The words arrive one at a time. How do you report the first word that makes the list contradictory?
5. The list is too large for one machine. How do you split the work?
6. The alphabet has 100,000 letters. What could break in your code?

## Assumptions

- **Letters:** A letter is one Python character (one code point). Upper and lower case are different letters. Digits and symbols are allowed.
- **Which letters to return:** The result holds only letters that appear in the words. The source confirms that a letter must appear in the result even when no comparison mentions it.
- **Several valid orders:** `letter_order` and `letter_order_alternative` may return any of them, so tests check validity.
- **Equal neighbors:** The same word twice in a row is allowed and gives no information.
- **Word that begins another word:** The shorter word must come first. The opposite order is a contradiction, even if every other pair is fine. One sentence on the source page states this rule the wrong way round, but the source example `["abc", "ab"]` agrees with the rule here.
- **Empty word:** An empty word is allowed. It begins every word, so it must come before every nonempty word.
- **No letters at all:** An empty list or a list of empty words returns `""`. This looks the same as a contradiction. `has_unique_order` returns `True` here, because the empty order is the only one. `all_letter_orders` returns `[""]` for the same reason.
- **Input types:** `words` must be a list or tuple of strings. Anything else raises `ValueError`, and this includes a single string.
- **Known alphabet:** `order` must be a string without repeated letters, and it must contain every letter in the words. Otherwise `is_sorted_by` raises `ValueError`. Extra letters in `order` are allowed.
