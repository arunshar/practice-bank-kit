# w070: Solution

**Clarifying questions:**

- Can `order` contain a character twice?
- Where should characters go that are not in `order`? Is any place fine, and must the result be the same on each run?
- Which characters can appear: only lowercase letters, or any Unicode text?
- Is one of the two strings much longer than the other? Is the same order used many times?

**Brute force:** For each character of `order`, go through all of `target` and collect the copies. Then collect the characters that are not in `order`. With $n$ characters in `target` and $m$ in `order`, this takes $O(nm)$ time. A shorter baseline sorts `target` with the position in `order` as the key. It takes $O(m + n \log n)$ time.

**Optimal approach:** Copies of one character are equal, so only their number matters. Count them and write them out in the right order.

1. Count each character of `target`.
2. Go through `order` from left to right. Write each character as often as it was counted, and remove it from the counts.
3. Go through `target` again and write each character that still has a count. These are the characters outside `order`.

Step 2 must remove the count. Otherwise step 3 writes the same characters a second time.

**Why it is optimal:** The result contains all $n$ characters, so every method needs at least $n$ steps to write it. In the worst case the order must be read too. Take the target `"xy"`. The method has to find `x` and `y` in `order`, and they can stand in the last two places that it looks at. As long as both places are unread, it cannot know which character comes first. So $\Omega(n + m)$ steps are needed in the worst case, and the counting method uses $O(n + m)$ expected time.

**Complexity:** Let $n$ be the length of `target`, $m$ the length of `order` and $d$ the number of different characters in `target`.

| Function | Time | Extra space |
|---|---|---|
| `reorder` | $O(n + m)$ expected | $O(n + m)$ |
| `FixedOrder(order)` | $O(m)$ expected, once | $O(m)$ |
| `FixedOrder.reorder` | $O(n + d \log d)$ expected | $O(n)$ |
| `longest_in_order` | $O(m + n \log (r + 1))$ expected, where $r$ is the result | $O(m + n)$ |
| `reorder_keep_others` | $O(n + m)$ expected | $O(n + m)$ |

The space for `reorder` includes the result. The map of positions, which the code builds to find repeated characters, takes $O(m)$. Without that check, the counts need only $O(d)$ extra space besides the result.

**Variants:**

1. **Long order, short targets:** Build the map from character to position once. For each target, count the characters, sort the different ones by their position and write them out. The order is not read again. The source suggests sorting all characters of `target` by position, with `len(order)` for unknown ones. Sorting only the different characters is a little faster when many repeat. For a single call this variant gains nothing in the worst case, because building the map already reads the whole order.
2. **Longest part that is already in order:** Keep a list `last`. Its entry at index $k$ is the smallest position at which an increasing subsequence of length $k + 1$ can end. For each new position, find its place in this sorted list with binary search. Replace the entry there, or add a new one at the end. The length of the list is the answer. For the strict version, the search takes the first entry that is at least as large. For the other version, it takes the first entry that is larger.
3. **Other characters do not move:** Take out the characters that are in `order`, arrange them with `reorder` and put them back into the same indexes from left to right.

**Follow-ups:**

1. *The slower method.* Sorting with the position as the key is shorter to write. Counting wins for one call, because it is linear. Sorting also works when each item carries more than its character, such as a record with a label. Python's sort keeps equal items in their original sequence, so it is a good choice there. With a fixed order and short targets, the order should be read only once, as in variant 1.
2. *Number of moves.* Let one move take a character out and insert it anywhere. The characters that never move keep their sequence, so they form a subsequence that already follows the order. The longest such subsequence is the result with `strict=False`. The fewest moves are therefore the number of characters in `order` minus this result. For `"bacab"` and `"cba"` that is $5 - 3 = 2$. The free characters need no move.
3. *Target that does not fit into memory.* I read it in parts and keep only the counts, which need $O(d)$ space. Then I write each character in the right number. The free characters come from their counts as well, because they may stand anywhere. Several machines can count separate parts, and the counts are added.
4. *Repeated character in the order.* The rule contradicts itself when `x` stands both before and after `y`. I raise an error. If the caller wants a rule, the first place of each character is the usual choice, and I would write that down.
5. *Many correct results.* I test two properties and not one exact string. The counts of all characters must be equal before and after. The positions of the characters from `order` must never go down. A random test checks both, and a few cases with only one valid result are compared exactly.

**Preparation notes from the source:**

- Practice the counting version until you can write it in less than 8 minutes.
- Know the sorted version as a baseline, and say why it is slower.
- Know how to turn the algorithm around when the order is long and the target is short.

**Pitfalls:**

- Forgetting to remove the written counts writes characters twice. The source names this as the common small bug.
- Going through the counts and not through `target` in the last step is fine, but then each free character must be written as often as it was counted.
- `order.index(char)` inside a sort key reads the order again for each character, so the time grows to $O(nm)$.
- A list with 26 places fails for upper case, digits and other scripts.
- Building the result with `+=` on a string can copy it many times. Collect pieces and join them once.
- In variant 2, the wrong side of the binary search changes the answer only when characters repeat, so a test needs repeated characters.

**How to say it in the interview:**

1. "May `order` repeat a character, and where do you want characters that it does not name?"
2. "Equal characters are interchangeable, so I only need their counts."
3. "I count the target and go through the order. I write each character as often as it occurs and remove it from the counts."
4. "What is left is not in the order, so I append it. The time is linear in both strings."
5. "Sorting by position also works, but it costs a logarithmic factor."
6. "My tests check the counts and the sequence, because more than one result can be right."
