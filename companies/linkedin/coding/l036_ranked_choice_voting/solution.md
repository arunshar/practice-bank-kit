# l036: solution

The source page shows one example, and this code returns its stated winner. The page leaves the tie rule open, so that rule comes from the Assumptions list in question.md. The base function is `instant_runoff`. It checks that the ballots are full, sorts the names and runs the same count as the short-ballot variant.

**Clarifying questions:**

- Is exactly 50% enough? We say no, so a winner needs strictly more than half.
- Does every voter rank every candidate? In the base problem, yes. If not, ask whether a ballot with no choice left stays in the total.
- Who leaves when several candidates tie for last place? The common options are alphabetical, first seen, or all tied together. We drop the name that sorts last, one per round.
- Can a candidate with no first choices still matter? Such a candidate is in the race with 0 votes and leaves early.
- What do we return when there are no usable votes? The base problem rejects an empty election. The variant returns `None`.
- If ballots run out before anyone has half of all of them, do we return the plurality leader?

**Brute force:** In each round, walk every ballot from its first choice to its first remaining candidate and count again. Let $V$ be the number of ballots, $C$ the number of candidates and $L$ the total length of all ballots. There are at most $C$ rounds and each may read all the ballots, so the time is $O(C \cdot L)$. With full rankings, $R$ rounds and $K = C$ names per ballot, this is the source page's $O(RVK)$ bound. This is a good first version to say out loud, and it is the reference in the tests.

**Optimal approach:** The key insight is that a removal changes only the ballots held by the candidate who leaves. Every other ballot already points at a remaining candidate, and that choice stays valid.

1. Keep one position per ballot, which marks the choice that counts now.
2. Keep a pile of ballot indices and a tally for each candidate in the race.
3. If a tally is more than half of the active ballots, return that candidate.
4. Otherwise remove the candidate with the fewest votes. For each ballot in that pile, move its position forward past candidates who have left, and add the ballot to the pile of the choice it reaches. If the ballot runs out, take it out of the active total.
5. Repeat from step 3.

A position never moves backward, because a candidate who has left does not return. All position moves together therefore cost at most $L$.

The code also drops every candidate with 0 votes at once, after the first count. Nobody holds those empty piles, so no tally and no majority changes, and the winner stays the same. No remaining tally can fall later, so nobody reaches 0 after that. At most $m = \min(C, V)$ candidates remain, and each later scan for the largest and smallest tally looks at no more than $m$ names.

The loop ends. If some ballot is active and nobody has a majority, at least two candidates hold votes, so a removal leaves at least one active ballot. The number of candidates falls each round, and a last candidate holds every active ballot and wins.

**Why it is optimal:** Suppose every ballot ranks all candidates, so $L = CV$. The count takes $O(CV)$ time, because $m^2 \le CV$. The function `instant_runoff` also sorts the $C$ names once for its tie rule, which adds $O(C \log C)$. That term matters only when $V$ is smaller than $\log C$. Here is an argument that a correct algorithm must read $\Omega(CV)$ entries in the worst case.

- Take candidates X, Y and Z plus $k$ others. Let $2f$ ballots start with X, $2f$ start with Y, and $2f - 1$ start with Z.
- The $k$ others have no votes and leave first. Z then has the fewest votes and leaves. Each Z ballot moves to X or Y, whichever it ranks higher.
- The final total is $6f - 1$, which is odd. X wins exactly when at least $f$ of the Z ballots prefer X, and otherwise Y wins. To be sure of the winner, an algorithm must know the order of X and Y on at least $f$ of the Z ballots.
- An adversary can answer each read on a Z ballot with one of the $k$ others until only two places are unread. X and Y sit in those two places, so their order stays open until $k + 1$ entries have been read.
- This forces at least $f(k + 1)$ reads. With $V = 6f - 1$ and $C = k + 3$, that is $\Omega(CV)$.

**Complexity:** The time of the count is $O(C + V + L + m^2)$ expected with $m = \min(C, V)$, and the expected part comes from hash tables. `instant_runoff` adds $O(C \log C)$ for the name sort. The space is $O(C + V)$ beyond the input. With very short ballots the $m^2$ term can be the largest one. A heap of tallies removes it. Tallies only grow, so when a popped entry is out of date, push it back with its current tally. For the same reason, one running maximum replaces the scan for the leader. The time is then $O(C + V + L \log C)$, but the scan is shorter and easier to get right.

The source page states $O((V + R^2) K)$ for the pile method, with $R$ rounds. That is a valid upper bound for full rankings. It is looser than it needs to be, because positions cost at most $VK$ in total and the tally scans cost at most $RC = RK$.

**Variants:**

1. **Short ballots (`instant_runoff_winner`):** This is the count described above. The total is the number of active ballots. For the "first seen" tie rule, pass the names in the order they are first seen.
2. **Show the count (`instant_runoff_rounds`):** Copy the tallies before each decision. Candidates with 0 votes must leave one at a time here, because each removal is its own round. The output can hold about $C^2 / 2$ tallies, so the time is $O(L + V + C^2)$.
3. **Half of all ballots (`winner_by_all_ballots`):** The total stays at the number of submitted ballots. Ballots that ran out can now block everyone, so the loop needs an exit when one candidate is left. If this variant elects someone, variant 1 elects the same person. The source suggests returning the plurality leader instead of `None`. If that means the last candidate standing, it is exactly the variant 1 winner. A variant 1 winner holds more votes than all others together, and later rounds cannot reverse that. The random tests check this.
4. **Drop all tied (`winners_with_joint_elimination`):** Take all tied candidates out of the race first, and only then move their ballots. If they were moved one name at a time, a ballot could go to a candidate who is also leaving. When everyone in the race is tied, return them all. This rule can elect a different person from variant 1, as the example in question.md shows.
5. **Grouped ballots (`weighted_instant_runoff_winner`):** Each distinct ranking carries a count, and a transfer moves the whole count. The work depends on the number of distinct rankings and not on the number of voters.
6. **At least half (`winner_with_at_least_half`):** Only the winning test changes, to $2 \cdot votes \ge total$. Two candidates can now pass it at once, so the first listed wins. This can change the winner, because the count stops earlier.

**Follow-ups:**

1. **Invariant:** After each removal, every active ballot sits in exactly one pile, the pile of its highest choice still in the race. The tallies add up to the active total. No position ever moves back.
2. **Whiteboard and language mismatch:** Draw one row per ballot with an arrow under the current choice, and one box per candidate that lists ballot numbers. Say that a removal empties one box and moves only those arrows to the right. Then write pseudocode with plain lists and maps, and name any language feature before using it.
3. **Too many ballots for one machine:** First group identical rankings on each machine and add up the counts. If few distinct rankings remain, send the groups to one machine and run variant 5. Otherwise keep the ballots where they are. In each round a coordinator sends out who left, each machine moves its own ballots, and it returns the change in its tallies. Each reply holds at most $C$ numbers. Dropping candidates with 0 votes together saves rounds. The coordinator must match replies to a round number so that a retry is not added twice.
4. **Live results:** The first-round tallies are easy to update for each new ballot. Later rounds are not, because one ballot can change who leaves first and so change everything after it. Keep the grouped counts up to date and rerun the count every few seconds. If a round-one leader already has more than half, no rerun is needed. Label the result as provisional.
5. **Fair ties:** Use a rule that is published before the vote. One common choice compares the tied candidates in earlier rounds and removes the one who had fewer votes there. If they are still tied, draw lots, and record the draw or the random seed so that a rerun gives the same result. In code this is a function passed in to choose among the tied names.
6. **Several seats:** This is the single transferable vote. A candidate is elected at a quota, commonly $\lfloor V / (S + 1) \rfloor + 1$ for $S$ seats. Votes above the quota also move on, often as fractions of a ballot. The piles and positions stay, but ballots need fractional weights, and exact fractions avoid rounding disputes. The exact transfer rule differs between places, so ask for it.
7. **Audit:** Publish the output of variant 2. Check that the active and set-aside ballots add up to the submitted ballots in each round, and that no tally falls for a candidate who stays. Then compare with an independent program that recounts from scratch, which is what the tests do. Paper ballots need a sample check by hand as well, because software cannot detect a wrong scan of its input.

**Pitfalls:**

- Writing `>=` for the winning line elects someone with exactly half. Compare $2 \cdot votes > total$ in integers and avoid division.
- A ballot's next choice may already have left. The move must skip until it finds someone in the race.
- Candidates with 0 votes are missing if the tally is built only from first choices. The round record is then wrong.
- The total must fall when a ballot runs out. If it does not, the last candidate may never pass the line, and the loop then needs its own exit.
- `min` returns the first minimum it meets, so walk the list backward to remove the latest listed name.
- A plain string such as `"AB"` behaves like a list of one-letter names in Python, so the code rejects it.

**How to say it in the interview:**

1. "I want to confirm three rules first: strictly more than half, whether every ballot ranks everyone, and who leaves on a tie."
2. "The direct version recounts all ballots every round, which takes candidates times total ballot length."
3. "Removing one candidate affects only the ballots that candidate holds. So I keep a pile per candidate and a position per ballot."
4. "Positions only move forward, so all transfers together cost at most the total ballot length."
5. "I will write a place function that finds the next remaining choice, and use it for the first count and for every transfer."
6. "I will trace the five-ballot example by hand, where C leaves and B wins 3 to 2, and then check an exact split and a tie for last place."
