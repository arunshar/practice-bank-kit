# p109: solution

**Clarifying questions:**

- Does the walk end when the walker leaves the cube, or may the walker come back? This changes the answer, so I ask it first.
- Does a direction that leads outside keep its chance of 1/8? I assume that it does.
- Is the start always inside the cube, and can the step count be 0?
- Do you want a float, or an exact fraction?
- Is the size fixed at 8, or should I write it for any size?

**Brute force:** Follow every sequence of directions and count the ones that stay inside. There are $8^N$ sequences for $N$ steps. For $N = 19$ that is about $1.4 \times 10^{17}$, which is too many. The tests use this method for short walks.

**Optimal approach:** There are two good answers. The first one is the answer that the source expects. The second one is faster and shorter.

*Table over the cells:* Let `ways[cell]` be the number of direction sequences that end on a cell and never left the cube. It starts with 1 on the start cell. For each step, every cell passes its count to its 8 corner neighbors that lie inside the cube. After $N$ steps, add up all counts and divide by $8^N$. Sequences that leave the cube are never passed on, so they are lost for good. Two tables are enough, one for the current step and one for the next. At $N = 19$ this makes at most $19 \cdot 512 \cdot 8 = 77{,}824$ updates.

*One axis at a time:* The 8 directions are all the sign patterns $(\pm1, \pm1, \pm1)$, and they have equal chances. Choosing one of them is the same as tossing one fair coin for each axis. The three coins are independent. The walker stays inside the cube exactly when each coordinate stays in 0 to 7 at every step. So the answer is a product:

$$P(x, y, z, N) = S(x, N)\, S(y, N)\, S(z, N)$$

Here $S(p, N)$ is the chance that a walk on a line of 8 cells stays on the line for $N$ steps. I compute it with the same table idea on 8 cells. The three axes need at most $3 \cdot 19 \cdot 8 \cdot 2 = 912$ additions at $N = 19$.

Check `(3, 4, 3)` with 4 steps. From 3, only the sequence of four steps down leaves the line, so $S = 15/16$. From 4, only four steps up leave it, so $S = 15/16$ again. The answer is $(15/16)^3 = 3375/4096$.

**Why it is optimal:** I claim no lower bound. The cube has a fixed size, so both methods take time that is linear in $N$ when each addition counts as one operation. The product form has a much smaller constant, and for a side of $m$ cells it needs $O(Nm)$ additions where the full table needs $O(Nm^3)$. The full table is still the more general tool. It works when cells are blocked or when the axes do not move independently.

**Complexity:** Let $m$ be the side, which is 8 here. Every count is at most $8^N$. For $N = 19$ that is $2^{57}$, so each count fits in 64 bits.

| Function | Additions | Extra memory |
|---|---|---|
| `probability_inside` | $O(Nm)$ | $O(m)$ numbers |
| `probability_inside_box` | $O(N \sum m_i)$ for the sizes $m_i$ | $O(\max m_i)$ numbers |
| `probability_ends_inside` | $O(N)$ loop steps, and at most 4 binomial numbers per axis | a constant number of integers |
| `probability_inside_with_traps` | $O(t + Nm^3)$ for $t$ traps | $O(t + m^3)$ cells |

Python integers grow with $N$, so for very large $N$ each addition costs $O(N)$ bit operations.

**Variants:**

1. **Any box:** The argument does not depend on the number of axes or on equal sizes. Multiply one line count per axis and divide by $2^{Nd}$ for $d$ axes.
2. **The walker may come back:** Now only the last position matters. With $u$ steps up, a coordinate ends at $p + 2u - N$. Add the binomial numbers $\binom{N}{u}$ for the values of $u$ that end in 0 to 7. The axes are still independent, so multiply the three sums and divide by $8^N$.
3. **Traps:** A trap depends on all three coordinates at once, so the product form is no longer valid. I use the table over the cells and do not pass counts into a trap. Every step flips the parity of each coordinate. So at most $4^3 = 64$ cells hold a count at any time, and a dictionary stores only those.

**Follow-ups:**

1. **Memory:** A full table over steps and cells holds $(N + 1) \cdot 512$ numbers. Each step reads only the step before it, so two layers of 512 numbers are enough. The product form needs two rows of 8 numbers.
2. **Flat board first:** On a flat board there are 4 diagonal directions, the table has 64 cells and the divisor is $4^N$. The third dimension adds one more loop, doubles the directions to 8 and changes the divisor to $8^N$. Nothing else changes.
3. **Unequal chances:** If each axis still has its own independent coin, only the coin weights change and the product form stays valid. For general chances on the 8 directions the axes depend on each other. Then I use the table over the cells and multiply each passed value by the chance of its direction.
4. **Faces or all 26 neighbors:** A step through a face changes one coordinate and keeps the other two, so the axes are not independent. A uniform choice among 26 neighbors is not a product either, because the option of no movement on all axes is missing. The table over the cells handles both with a different list of moves.
5. **All 512 starts:** Compute $S(p, N)$ for the 8 positions. Each answer is a product of three of these values. Reversing the line gives $S(p, N) = S(7 - p, N)$, so only 4 values are different. That leaves at most 20 different answers for the whole cube.
6. **Many steps:** The chance shrinks by a nearly constant factor per step. For a line of 8 cells the factor tends to $\cos(\pi/9) \approx 0.940$, so for the cube it tends to about 0.830. I checked the line value numerically at 200 steps. For large $N$ the result is tiny, and a float finally becomes 0.
7. **Accuracy:** I count paths with whole numbers, and only the final division rounds. You could also store probabilities as floats and divide by 8 at each step. Each division is then exact in binary, because 8 is a power of two and the values are far from the smallest float. The sums can still round once they need more than 53 bits.

**Pitfalls:**

- Dividing by the number of legal moves changes the problem. The chance of each direction is 1/8 even at a wall.
- Updating one table in place mixes two steps. Write into a new layer.
- Adding up only the cells of one layer is right, but adding up over all steps is wrong.
- Using the 6 face moves or all 26 neighbors by mistake gives a different walk.
- Testing only the last position gives variant 2. The two rules already differ at 2 steps from a corner.
- The product form fails as soon as a trap or a wall depends on two coordinates.

**How to say it in the interview:**

1. "First I want to confirm that a walker who leaves the cube is gone, and that each direction keeps its chance of one in eight."
2. "Trying all sequences costs 8 to the power N, so I count paths by position."
3. "I keep one layer of counts for the 512 cells. Each step passes a count to the 8 corner neighbors that are inside."
4. "Two layers are enough, and the answer is the sum of the last layer divided by 8 to the power N."
5. "I can go further. A diagonal step is three independent coin tosses, so the answer is a product of three walks on a line."
6. "I check it by hand: 0 steps gives 1, and one step from a corner gives one eighth."
7. "If you add blocked cells, the product no longer holds, and I go back to the table over cells."
