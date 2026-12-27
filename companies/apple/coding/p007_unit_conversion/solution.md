# p007: Solution

**Clarifying questions:**

- Does `[a, b, f]` mean 1 a = f b, or the reverse? The whole solution depends on this direction.
- Do all units form one tree, or can there be separate systems?
- What should I return for a unit that never appeared, and for that unit against itself?
- Can facts repeat, form cycles or contradict each other?
- Should answers be floats, exact fractions or values modulo a prime?
- Do all facts arrive before the queries?

**Brute force:** Store each fact in both directions, with weight $f$ from a to b and $1/f$ from b to a. For each query, search from the source and carry the running product until the target appears. Building costs $O(N)$ and each query costs $O(V + E)$, so the total is $O(N + Q(V + E))$. This is the approach that the source page suggests. With $N = Q = 10^4$ and one long chain, that is about $10^8$ steps, which is slow in Python. For Form 1, the brute force walks from unit 0 to each unit separately, and a chain makes that $O(n^2)$.

**Optimal approach:** The key idea is that one number per unit is enough. Pick a reference unit $R$ and let $amt[u]$ be the number of units of $u$ that equal one $R$. Then $amt[s]$ units of $s$ and $amt[t]$ units of $t$ are the same quantity, so 1 $s$ equals $amt[t] / amt[s]$ units of $t$.

- **Form 1:** The reference is unit 0. Set $amt[0] = 1$ and walk the tree. For a triple $(u, v, f)$, set $amt[v] = amt[u] \cdot f \bmod M$ with $M = 10^9 + 7$. The array is the answer.
- **Form 2:** Each separate system gets its own reference. Loop over all units and start a breadth-first search from each unit that has no label yet. The search writes a system number and an amount for every unit it reaches. A query compares the two system numbers and does one division.

The code uses an explicit stack or queue, because a chain can hold $10^5$ units and Python's default recursion limit is 1000.

**Why it is optimal:** Form 1 needs $\Omega(n)$ time. Suppose an algorithm skips the triple $(u, v, f)$. Replace $f$ with a different legal factor $f'$. Every factor is below the prime $M$, so $amt[u]$ is not 0 modulo $M$, and $f$ and $f'$ differ modulo $M$. Then $amt[v]$ changes while the algorithm still gives its old output, so it is wrong on one of the two inputs. Form 2 needs $\Omega(N + Q)$ time in the worst case. It must write $Q$ answers. On a single chain with a query from one end to the other, every factor changes the answer, so it must read all $N$ facts.

**Complexity:**

| Part | Time | Extra space |
|---|---|---|
| Form 1 table | $O(n)$ | $O(n)$ |
| Form 1 with ratio queries | $O(n + Q \log M)$ | $O(n)$ |
| Form 2 batch | $O(N + Q)$ expected with hash tables | $O(N)$ |
| Mixed facts and queries | $O(\alpha(V))$ amortized per operation, plus expected hash cost | $O(V)$ |

These counts treat the length of a unit name as constant.

**Variants:**

- **Several systems:** The outer loop over unlabeled units handles this. The system number stops a query from dividing amounts that belong to different references.
- **Ratio queries modulo a prime:** The answer is $amt[t] \cdot amt[s]^{-1} \bmod M$. Fermat's little theorem gives $a^{-1} \equiv a^{M-2}$ when $M$ is prime and $a$ is not 0 modulo $M$. The amounts satisfy this, because each one is a product of factors from 1 to $10^9$, and all of those are smaller than $M$. If there are many queries, compute the inverse once per unit and each query becomes $O(1)$.

**Follow-ups:**

1. **Mixed facts and queries:** I use a weighted union-find. Each unit stores a parent and the number of its own units in one parent unit. `find` returns the root and the product along the path, and it shortens the path as it goes. For the fact 1 a = f b with different roots, 1 $r_a$ equals $amt[a] \cdot f / amt[b]$ units of $r_b$, and that number labels the new link. `UnitConverter` implements this with union by size.
2. **Contradictions:** When both units already share a root, the new fact adds no information. I compare $f$ with the known ratio $amt[b] / amt[a]$ and reject the fact when the relative gap is more than $10^{-9}$. An exact comparison of floats would reject correct facts because of rounding.
3. **Offsets:** I replace each number with a pair $(p, q)$ that means $y = p x + q$. Following $(p_1, q_1)$ and then $(p_2, q_2)$ gives $(p_2 p_1, \; p_2 q_1 + q_2)$. The inverse of $(p, q)$ is $(1/p, -q/p)$. The search stays the same, because these maps also compose and invert. The interface must now convert a value, since a single multiplier no longer describes the answer.
4. **Very long chains:** An amount measured from a far reference can overflow to infinity or underflow to 0, although the asked ratio is small. For example, $10^4$ facts with factor 1000 give $10^{30000}$, and a query between two neighbors near the far end would then compute infinity over infinity. I store each amount as a mantissa and an integer exponent of two, using `math.frexp`, and I convert back only for the final answer. Sums of logarithms also avoid overflow, but large logarithms lose digits when they are subtracted.
5. **Exact answers:** I parse each factor as a `Fraction` from its text, so 1.8 becomes 9/5, and the algorithm stays the same. The cost grows, because numerators and denominators gain digits along a chain. If a value modulo a prime is acceptable, the integer variant keeps every number small.

**Pitfalls:**

- Swapping the ratio is the most common mistake. Check it on "km cm" before you run anything.
- `meter meter` must give -1 and `m m` must give 1, so check that the unit is known before you check that the names are equal.
- Do not insert units while answering queries. Reading `graph[name]` on a `defaultdict` creates the unit and makes an unknown unit look known.
- Negative labels index from the end of a Python list, so Form 1 checks every label.
- Python prints 0.00001 as `1e-05`, so the text output needs its own formatting.
- The Celsius factor in the source example is correct for temperature differences only. The expected output is right under the problem's own definition, and the code follows it.
- The September candidate ran out of time while fixing syntax errors, and the code never ran. Write small pieces and run the example early.

**How to say it in the interview:**

1. "I read a fact as 1 a = f b. I want to confirm that direction, and what you want for unknown units."
2. "Units are nodes and facts are edges with weight f one way and 1/f the other way. A simple solution searches the graph for each query."
3. "With ten thousand facts and ten thousand queries that can reach a hundred million steps. I can do one pass first and store, for each unit, how many of it equal one reference unit in its system."
4. "A query is then amount of target over amount of source, after I check that both units are in the same system. The total is linear in facts plus queries."
5. "I will code it with a queue to avoid deep recursion, and then run your example, including the unknown unit and the two separate systems."
6. "If facts arrive between queries, I would switch to a weighted union-find. If chains are long, I would guard the products against overflow."
