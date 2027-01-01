# p116: Card and deck classes with a fair shuffle, draw and sorted view

**Clarifying questions:**

- Does `shuffle()` act on all 52 cards or only on the remaining ones? It acts on the remaining ones.
- What does `draw()` return on an empty deck? It returns the empty string.
- May `order()` reveal or change the draw order? It may do neither. It is a sorted copy.
- May I call a library shuffle? Ask, because the shuffle is the core of this task. I assume no.
- Does "equally likely" refer to whole orders? Yes. That is stronger than each card being equally likely in each position. A rotation by a random offset meets the weaker rule but reaches only 52 orders.

**Brute force:** Keep the cards in draw order with the top at index 0, and remove the first item on each draw. To shuffle, take a random card out of the list, append it to a new list, and repeat. Both are correct and fair. Removing from the front or the middle shifts the later cards, so a draw costs $O(r)$ and a shuffle costs $O(r^2)$ for $r$ remaining cards.

**Optimal approach:** Keep one list of `Card` objects with the **top of the deck at the end**. A draw is then a pop from the end, which shifts nothing. Shuffle the same list in place with the Fisher-Yates method:

1. Walk `last` from the final position down to position 1.
2. Pick an index uniformly from 0 to `last`, with both ends included.
3. Swap the two cards. Everything from `last` onward is now final.

`order()` sorts a copy by rank position and then suit position. It compares positions because the text `"10"` sorts before `"2"` and `"A"` sorts before `"K"`. `size()` is the length of the list.

The class split is small on purpose. `Card` is an immutable value that knows its text and its rank in the order. `Deck` owns the draw order and the random source.

**Why it is optimal:**

*Fairness:* With $r$ cards the loop makes $r \times (r-1) \times \dots \times 2 = r!$ equally likely choice sequences. Two different sequences give different orders, because the first step where they differ puts different cards into a position that never changes again. There are $r!$ orders, so each one comes from exactly one sequence.

*Cost:* `draw()` and `size()` take constant time. A uniformly random order leaves one card in its old place on average, so $r - 1$ cards move on average. A shuffle that writes the new order into the list therefore needs $\Omega(r)$ time on average, and Fisher-Yates meets that. Variant 1 avoids the bound because it does not write the order at shuffle time.

**Complexity:** Let $r \le 52$ be the number of remaining cards. I count one call to the random source as one step.

| Method | Time | Extra space |
|---|---|---|
| `Deck()` | 52 steps | 52 cards |
| `shuffle()` | $O(r)$, with $r - 1$ random numbers for $r \ge 1$ | $O(1)$ |
| `draw()` | $O(1)$ | $O(1)$ |
| `order()` | $O(r \log r)$ | $O(r)$ |
| `size()` | $O(1)$ | $O(1)$ |

`order()` could avoid the sort. It could walk the 52 cards in canonical order and keep those that are in a set of the remaining ones, which takes 52 steps. With at most 52 cards the sort is simpler, and the saving does not matter.

**Variants:**

1. **Cheap shuffle:** `shuffle()` only sets a flag. Each later `draw()` picks a random remaining card, swaps it to the end and pops it. The first draw has $r$ equally likely cards, the next has $r - 1$, and so on, so each full order has probability $1/r!$. Both methods take $O(1)$ time. A second `shuffle()` needs no work, because the undrawn cards are still in random order. The price is that no order exists yet. A new method that looks at the top card without drawing it would have to choose that card and keep it on top.
2. **Dealing:** Check the total first, so that a failed deal draws nothing. Then draw round by round. It takes $O(p \cdot (c + 1))$ time for $p$ players and $c$ cards each.
3. **Coin flips only:** Read $w = \lceil \log_2 n \rceil$ bits as a number. Keep it if it is below $n$, and otherwise start again. This is rejection sampling. Each attempt succeeds with probability above $1/2$, so fewer than 2 attempts are needed on average. For $n = 52$ it uses $6 \times 64/52 \approx 7.4$ bits on average. The loop has no fixed upper limit, but it ends with probability 1.

**Follow-ups:**

1. **Testing a random result:** I pass the random source into the constructor. First come the invariants, which are the same cards, the same size and an unchanged `order()`. Then I draw the deck down to five cards or fewer and walk every possible answer of the source. Each order must have probability exactly $1/r!$. A seeded chi-square check over all 52 positions is a smoke test, and it cannot prove fairness.
2. **Proof:** I use the counting argument above. The short form is that $r!$ equally likely choice sequences map one to one onto $r!$ orders.
3. **Swapping with any position:** It is biased. It makes $n^n$ equally likely sequences over $n!$ orders. For $n \ge 3$, the number $n - 1$ divides $n!$ but shares no factor with $n^n$. So $n!$ does not divide $n^n$, and the orders cannot all get the same count. For 3 cards there are 27 sequences and 6 orders.
4. **A random byte:** The remainder `byte % 52` is biased, because $256 = 4 \times 52 + 48$. The results 0 to 47 get 5 byte values each, and 48 to 51 get 4. I reject bytes of 208 or more, draw again, and then take the remainder.
5. **Real money:** I use the operating system's secure source, which is `secrets` in Python. An ordinary seeded generator can be predicted from its seed or from enough output. The seed also limits the orders. There are $52! \approx 8.07 \times 10^{67}$ orders, which needs about 226 bits, and a 64-bit seed reaches at most $2^{64}$ of them.
6. **Random keys and sorting:** It is fair when the keys are independent, uniform and all different. Ties bias the result under a stable sort, so I would redraw all keys on a tie. It costs $O(r \log r)$ time and $O(r)$ space. A comparator that answers at random is not a safe version of this idea.
7. **More packs or jokers:** I would pass the starting list of cards to the constructor. The pile and the shuffle work on positions, so repeated cards cause no problem. Sorting also keeps repeats, while the set-based `order()` would lose them. Jokers have no suit, so `Card` would need an explicit sort position.
8. **Two threads:** A shuffle and a draw can interleave and break the list, so one lock should cover each method. A caller that checks `size()` and then draws still has a race. The whole deal must run under the same lock.

**Pitfalls:**

- Sorting the card texts puts `"10C"` before `"2C"` and `"AC"` before `"JC"`.
- Sorting the pile itself in `order()` silently undoes the shuffle.
- Picking below `last` without including it forces every card to move, so most orders never appear.
- `randint(a, b)` includes `b`, and `randrange(a, b)` does not.
- With the top at the end of the list, the starting list must be built in reverse.

**How to say it in the interview:**

1. "I will have an immutable `Card` and a `Deck` that owns the order and the random source."
2. "The top of the deck is the end of the list, so a draw takes constant time."
3. "For the shuffle I fill positions from the back. Each position gets a random card among those not placed yet, including the one already there."
4. "That gives $r!$ equally likely choice sequences for $r!$ orders, so it is fair."
5. "`order()` sorts a copy by rank and suit position, so the draw order is untouched."
6. "I will test the fresh deck, the empty deck, a shuffle after some draws, and the exact distribution on a few cards."
7. If time remains, offer the version whose `shuffle()` takes constant time.
