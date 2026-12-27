# m128: Solution

**Clarifying questions:**

- Where do the costs come from? Am I allowed to read the test files and derive them?
- Is every line `name = a` or `name = a op b`? Can there be literals, blank lines or comments?
- What does `mem` measure: distinct names, peak live values or bytes?
- Is a cost charged for `=` on a line that also has an operator?
- Are the costs whole numbers that are not negative?

**What the source reports:**

- **Costs:** the assertions match when `+`, `-` and `=` cost 1 and `*` and `/` cost 5, and several test files cross-check these values. The default in `solution.py` uses them. I could not check this claim against test files.
- **Shown file:** under these costs and my memory rule, the file from the source returns `(8, 9)`.
- **Late hint:** interviewers may hint at inferring the constants only in the last 5 minutes.
- **Model failure:** one candidate's Opus 4.6 session crashed in the middle of the round, and the interviewer asked for a switch to GPT-5.x.
- **AI guesses:** the assistant invents cost values unless it sees the assertions. Treat its first guesses as suspect and prompt again with the test snippets.
- **Preparation:** split each line on `=` and tokenize the right side. Practice solving a small linear system by hand from two (file, total cost) pairs and the difference in operator counts.

**Brute force:** Guess every cost from a small range and keep the guesses that match all tests. With $k = 5$ unknowns, $V$ values each and total test size $L$, this takes $O(V^k \cdot L)$ time. It finds only integers inside the range.

**Optimal approach:** Each test file gives one linear equation. Count how often each operator appears, so that $\sum_{o} c_{f,o} \, x_o = T_f$, where $c_{f,o}$ is the count in file $f$, $x_o$ is the unknown cost and $T_f$ is the asserted time. Solve the equations by Gaussian elimination with exact fractions. A cost is known only if elimination leaves it alone in its row. After the costs are known, one pass over a file adds them up and collects the names.

The key trap is that the tests may not fix every cost. If every line holds exactly one operator, the number of `=` equals the number of other operators. Then the data fix only the sums $x_+ + x_=$, $x_* + x_=$ and so on. A copy line such as `x = y` breaks the tie. So the claim that `=` costs 1 can be confirmed only by a file whose counts separate it. The time of a new file is still fixed if its counts are a linear combination of the counts in the test files.

**Why it is optimal:** Parsing must read every character, because any line can change the answer. So the cost function is linear in the input size, and no correct method can skip input. The number of unknowns is the constant $k = 5$, so elimination over $m$ test files costs $O(m)$ row operations.

**Complexity:**

- Cost of one file: $O(L)$ time and $O(L)$ space.
- Inference: $O(L + m k^2)$ time and $O(mk)$ space. This counts each arithmetic operation on a fraction as one step.
- Unlimited parallel units: $O(L)$ time and space on average, with hashed names.
- Fewest storage slots: $O(L)$ time and space on average. The code checks the size of the held set and never copies it.

**Variants:**

- **Unlimited parallel units:** Keep the finish time of the latest definition of each name. A line finishes at the largest finish time of its operands plus its own cost. This assumes that renaming is free, so only reads of earlier results matter.
- **Fewest storage slots:** Walk the lines from last to first and keep the set of names that a later line still reads. A target leaves the set at its definition, and the operands enter it. Check the size before and after each line. The lines keep their given order.

**Follow-ups:**

- **Which costs can the tests fix?** A cost is fixed if its unit vector lies in the row space of the count matrix. Every other cost can change while all tests still pass. I would say this aloud and ask for one more file, for example a single copy line.
- **What if the files contradict each other?** Elimination then leaves a row that reads $0 = d$ with $d \ne 0$. I would check my parser first, then ask whether the model is wrong. A time could depend on repeated subexpressions, parallel units or cached values. A test can also be wrong on purpose.
- **What about more operators or longer expressions?** I would tokenize the right side, count every operator token and add columns. Precedence matters only if the order of evaluation changes the cost.
- **What if the model fails mid-round?** I keep a short note with the grammar, the equations, the solved costs, the failing test and the next step. I paste that note into the new conversation.

**Pitfalls:**

- An AI assistant may invent costs. Give it the assertions and check its numbers by hand.
- Fitting one file is not enough. Check the costs against every test file.
- Splitting on spaces fails on `a=b+c`.
- The pasted minus sign may be U+2212 and not the ASCII hyphen.
- Floating-point elimination can turn an exact 1 into 0.9999999. Use `Fraction`.
- The value 14 in the source does not match the one file that it shows, which totals 8 under the claimed costs. Do not bend the code to force 14.
- The inference code checks fixed costs and the queried time for negative values. It does not prove that some set of non-negative costs exists, which would need a linear program.

**How to say it in the interview:**

1. "The prompt gives no costs, so I will read the tests before I write or prompt anything."
2. "Each assertion is one linear equation in five unknown costs. I will count operators per file."
3. "I will check which costs the files really fix. Copy lines matter, because other lines tie `=` to an operator."
4. "Here are the solved values, checked against every file. I will confirm the memory rule the same way."
5. "Now I will have the assistant write the parser, and I will review it for spacing, blank lines and bad input."
6. "I will run all tests, then explain what stays unknown."
