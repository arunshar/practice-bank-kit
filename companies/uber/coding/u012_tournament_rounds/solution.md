# u012: Solution

**Clarifying questions:**

1. Does a larger number mean a stronger player, or is rank 1 the best?
2. Who wins a tie, and can two players share a rank?
3. Do you want the starting list in the output, and do you want ranks or player indices?
4. Is the length a power of two in every input? If not, who gets the bye?
5. Do you only need survivors, or also the matches?

**Brute force:** After $k$ rounds, each survivor is the best player of one block of $2^k$ neighbors. We can therefore scan every block of the original list again for each round. Each of the $\log_2 n + 1$ output lines costs $O(n)$, so the total is $O(n \log n)$ time. The tests use this method as the independent check.

**Optimal approach:** Simulate the rounds and feed each round only the survivors of the last one. Walk the current list two at a time, keep the better player, and repeat until one remains. The key insight is that the list halves every time, so the work is $n + n/2 + n/4 + \dots + 1 = 2n - 1$, which is less than $2n$.

For Form 2, the list holds original indices, and the code looks up `ranks[index]` when two players meet. Two players can share a rank, so a rank does not identify a player.

**Why it is optimal:** Every player except the champion loses exactly one match, so there are exactly $n - 1$ matches. Form 2 must print all of them, and Form 1 must print $2n - 1$ numbers. The output alone needs $\Omega(n)$ time, and the simulation reaches that bound.

The source page says that printing costs $O(n \log n)$. That bound is true but loose, because the printed lines also halve in length. The total is $2n - 1$ numbers, so printing is $O(n)$ when each number has bounded length.

**Complexity:**

| Function | Time | Extra space |
| --- | --- | --- |
| `tournament_rounds`, `play_bracket` | $O(n)$ | $O(n)$ for the returned rounds |
| `seeding_order`, `balanced_seeding_order` | $O(n)$ | $O(n)$ |
| `group_rounds` with groups of $g$ and $a$ advancing | $O(n \log g)$ when $a \le g/2$ | $O(n)$ |

If we print each round at once, we only need the current list. We can even write the winners into the front of the same array, and then the extra space is $O(1)$ when we may change the input.

**Variants:**

- **Starting order for any $n$:** Work backward from the champion. Suppose that we know a good order for the $h = \lceil m/2 \rceil$ players who survive a round of $m$ players. Put those survivors at the even positions, and put the losers $h+1, \dots, m$ at the odd positions. Every pair then holds one rank that is at most $h$ and one that is above $h$, so exactly the ranks $1..h$ survive, in the order that we already know. By induction, all later rounds are right too. For odd $m$ there is one more survivor than losers, so the last survivor has no opponent and gets the bye.
- **A worked case:** For $n = 5$ the round sizes are 5, 3, 2, 1. The code grows `[1]`, `[1, 2]`, `[1, 3, 2]`, `[1, 5, 3, 4, 2]`.
- **Loop or recursion:** The source suggests recursion because an odd size can appear at a deeper level, as in $6 \to 3$. The code first lists the sizes $n, \lceil n/2 \rceil, \dots, 1$ and then grows the order through them in reverse. This handles odd sizes in a plain loop. Recursion is also safe, because its depth is only about $\log_2 n$.
- **Balanced order:** Any placement of the losers at the odd positions is valid. The source fills them from largest to smallest, and for $n = 8$ that gives `[1, 8, 4, 7, 2, 6, 3, 5]`. Its first round is 1-8, 4-7, 2-6, 3-5, which is not the LeetCode 544 pairing. To get 1-8, 4-5, 2-7, 3-6, give survivor $r$ the opponent $2h + 1 - r$. When $m$ is odd, rank 1 would meet the missing rank $m + 1$, so rank 1 gets the bye. The code keeps rank 1 at the end of the list at every level, because the bye falls there.
- **Groups of four:** Replace the comparison of two players with "the best two of this slice". `heapq.nlargest(2, group)` does this. The code selects positions, and then it sorts them so that survivors keep their list order. The list still halves for full groups. It stops at two players, and one more match would give a champion.
- **Another win rule:** Pass a function `first_wins(rank_a, rank_b)`. The bracket code does not change. The block shortcut in the brute force needs a transitive rule, but the simulation does not.

**Follow-ups:**

1. **How do you build the order for odd sizes?** Compute the sizes with a ceiling at each step, and grow the order from the champion outward. The invariant is that the next survivors are exactly the ranks $1..\lceil m/2 \rceil$. No order can remove weak players faster, because a round of $m$ players removes only $\lfloor m/2 \rfloor$ of them, and this order removes the weakest ones.
2. **What changes for groups of four?** Only the step that picks winners changes. I would write one function with `group_size` and `advance`, because group size 2 with one advancing is the original problem. I would ask how the last two players are ranked and what a short group does.
3. **How do you answer database queries on matches?** I would store one row per match with the tournament, round, match number, time, both players and the winner. A second table with one row per player and match makes "the latest matches of a player" one indexed range scan. The full schema and the queries are in u062.
4. **How many matches are played?** There are $n - 1$, because each match removes one player and only the champion stays. This also holds with byes, since a bye removes nobody.

**Pitfalls:**

- Do not assume that a larger number is stronger. Rank 1 is often the best in sports.
- Do not find the champion's index with `ranks.index(value)` during the simulation. Shared ranks make it unreliable, and it adds a scan.
- Do not compare with `>` when the first player should win a tie. The rule needs `>=`.
- Do not read `current[i + 1]` in an odd round. The last player has no partner.
- Do not test only even values of $n$ for the starting order. Sizes 5, 6 and 12 first become odd in rounds 1, 2 and 3.
- Do not remove losers from the list one by one, because each removal shifts the rest and the total becomes $O(n^2)$.

**How to say it in the interview:**

1. "I will first confirm that the larger number wins, what happens on a tie, and that the starting list is printed."
2. "I will simulate it. Each round walks the list in pairs and builds the list of winners."
3. "The list halves each round, so the total work is under $2n$. That matches the output size, so I cannot do better asymptotically."
4. "I will carry player indices so that I can report the matches. Let me trace 5, 1, 3, 7."
5. "For the reverse problem, I will build backward from the champion. Survivors go to the even positions, losers go to the odd positions, and an extra survivor gets the bye."
6. "I will test one player, a tie, and sizes 5 and 6, because 6 becomes odd only in the second round."
