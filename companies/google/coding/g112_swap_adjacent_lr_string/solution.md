# g112: Swap Adjacent in LR String (LC 777)

Only the title was in the source, so this answers the standard form of the problem.

**Clarifying questions:**

- Do moves work in one direction only? In the standard form they do.
- Are the two strings the same length, and can they hold other letters?
- Do you want a yes or no, the number of moves, or the moves themselves?
- How long can the strings be?

**Brute force:** Run a breadth-first search from `start` over all strings that legal moves can reach. Stop when `result` appears. There are at most $3^n$ strings of length $n$. Each string needs $O(n^2)$ work to build its neighbors, so the bound is $O(n^2 \cdot 3^n)$ time and $O(n \cdot 3^n)$ space. It is useful only for tiny inputs, and the tests use it as a checker.

**Optimal approach:** Think of `L` and `R` as pieces on a board and of `X` as an empty cell. An `L` steps left into an empty cell, and an `R` steps right into an empty cell. No piece can jump over another piece.

This gives three needed conditions:

1. Removing every `X` from both strings leaves the same word.
2. The $k$-th piece, if it is an `L`, ends at an index no larger than where it began.
3. The $k$-th piece, if it is an `R`, ends at an index no smaller than where it began.

The key insight is that these three conditions are also enough. Walk both strings, pair the $k$-th pieces, and check each pair.

**Why the conditions are enough:** Suppose they hold and some piece is not yet home.

- Suppose some `L` is not home, and take the leftmost such `L`, at index $i$ with target $j < i$. Look at the piece before it, if there is one. If that piece is an `L`, it is already home, to the left of $j$. If it is an `R`, its current index is at most its target, which is left of $j$. In both cases cell $i-1$ is empty, so the `L` can step.
- Otherwise every `L` is home. Take the rightmost `R` that is not home, at index $i$ with target $j > i$. The piece after it, if there is one, is home, either as an `L` or as an `R` further right. Its index is therefore larger than $j$, so cell $i+1$ is empty.

Each step keeps the three conditions true and lowers the total distance by 1. The process therefore ends at `result`.

**Why it is optimal:** Any correct method must read $\Omega(n)$ letters in the worst case. Take `start` and `result` equal to $n$ copies of `X`, where the answer is `True`. Changing any single letter that a method did not read to `L` makes the answer `False`. The method would not notice, so it has to read every letter. The method above takes $O(n)$ time.

**Complexity:** The check takes $O(n)$ time and $O(1)$ extra space. The code reads the pieces of both strings lazily with two generators, so it stores no positions. These generators are the two indices that skip over `X`. The fewest-moves count uses the same space. The list of moves stores one entry for each piece and each move.

**Variants:**

- **Fewest moves:** The answer is $\sum_k |i_k - j_k|$, where $i_k$ and $j_k$ are the start and end indices of the $k$-th piece. One move shifts one piece by one cell, so no sequence can be shorter. The construction above reaches that number. It takes $O(n)$ time.
- **Show the moves:** Slide every `L` home from left to right. Then slide every `R` home from right to left. The argument above shows that each path is free. It takes $O(n + M)$ time for $M$ moves.

**Follow-ups:**

1. **Why are the conditions enough?** Give the argument under "Why the conditions are enough". Name the leftmost unfinished `L` first, because that choice makes the blocked cases easy to rule out.
2. **Moves that can be undone:** Every piece can then walk both ways through empty cells, but it still cannot pass another piece. The answer is `True` exactly when the lengths match and the two words without `X` are equal. The index rules disappear.
3. **Streams:** Read forward in each stream to its next `L` or `R`, and count how many letters each stream has used. Compare the two letters and apply the index rule to the two counts. This needs $O(\log n)$ bits for the counters, and nothing else is stored from the past.
4. **Length of the move list:** Let $p$ be the number of pieces. Each piece travels at most $n - p$ cells, because it only crosses cells that the pieces leave empty. The total is at most $p(n-p) \le \lfloor n^2/4 \rfloor$. For even $n$, turning $n/2$ copies of `R` then $n/2$ copies of `X` into the reverse order reaches that bound. For $n = 10^4$ it is $2.5 \times 10^7$ moves, so a generator is a better return type than a list.

**Pitfalls:**

- Comparing only the words without `X` accepts `LX` to `XL`, which is illegal.
- Swapping the two index rules is easy. Test with `XL` to `LX` before you finish.
- Using a strict comparison rejects a piece that does not need to move.
- Stopping when one index reaches the end can miss an extra piece in the other string.
- Rebuilding the string after every move costs $O(n)$ each time and is not needed.

**How to say it in the interview:**

1. "I read `X` as an empty cell. `L` only walks left, `R` only walks right, and nobody jumps."
2. "So the order of the pieces can never change. That is my first check."
3. "Then I compare the positions of the $k$-th pieces. An `L` must not end further right, and an `R` must not end further left."
4. "These are also enough, because the leftmost unfinished `L` always has a free cell. The `R` case mirrors it."
5. "I use two indices, so the time is $O(n)$ and the extra space is $O(1)$."
6. "I will test `XL` to `LX`, `LX` to `XL`, `RL` to `LR`, and a case where one string has an extra piece."
