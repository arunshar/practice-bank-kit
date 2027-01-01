# g118: Most coins collected by tokens that move three cells right on a line

**Clarifying questions:**

- Is there a limit on the number of moves? The source gives none, and it tells you to confirm this. Without a limit the problem is simple.
- Does a token collect a coin that it jumps over? No, only the landing cell counts.
- Can a token jump over another token? Yes. Only the landing cell must be free of tokens.
- May a token leave the board on the right? I say no, and the answer is the same either way.

**Brute force:** Treat each board string as a state and try every legal move from it. Keep the states that were already seen, and take the most coins over all reachable states. The number of states can grow exponentially with the length of the board, so this works only for short boards. The tests use it as the check.

**Optimal approach:** A move of 3 cells does not change `index % 3`. The board therefore splits into three separate lanes, and a token stays in its lane. Inside a lane, each move goes one place to the right.

A coin at index $i$ can be collected exactly when some token starts at an index $j < i$ with $j \bmod 3 = i \bmod 3$. Scan from left to right and keep one flag per lane that says whether a token was seen. Add 1 for each coin whose lane flag is set.

**Why it is correct:**

1. A coin without such a token can never be reached, because tokens only move right inside their lane.
2. Take a coin with at least one such token, and give it to the nearest one on its left. The lane cells between that token and the coin hold no tokens at the start. Each token needs to visit only the cells before the next token in its lane, so two tokens never meet. Every move is therefore legal, in any order, and every such coin is collected.

**Why it is optimal:** Take a board of $n \ge 3$ cells that starts with `TTT`, where all other cells are empty. The answer is 0. If any one of the other cells becomes a coin, the answer becomes 1. A correct method must read all of them, so the worst case is $\Omega(n)$.

**Complexity:** Time is $O(n)$ for $n$ cells. Extra space is $O(1)$ for three flags.

**Variants:**

1. **Limited moves:** Each token owns the stretch of its lane up to the next token. In any legal game, a token that lands on a cell of a stretch started at the owner's cell or further left in the lane. It has therefore landed on every earlier cell of the stretch too. So the visited cells of a stretch form a block from its left end, and each visited cell costs at least one move. The owner can visit that same block at exactly one move per cell.
   - *Choice per token:* A token whose coins are at distances $d_1 < d_2 < \dots$ can collect its first $k$ coins for $d_k$ moves. Choose one $k$ for each token so that the total is at most the limit.
   - *Method:* This is a knapsack with one choice per group. Let `best[b]` be the most coins with $b$ moves for the tokens seen so far, and update it from large $b$ to small $b$.
   - *Cost:* With $c$ coins and a limit of $B$ moves, time is $O(n + Bc)$ and space is $O(n + B)$. The code lowers $B$ to the moves that collect everything. This is at most $n$, so the time is at most $O(n^2)$.

**Follow-ups:**

1. **Any step size:** Use `step` lanes in place of 3. Time is still $O(n)$. Space is $O(\min(\text{step}, n))$, because lanes past the end of the board are empty.
2. **The moves:** Move each token as far as the last coin of its own stretch. By the argument in variant 1, each lane cell up to that coin must be visited by some token, so no shorter list collects as many coins. Time is $O(n)$, because the stretches do not overlap.
3. **Stuck tokens:** No coin is lost. A coin to the right of the front token belongs to the front token, and the stuck token only needs the coins before it. The rule about occupied cells never changes the answer here. It would matter if a token had to end on a given cell.
4. **Moves in both directions:** A token can now reach coins on its left as well. Every coin in a lane that holds at least one token can be collected, again by its nearest token. Count the coins in those lanes, which takes two passes.

**Pitfalls:**

- **Simulating the moves:** The rule about occupied cells suggests a game search, but the count needs only one scan.
- **Giving each token one coin:** One token can collect many coins. Example 1 has one token and two coins.
- **Counting coins before the token:** The flag must be set before a later coin is counted. Example 5 tests this.
- **Ignoring the remainder:** In example 4, both coins are to the right of the token, and neither is in its lane.
- **Taking the nearest coin first under a limit:** For `TT.....C.C..C` and 4 moves, the nearest coin costs 2 moves and leaves 2, which reach nothing. The other token collects two coins with the same 4 moves.

**How to say it in the interview:**

1. "First I want to confirm that there is no limit on the number of moves."
2. "A move of three keeps the index modulo three, so there are three independent lanes."
3. "A coin needs a token to its left in the same lane. That condition is also enough, because the nearest token can walk there through free cells."
4. "So I scan once with three flags and count the coins whose flag is set."
5. "This is linear time and constant space."
6. "I will test a token that is stuck behind another one, a coin before the token, coins that are all in one lane, and a board with no tokens."

**Time plan:** The code is short, so spend the saved time on your own tests. Only 2 basic cases run in the assessment, and a wrong reading of the rules can pass both.
