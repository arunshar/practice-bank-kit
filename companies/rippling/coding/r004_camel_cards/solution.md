# r004: Camel Cards hand comparison with extensible hand types

**Clarifying questions:**

1. Does a hand have four cards or five? The two versions have different rankings.
2. May I read the ranking back to you? I want to confirm that two pair is above three of a kind.
3. Does the string list the cards from first dealt to last dealt, so that the tie-break starts at the right end?
4. Is there any limit on copies of a label? `99999` is possible only without a small limit.
5. For lost cards, do we know which positions are missing, and how are they marked?
6. Could a future hand type depend on the position of the cards, such as a straight? This decides what a type receives as input.

**Brute force:** Write one long `if` chain that counts labels and compares every pair of types. For a completion, build all $9^m$ ways to fill $m$ missing cards and keep the strongest. This costs $O(9^m \cdot n)$ for a hand of $n$ cards, ignoring the number of types. For lost cards, compare every completion of one hand with every completion of the other, which costs $O(9^{m_1+m_2} \cdot n)$. With four cards missing from each hand, that is about 43 million pairs. A report says that brute-force completion plus a spoken discussion of a faster method was enough to advance.

**Optimal approach:** The solution rests on three ideas.

1. **One strength value:** Turn a hand into the pair (type strength, reversed string). Python compares the pair from left to right, so the type decides first and the newest card decides next. ASCII digits compare in the same way as their values. The comparison needs no branch for each type.
2. **Types as objects in a list:** A `HandType` only answers whether a hand matches. A `Ruleset` stores the types from strongest to weakest, and the first match gives the type. The built-in types differ only in their group sizes. Two pair in four cards has the sizes `(2, 2)`, and three of a kind has `(3, 1)`. One small class therefore covers all of them. A new type is one class and one place in the list.
3. **Fill the missing cards directly:** First find the strongest type that the known cards can still reach. A type is reachable when each known group fits inside its own target group, with the largest matched to the largest. Then settle the missing cards from right to left. Each one takes the highest label that keeps the type reachable. The weakest hand uses the weakest reachable type and the lowest labels.

For `best_hand("2334")`, the known groups have the sizes `(2, 1, 1)`. A full house has the sizes `(3, 2)`, which leaves no place for a third label. Two pair `(2, 2, 1)` is reachable. The labels 9 to 5 would create a fourth label, so 4 is the highest label that works, and the answer is `23344`.

The lost-card question needs no pairs at all. Hand 1 surely wins when its worst completion beats the best completion of hand 2. The rule for hand 2 is the mirror image.

**Why it is optimal:**

- **Comparison:** Changing any single card can change the result. For `2345` against `2345`, a change to any card breaks the tie. A correct method must read all $n$ cards of both hands in that case, so it needs $\Omega(n)$ time. The solution makes a constant number of passes for a fixed ranking.
- **Completion:** The strongest hand must have the strongest reachable type, because the type is compared first. Within that type, the newest missing card has more weight than all earlier ones together. Taking its highest workable label is therefore right, and the reachability check ensures that the rest can still be filled. The same argument with reversed directions gives the weakest hand.
- **Matching the largest to the largest:** Suppose that some valid pairing puts known sizes $a \ge b$ into targets $p \le q$. Then $b \le a \le p \le q$, so swapping the two targets also fits. Repeated swaps lead to the sorted pairing.
- **Lost cards:** The two hands are filled independently, so the worst case of one hand and the best case of the other can happen together. The test is exact for both wins. A tie needs identical strings, and an open position has nine possible labels, so a certain tie needs two complete hands.

**Complexity:** Let $T$ be the number of types and $m$ the number of missing cards.

| Operation | Time | Extra space |
|---|---|---|
| `evaluate` | $O(T \cdot n)$ as written, because each type counts again | $O(n)$ |
| `best_hand`, `worst_hand` with the listed types | $O((T + 9m) \cdot n)$ | $O(n)$ |
| `best_hand`, `worst_hand` with an added type | $O(9^m \cdot T \cdot n)$ | $O(n)$ |
| `evaluate_partial` | four completions and at most two comparisons | $O(n)$ |

Sorting the group sizes costs nothing extra in the model, because there are at most nine groups. The counts could be computed once and shared by all types. With four or five cards, the clearer code is the better choice. Five missing cards give $9^5 = 59049$ completions, so the slow path is still usable at that size. A nine-card hand with an added type and nine missing cards would be far too slow.

**Variants:**

- **Five cards:** `five_card_rules()` is a second list of types. The comparison code is shared.
- **Completing a hand:** `Ruleset` uses the direct method only when the types are exactly all the possible group-size splits. Both built-in lists satisfy this, with five splits for four cards and seven for five cards. Any added type switches the ruleset to full enumeration, because that type may use a rule that group sizes cannot describe.
- **Class sketch:** `HandType` has a `name` and `matches(cards)`. `Hand` has `cards` and `rules`, plus `hand_type()` and `compare(other)`. The ranking belongs to `Ruleset`, so the same type can have different places in different games.

**Follow-ups:**

1. **Lost cards:** Compute the worst and best completion of each hand. Return `HAND_1` when worst 1 beats best 2, and `HAND_2` when worst 2 beats best 1. Return `TIE` only for two complete identical hands. Everything else is `UNKNOWN`. If the positions of the lost cards are also unknown, I would list the possible position masks for each hand. I would then take the lowest worst and the highest best over those masks.
2. **New type:** Write a class with `matches`, and call `with_type(Straight(), above="one pair")`. A straight in this bank also has four different labels, so it would match high card too. The first match in the ranking wins, so put the more specific type above the general one.
3. **Speed:** Say the brute force first. Then explain that the type can be chosen before any card, and that the missing cards can be settled from the right. If a new type must also be fast, give it its own `reachable` check. The weakest hand needs extra care, because a weak type can overlap a stronger one.
4. **Limited deck:** Remove the known cards of both hands from the supply first. A label with no copies left is no longer a choice. The hands also stop being independent, because both draw from the same supply. The interval test then remains safe, because the real completions are a subset of the ones it considers. A definite win is still correct. It may return `UNKNOWN` when the deck does prove a result, so an exact answer must fill both hands jointly. A search can keep the copies left for each label and stop as soon as two different results appear.
5. **Working with AI:** I would write the ranking as a list in the code and read it aloud against the prompt. I would also write one test for each neighboring pair of types. The weaker hand in each test gets the higher cards, so only the ranking can explain the result. A swap of any two neighbors then fails a named test.

**Pitfalls:**

- The ranking from normal poker is wrong here, because two pair is above three of a kind.
- The well-known puzzle version uses five cards, face cards and a tie-break from the left. This version changes all three.
- Sorting a hand before the tie-break loses the dealt sequence.
- Filling every missing card with the most common label fails. `23` in the four-card game gives `2323`, because two pair beats `2333`.
- An interval test with "at least" in place of "beats" reports a win when a tie is still possible.
- `str.isdigit` accepts characters such as `²`, so the code checks the nine allowed labels.
- A type that overlaps a stronger type must not be used directly for the weakest hand. `123?` with a straight above one pair has the weakest completion `1235`, because `1234` is now a straight.

**How to say it in the interview:**

1. "I will confirm the hand size, the ranking and the direction of the tie-break. Two pair is above three of a kind, and the newest card is compared first."
2. "Each hand type is a small object with one question, and the ranking is a list. A new type does not touch the comparison."
3. "I turn a hand into a type strength and a reversed string, and I compare those two values. I will run your examples now."
4. "For the best and worst hand, I start by trying all completions, because it is short and easy to trust. Then I can choose the type first and settle the cards from the right."
5. "For lost cards, I compare the worst case of one hand with the best case of the other. A possible tie stays unknown."
6. "I test each neighboring pair of types, unsorted ties, and random hands against a brute force."
