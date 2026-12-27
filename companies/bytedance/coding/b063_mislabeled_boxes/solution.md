# b063 solution: three boxes with wrong labels

**Clarifying questions:**

- Is every label wrong, or only some of them? The whole puzzle depends on this promise.
- Is each of the three labels used exactly once?
- Do I see only the one ball, with no look into the box?
- May I choose the box?
- Do you want a spoken argument, or also a small program that checks it?

**Brute force:** List all $3! = 6$ ways to place the contents, and keep the ones where every label is wrong. Two assignments remain. For the labels RR, WW, RW they are:

| Assignment | Box labeled RR | Box labeled WW | Box labeled RW |
|---|---|---|---|
| A | WW | RW | RR |
| B | RW | RR | WW |

Then test each box and ask whether a color can come from both assignments. For $n$ boxes with $k$ balls each, listing the orders and checking the labels costs $O(n! \cdot n)$. Here that is a handful of steps.

**Optimal approach:** Yes, one draw is enough. Take the ball from the box labeled "one red, one white".

The key insight is that this label is wrong, so the box holds two balls of the same color. One ball therefore tells you the whole box. Suppose the ball is red.

1. The box labeled "one red, one white" holds two red balls.
2. The box labeled "two white" does not hold two white balls, because its label is wrong. The two red balls are already placed, so it holds one red and one white.
3. The box labeled "two red" gets the only contents left, which are two white balls.

If the ball is white, swap the two colors in this argument.

**Why it is optimal:** One draw is enough, as shown above. Zero draws are not enough, because assignments A and B both fit the labels and nothing tells them apart. So one is the smallest possible number of draws.

The choice of box also matters. The box labeled "two red" holds two white balls in A, and one red and one white in B. A white ball can come from either one, so that draw can leave you stuck. The box labeled "two white" has the same problem with a red ball. Only the box labeled "one red, one white" is sure to work.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `solve_boxes` | $O(1)$, with one draw | $O(1)$ |
| `possible_assignments` | $O(n! \cdot n)$ to list and check, plus the final sort | $O(n! \cdot n)$ |
| `boxes_that_settle` | at most $O(n! \cdot nk)$ after the listing | $O(n! \cdot (n + k))$ |
| `chance_one_draw_settles` | $O(A^2 k^2)$ after the listing, for $A \le n!$ assignments that fit | $O(n! \cdot n)$ |
| `fewest_draws` | exponential in the size of the boxes | exponential |

The search in `fewest_draws` uses one state for each possible set of drawn balls. A box with $k$ balls and $c$ colors has at most $\binom{k+c}{c}$ such sets, so there are at most $\binom{k+c}{c}^n$ states. This is fine for the small sets here. The recursion depth is at most the total number of balls plus one, which is at most 13 for four boxes of three balls.

**Variants:** The source shows none, so these are our own practice versions.

1. **Which boxes work:** I look at each box and collect the colors that each assignment could show there. The box works when no color appears for two assignments. For the base puzzle only the box labeled `RW` works. For `RR`, `WW`, `BB`, every box works, because its two possible contents have different colors.
2. **A forced box:** The box labeled `RW` gives chance 1. For the box labeled `RR`, only a red ball settles the puzzle. Assignment B has chance 1/2, and it gives a red ball with chance 1/2, so the result is $\frac12 \cdot \frac12 = \frac14$. The box labeled `WW` also gives 1/4 by symmetry. For the labels `RB`, `RW`, `BW`, every box gives 1/2.
3. **Labels that say nothing:** All six orders are possible, and the answer is 4 draws.
   - *Four draws are enough.* Take both balls from one box. If they have the same color, take both balls from a second box, and the third box follows. If they differ, the other two boxes are RR and WW, so one more ball settles them.
   - *Three draws are not enough.* Suppose the first ball, from box 1, is red. The case of a white ball is symmetric. Four orders remain, written as boxes 1, 2, 3: RR WW RW, RR RW WW, RW RR WW, and RW WW RR.
     - If the second ball also comes from box 1, it can be red too. Box 1 is then RR, and boxes 2 and 3 are WW and RW in some order. A third ball from either box can be white, and both orders still fit.
     - If the second ball comes from box 2, it can be white. Three orders remain. A third ball has only two possible colors, so some color fits at least two of the three orders. Box 3 works the same way.
4. **Other box sets:** The function tries every box and every color, takes the worst color for each box, and then takes the best box. This is a minimax search with memoization. It gives 1 for `RR`, `WW`, `BB`, because two assignments remain and every box shows a different color in each. It gives 2 for `RB`, `RW`, `BW`, because in every box the two possible contents share a color. It gives 6 for `RRR`, `RRW`, `RWW`, `WWW`, where nine assignments remain. I have no short proof by hand for that last number, so it rests on the search.

**Follow-ups:** The source shows none, so these are our own guesses.

1. **No draw at all:** This is not possible. Assignments A and B both make every label wrong, so the labels alone cannot decide between them.
2. **A draw from the box labeled "two red":** That box holds either WW or RW. A red ball proves that it is RW, and then the puzzle is solved. A white ball fits both, so nothing is settled.
3. **At least one label is wrong:** Now five of the six orders are possible, and the search gives 3 draws in the worst case. The "same color" argument fails, because the mixed label could be right. This shows that the word "every" does the real work in the puzzle.
4. **Exactly one wrong label:** This cannot happen. If two labels are right, two contents are placed, and the third box gets the one that is left. That is what its label says, so the third label is right too.
5. **A check by program:** I would list the two assignments for each of the six label orders, and try both balls in the chosen box. That gives $6 \cdot 2 \cdot 2 = 24$ cases. `test_solution.py` runs all of them and also checks that the function draws exactly once.

**Pitfalls:**

- Candidates often draw from a box labeled with one color, because it looks simpler. That choice can fail.
- It is easy to stop after the first box. Say the elimination step for the other two boxes aloud.
- The argument needs the promise that every label is wrong. Repeat the promise before you use it.
- A good draw by luck is not a method. The question asks for a choice that works for every color.
- In code, a negative box index silently reads from the end of a Python list. The code checks the index and raises `ValueError`.
- The function cannot detect a broken promise in general. If the labels are not all wrong, its answer can be wrong too.

**How to say it in the interview:**

1. "Let me check the rules first. Every label is wrong, and I choose one box and see one ball."
2. "I start with the label that tells me the most when it is wrong. That is the mixed label, because that box must hold two balls of one color."
3. "I draw from it. Say the ball is red. That box is two red."
4. "The box labeled two white cannot be two white, and two red is taken, so it is the mixed box. The last box is two white."
5. "White works the same way with the colors swapped, so one draw is enough."
6. "It is also the minimum, because two arrangements fit the labels before I draw. A draw from either other box can leave both of them open."
