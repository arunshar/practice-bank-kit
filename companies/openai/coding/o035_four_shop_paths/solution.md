# o035: Online assessment: count paths that visit four shop types, solution

Cache check: no matching question was found, so this answer was written from scratch.

**Clarifying questions:**

1. Does "length 4" mean four shops or four roads? The example shows four shops and three roads.
2. Do a path and its reverse count separately? They do, and the example lists both.
3. May the path pass through a second shop of a type it already has? It may not, because the path visits exactly one shop of each type.
4. Can the input hold a repeated road or a road from a shop to itself? The prompt rules out repeats. This code rejects both.

**Brute force:** Try every ordered choice of four shops. Check the four types and the three roads. This costs $O(n^4)$ time, and $50 \cdot 49 \cdot 48 \cdot 47 = 5{,}527{,}200$ choices still finish in seconds in Python. It is a good way to test a faster answer.

**The search that the source suggests:** Start a depth-first search at each shop, stop at depth 4, and never step onto a type already seen. The function `list_shop_paths` does this. It is short, it is easy to get right, and it is fast enough for the stated limits. Submit it if time is tight.

**Optimal approach:** The key insight is that a path of four shops $a, b, c, d$ has exactly one middle road, the road between $b$ and $c$. Fix that road. Shops $b$ and $c$ use two different types, so the two ends must use the other two types, $x$ and $y$. The two ends can then be chosen independently.

1. For each shop $s$ and type $t$, count the neighbours of $s$ that have type $t$. Call it $N(s, t)$.
2. For each road $(b, c)$ whose shops have different types, add $N(b, x) \cdot N(c, y) + N(b, y) \cdot N(c, x)$.
3. Double the total, because each path also exists in reverse.

The four shops have four different types, so they are four different shops. No visited set is needed.

In Example 1, road $[1, 2]$ joins types 0 and 3, so the ends need types 1 and 2. Shop 1 has one neighbour of type 1, and shop 2 has two neighbours of type 2, which gives 2 paths. Road $[1, 4]$ gives 1 path, and the other roads give 0. The total is $2 \cdot 3 = 6$.

**Why it is optimal:** A correct program must read the whole input in the worst case. Take $a \ge 2$ shops of each type and join every pair of shops with different types. Every road then lies on some valid path. If the program skips a road, that road could join two shops of the same type instead, and the count would be lower. The program could not tell the two inputs apart. The same argument covers shops with a type that goes unread: moving one shop to another type also lowers the count. The work on this family is therefore $\Omega(n + m)$, and the solution matches it.

**Complexity:** The time is $O(n + m)$ and the space is $O(n + m)$, for $n$ shops and $m$ roads. The number of types is the constant 4.

**Variants:** The source reports none. These are the practice variants from question.md.

- **List the paths:** `list_shop_paths` uses the depth-4 search. It visits neighbours in increasing order, so the paths come out sorted. The time is at least the number of paths returned, so the faster count does not help here.
- **Any number of types:** `count_paths_for_types` stores, for each last shop and each set of used types, the number of paths that end there. Each round adds one shop. With $k$ types there are at most $n \cdot 2^{k-1}$ states over all rounds, and the time is $O(2^k (n + m))$. The set of types is enough to remember, because a new type implies a new shop.
- **Shortest path:** `shortest_shop_path` keeps the middle-road idea and replaces counts with minimums. It stores the shortest road from each shop to each type, and then adds the best pair of ends to each middle road. A missing road gets a length above the sum of all roads, so every number stays an exact integer. The time is $O(n + m)$.

**Follow-ups:** The source reports none. These answer the practice questions.

1. **Work at the limits:** The first and last roads of a path, each with a direction, fix all four shops. There are $2 \cdot 250 = 500$ directed roads, so there are at most $500^2 = 250{,}000$ paths of four shops. The depth-4 search therefore does at most a few hundred thousand steps. The middle-road method does one small sum per road, so it handles 250 roads.
2. **Large graph:** The middle-road method still works, because it is linear. The search could explode around a shop with very many roads. The count can grow large, so C++ or Java would need a 64-bit integer.
3. **A path and its reverse count once:** Return the total before the doubling. The two directions of a path are never the same sequence, because the end shops have different types.
4. **One-way roads:** Keep two tables, one for roads into a shop and one for roads out of it. For a road $b \to c$, multiply incoming counts of $b$ with outgoing counts of $c$. Do not double the total. The input may then hold both $[a, b]$ and $[b, a]$.
5. **Extra shops without buying:** This is a different problem, because the shop that sells each item no longer has to be next on the road. For the shortest route, run a shortest-path search over pairs of (current shop, set of types bought). For counting, first agree on a rule that keeps the number of walks finite.

**Pitfalls:**

- Removing reversed paths gives 3 on Example 1. The correct answer is 6.
- Reading "length 4" as four roads makes the path hold five shops, and then no path is valid.
- A middle road has two ways to assign the end types. Adding only one of the two products misses paths.
- A road between two shops of the same type cannot be a middle road. Skip it.
- A negative shop index or type silently reads from the end of a Python list. Check the range first.
- The strict errors here are a choice of this bank. In a real assessment, follow the prompt and do not raise errors that it does not ask for.

**How to say it in the interview:** An online assessment has no interviewer, so use this track if the question comes up live.

1. "A valid path has four shops, one per type, and direction matters, so the example gives 6."
2. "A depth-4 search from every shop works. At 250 roads there are at most 250,000 such paths, so it is already fast."
3. "I can do better by fixing the middle road. The two ends must then have the two types that are left."
4. "I count neighbours by type for each shop, and I multiply the counts at the two ends for both assignments."
5. "I double the total for the reverse direction. The time is linear in shops plus roads."
6. "I will test the example, a graph with a missing type, a line, and random graphs against brute force."
