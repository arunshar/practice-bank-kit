# w068: Solution

**Clarifying questions:**

- Which piece is it, and may I write the code so that the piece can change later?
- How large is the board, and is it always a square board?
- Do you want the number of moves or the squares of the route?
- What should I return when the target cannot be reached?
- Are there other pieces or blocked squares? Does a blocked square stop a piece that slides?
- Is it fine if I define the input format and write my own tests?

**Brute force:** Try every sequence of one move, then every sequence of two moves, and so on. A knight has up to 8 moves per square, so an answer of $d$ moves can cost $O(8^d)$ time. The same squares come up again and again, and the method never stops when the target cannot be reached.

**Optimal approach:** Every square is a node, and every legal move is an edge with cost 1. Breadth-first search finds the fewest edges.

1. Store the source with 0 moves and put it in a queue.
2. Take the oldest square from the queue. Ask the move table of the piece which squares come next.
3. Store each new square with one more move, and add it to the queue.
4. Stop when the target has been stored. Return `-1` when the queue is empty and the target was not stored.

Squares leave the queue in order of their number of moves, so the first number that a square gets is its smallest one. The source suggests stopping when the target leaves the queue. Stopping when it is stored is also correct and saves some work.

The move table keeps the search free of chess rules. Each piece has a list of steps and a flag. The flag says whether the piece may repeat a step within one move. A knight and a king may not. A rook, a bishop and a queen may.

**Sliding pieces:** A rook can reach many squares in one move, so a plain loop over whole lines reads the same squares many times. The code stops a slide early. Suppose that the piece slides from a square with $m$ moves and meets a square that already has at most $m$ moves. That square covers the rest of the line in the same direction, with the same cost or a lower one, so the slide can end there. The code passes over squares with $m + 1$ moves, because their own slides come too late to help.

**Why it is optimal:** The answer is the smallest number because of the queue order. In terms of time, the work is constant per square. Consider one direction and one square with $D$ moves. Only slides from squares with $D - 1$ moves pass over it. Two such slides cannot both pass over it in the same direction, because the one from behind stops at the other source. With blocked squares I do not know a method that avoids reading most of the board in the worst case. On an empty board the formulas of variant 3 are faster for most pieces, but the search is easier to defend and it survives every change of the rules.

**Complexity:** Let $A = rows \cdot cols$ be the area of the board and $k$ the number of blocked entries.

| Function | Time | Extra space |
|---|---|---|
| `min_moves`, `shortest_route` | $O(A)$ expected | $O(A)$ |
| `min_moves_blocked` | $O(A + k)$ expected | $O(A + k)$ |
| `min_moves_unbounded` | $O(1)$ arithmetic steps | $O(1)$ |
| `min_knight_moves_by_search` | $O((a + 5)(b + 5))$ for differences $a$ and $b$ on the two axes | the same |

The constant is at most 8 directions per square, plus the checks where a slide ends. On random boards with about 20 percent blocked squares, I counted about 10.6 checks per reached square for a queen. The number stayed between 10.5 and 10.7 for sides of 100, 200 and 400.

**Variants:**

1. **Blocked squares:** Put the blocked squares in a set, and let one test decide whether a square is open. For a knight or a king this is the only change. For a sliding piece, the slide ends at the blocked square.
2. **Show the route:** Store the square from which each square was first reached. Follow these links from the target back to the source, and reverse the list.
3. **Endless board:** Use the differences $a \ge b \ge 0$ on the two axes, sorted by size.

   | Piece | Result for different squares |
   |---|---|
   | king | $a$ |
   | rook | 1 if $b = 0$, otherwise 2 |
   | bishop | 1 if $a = b$, `-1` if $a + b$ is odd, otherwise 2 |
   | queen | 1 if $b = 0$ or $a = b$, otherwise 2 |
   | knight | see below |

   For the knight, one move covers at most 2 squares on one axis and 3 squares in total. So at least $m = \max(\lceil a/2 \rceil, \lceil (a+b)/3 \rceil)$ moves are needed. Each move also changes the color of the square, so the number of moves is even exactly when $a + b$ is even. The answer is $m$ when this fits and $m + 1$ when it does not. There are two exceptions: $(1, 0)$ takes 3 moves and $(2, 2)$ takes 4. The source says that a formula exists from a distance of 5. With the two exceptions, this one holds everywhere.

4. **Endless board without a formula:** Search inside a box that holds both squares and 2 extra rows and columns on every side. A shortest route always fits in this box, as shown next.

**Why the box and the formula are right:** The claim is about any board with at least 5 rows and 5 columns. The formula is exact on it, except when one square is a corner and the other is its diagonal neighbor. The lower bound above holds on every board, so I only need routes that reach it.

- *Far squares, $a \ge 5$:* Jump 2 squares toward the target on the longer axis. Jump 1 square toward it on the other axis, or to any side with room when $b = 0$. The knight stays on the board, and the formula drops by exactly 1. To see the drop, note that the parity of $a + b$ changes. The value $m$ also drops by 1 in each of the three cases $a > b \ge 1$, $a = b$ and $b = 0$. The longer difference stays at 3 or more, so the exceptions do not appear.
- *Near squares, $a \le 4$:* Both squares lie in some 5 by 5 part of the board. I checked all pairs of the 5 by 5 board with a program.
- *Diagonal neighbors:* The two routes with two jumps leave the board only when one of the squares is a corner.

The box has at least 5 rows and 5 columns, and neither square is in its corner. So the search in the box gives the value of the endless board. I also compared the search and the formula for all pairs on all boards from 5 by 5 to 10 by 10. They differed only in the case of the corner.

**Follow-ups:**

1. *Depth first.* A deep search finds some route, and nothing makes the first route short. To be sure, it would have to try all routes, and their number can grow exponentially. Stored visits alone do not repair it, because the first visit may come along a long route.
2. *Stopping without edges.* A knight can reach every square, so the target has some finite number of moves $d$. Only finitely many squares lie within $d$ moves, and the search reaches the target before it goes beyond them. A bishop on the wrong color would never stop, so I check the color first. The box of variant 4 makes the limit visible in the code.
3. *Another piece.* I add one line to the move table. A pawn would need more, because its moves depend on its color and on captures.
4. *Speed of sliding pieces.* With the early stop the time is $O(A)$, as shown above. Without it, one square can cost $O(rows + cols)$, so the total can reach $O(A (rows + cols))$.
5. *Endless board with blocked squares.* The target or the source may be closed in, and then a search from the other side never stops. I search from both sides and take turns. With finitely many blocked squares, a closed-in side has only finitely many squares, so its search ends and proves that there is no route. This needs the fact that the squares far outside are all connected, which holds for a knight.
6. *Many queries.* On an empty board I use the formulas, with care for small boards and corners. With blocked squares I run one search per different source and store its table. Each table costs $O(A)$ time and space. Moves work in both directions, so I may group the queries by target too.
7. *Tests without an answer key.* I write a second, slow version that decides for two squares whether one move connects them. Then I grow the reached set one move at a time. I compare the two versions on all targets of many small random boards. I also check that every returned route uses legal moves and has the right length.

**Preparation notes from the source:**

- Write the search from an empty file a few times, with the visited set, the count of moves and the stop at the target.
- Practice `main`, the input parser and one fixed test as well. The source says that small language slips cost time here, such as a wrong `static` on a Java class.
- Know a generator for knight moves and a bounds check by heart.

**Pitfalls:**

- Marking a square only when it leaves the queue lets it enter many times.
- Forgetting the case where the source equals the target gives a wrong answer in versions that test only new squares.
- Letting a rook pass through a blocked square is easy to miss, because the same code is right for a knight.
- Ending a slide at the first visited square is wrong. A square with $m + 1$ moves does not cover the rest of the line with $m + 1$ moves.
- Using the endless formula on a real board gives 2 for a corner and its diagonal neighbor, and the right answer is 4.
- Python accepts negative indexes, so a square off the board can pass without an error.
- Float division is not exact near $10^{18}$, so the ceilings need integer arithmetic.

**How to say it in the interview:**

1. "You let me choose the format. I take the board size, two squares and the piece, and I return the number of moves or minus one."
2. "Squares are nodes and moves are edges of cost one, so I use breadth-first search."
3. "I keep the moves of the piece in a table. Changing a knight to a king changes one line."
4. "My first test is the corner of an 8 by 8 board to its diagonal neighbor. The answer is 4, because the short routes leave the board."
5. "For blocked squares I add one condition. I want to confirm that a knight jumps over them and that a rook does not."
6. "On an endless board the search still stops, because the target is a finite number of moves away. I can also give a formula."
