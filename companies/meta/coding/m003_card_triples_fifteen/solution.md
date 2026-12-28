# m003 solution: Card game: clear the deck with triples that sum to 15

**Clarifying questions:**

- Does the strategy know the order of the undealt cards, or only which cards remain? This is the most important question, because it decides whether Part 4 is planning or decision making under uncertainty.
- Does the game start with 16 cards or with 15?
- What happens on the last deal when only two cards are left? I deal both.
- Does the game end at the first table with no triple, even when the deck still holds cards?
- Which number is graded, the perfect-game rate or the average score? What is the time limit for the benchmark?
- Is the AI assistant allowed in Part 1? Reports say that the debugging part normally forbids it.

**Part 1, the bug:** The broken method checks the count and the sum, but it never checks that the cards lie on the table. It then removes nothing for a missing card, deals three more cards and still adds 15 points. The repair needs two checks. Every drawn card must be on the table, and the three cards must be different, or one 5 could be used three times. All checks run before any change, so a rejected draw leaves the game as it was.

**Brute force:** For Part 2, trying all triples of $n$ table cards takes $O(n^3)$ time. With $n = 16$ that is only 560 triples. For Part 4, a full search over every draw order and every possible deal is far too large. The first deal alone has $\binom{20}{3} = 1140$ possible outcomes, and six more deals follow.

**Optimal approach:**

1. **Naive strategy:** Walk over the pairs of cards and keep one earlier card for each value. For a pair with values $b$ and $c$, look up $15 - b - c$ among the earlier cards. This takes $O(n^2)$ time, and one card can never count twice, because the three positions are strictly increasing.
2. **Key insight for Part 4:** The order of the undealt cards is hidden, but the set of cards that remain in the game is known. In a perfect game, the cards left after each draw must split completely into triples of 15. So a draw that breaks this property has already lost the perfect game, whatever the deck does next.
3. **The rule:** For each legal draw, remove it and count the largest number of disjoint triples in all remaining cards, both on the table and undealt. Take the draw with the largest count. A draw is safe when that count uses every remaining card.
4. **The state:** Suits do not affect sums, so nine counts from 0 to 4 describe a set of cards. Only 13 value triples sum to 15. A memoized search over the counts computes the largest number of triples. The search stops as soon as it reaches the limit of one triple for every three cards.
5. **The bit trick:** Each count sits in 4 bits of one integer. A guard bit on top of each field shows in one subtraction whether the state holds the needed cards. A tuple of nine counts works too and is easier to write under time pressure.

**Why it is optimal:** The argument has three parts, and the last one is a measurement.

- **Safety is necessary:** The later draws of a perfect game split the remaining cards into triples. So every perfect game uses only safe draws, and the rule never prefers an unsafe draw to a safe one.
- **The end of the game is solved exactly:** When the deck is empty, the count covers only table cards. Taking the draw with the largest count then earns the highest score from that table. If the remaining cards still split completely at that point, the perfect game is certain.
- **Before that, the rule is a heuristic:** A safe draw can still lead to a table with no safe draw, because the needed cards may arrive too late. The rule breaks ties between safe draws by a fixed order, and I have no proof that this order is best.

The benchmark shows that little room is left. All numbers come from my own runs of `solution.py` with the seeds shown.

| Strategy | Table | Games | Seed | Perfect games | Average score |
|---|---|---|---|---|---|
| Naive | 16 | 10,000 | 2026 | 5,397 (53.97%) | 166.05 |
| Improved | 16 | 100,000 | 2026 | 99,998 (99.998%) | 179.9994 |
| Naive | 15 | 10,000 | 2026 | 5,399 (53.99%) | 166.07 |
| Improved | 15 | 100,000 | 2026 | 99,988 (99.988%) | 179.9925 |

The improved strategy missed 2 of the 100,000 games with 16 cards. In both games it scored 150, and the exact solver that knows the deal order also reached only 150. With 15 cards it missed 12 games, and the order-aware solver could have won 4 of them.

The naive rate depends on which triple the code finds first. In an earlier test on 2,000 decks, other tie rules gave 0%, 15% and 23% perfect games. One candidate reported a 99.97% win rate on 10,000 games in 40 seconds, and that figure is the candidate's own claim.

**Complexity:**

- **`find_triple`:** $O(n^2)$ time. The lookup holds at most nine values, and the list slices take $O(n)$ space. Counting the values gives $O(n)$ time with 13 fixed checks. Any correct method needs $\Omega(n)$ time on some inputs. In a larger deck with two 5s and many 1s on the table, a card that the method skipped could be the third 5.
- **`improved_strategy`:** Each call checks at most 13 draws. The memo is shared by all games and has at most $5^9 = 1{,}953{,}125$ states. It held 8,942 states after all the benchmark runs above. The 100,000 games took about 21 seconds on one thread, or about 0.2 ms per game.
- **`best_plan_known_order`:** The state is the table counts plus the deal position. Each state has at most 13 draws, and the depth is at most 12. The number of states can grow quickly without the early stop, but 1,000 full decks took less than half a second.
- **Recursion:** Each level removes three cards, so the depth is at most 12 for 36 cards. Python's limit of 1000 is not a risk.

**Variants:**

- **Table of 15 cards:** The same code runs with `table_size=15`. The deck then holds 21 undealt cards, so every deal has exactly three cards. This version is slightly harder, because the player sees one card less while the deck lasts.
- **Known deal order:** This version has no chance in it, so an exact search works. From a table and a deal position, try each legal draw and keep the best result. Memoize on that pair. Stop early when a draw reaches the number of triples that all remaining cards allow. The plan is rebuilt by following draws that keep the best value.

**Follow-ups:**

1. **Benchmark tests on more than 1,000 games:** I generate decks from a private random generator with a fixed seed, so every strategy plays the same decks. I start with 100 games while I edit, and then I run 2,000 as a test with a threshold. I also check short decks against a brute force, because a high win rate alone does not prove that the rules are right.
2. **Can any strategy guarantee a perfect game?** No strategy can. Suppose that the 16 starting cards are all the 1s, 2s, 3s and 4s. The largest possible sum is $4 + 4 + 4 = 12$, so the game ends at once with 0 points. The code counts 3,886 such dead starts among $\binom{36}{16} = 7{,}307{,}872{,}110$, which is about 1 in 1.9 million. With 15 cards there are 19,792 among 5,567,902,560, which is about 1 in 281,000. Knowing the deal order does not help with these starts.
3. **Why simulation is fair:** A uniform shuffle is exactly the random process of the real game. Each simulated game is an independent sample, so the share of perfect games is an unbiased estimate of the true rate. Its standard error is $\sqrt{p(1-p)/N}$. For $p = 0.54$ and $N = 100$ that is about 5 percentage points, so 100 games can only separate strategies that differ a lot.
4. **Comparing two nearly perfect strategies:** Play both on the same decks and look only at the decks where the results differ. This paired test removes the noise from easy decks. Zero failures in 1,000 games only shows with 95% confidence that the failure rate is below about 0.3%. So I need far more games, or a hard set made of decks that failed before.
5. **Distance from the best strategy:** The order-aware solver gives an upper bound on each deck, because a player with more information can copy any strategy. In the run with 16 cards, the improved strategy matched this bound on every deck that it failed. To close a remaining gap, I would search exactly over the last few deals, where few outcomes exist, or sample possible deal orders for each tied draw.
6. **A larger game:** With $V$ values and $C$ copies of each, the memo has at most $(C + 1)^V$ states, so this method stops working when $V$ grows. Splitting numbers into triples with a fixed sum is NP-hard in general (the 3-partition problem). For a large deck I would limit the search with a time budget and rank the draws by a heuristic, such as using the least flexible values first.

**Pitfalls:**

- The check for a table card must compare the whole card. A 1 of another suit is not the same card.
- Removing cards before all checks finish leaves a broken game after an error.
- The last deal has only two cards with a table of 16. Code that deals only when three cards remain loses the perfect game.
- Passing the undealt cards in deal order leaks the future to the strategy and makes the benchmark meaningless. Sort them first.
- Planning with the table alone ignores the known undealt cards. In the example 8, 5, 4, 3, 2, 1, 7, 9, 6 with a table of 6, both first draws look equal from the table, but only 3, 4, 8 leads to 45 points.
- A search over real cards treats the four suits as different and repeats the same work. Search over value counts.
- A new seed for each run hides whether a change helped. Keep the sample fixed.

**Reported round notes:**

- One interviewer spent most of the hour on Part 1. A suggested plan is about 10 minutes for Part 1, 10 for Part 2, 15 for Part 3 and 20 for Part 4.
- In an October 2026 onsite for a machine learning engineer, a 60% performance result was not enough to pass.
- After one rejected loop, the recruiter said that the candidate should do less by hand and use the AI more.
- A full benchmark can use much of the round. Work on a small fixed sample, and compare the same sample before and after each change.
- The source points to 3Sum (LeetCode 15) and 3Sum Closest as practice. Know both the two-pointer version and the hash-set version.
- The source suggests backtracking or dynamic programming over the remaining cards for Part 4. The memoized search above is that idea.

**How to say it in the interview:**

1. "I will first run the failing test. The method never checks that the drawn cards are on the table, so I will add that check and a check for repeated cards before any change."
2. "For the naive strategy I will look up the third value for each pair. That is $O(n^2)$ on 16 cards, and it gives us a baseline."
3. "Next I will build the simulator with a fixed seed. I will report the perfect rate on 100 games and keep the same decks for every later comparison."
4. "I know which cards remain, but I do not know their order. A perfect game needs all remaining cards to split into triples of 15, so I will prefer a draw that keeps this true. When no legal draw does, I still make the best legal draw."
5. "I will compress the cards to nine counts and memoize. If I use the assistant for this function, I will give it the state, the transition and the base case, and I will check its code against a brute force on short decks."
6. "No strategy can win every game, because a table with only 1s to 4s has no triple. I will finish with a run of more than 1,000 games and say how sure we can be of the rate."
