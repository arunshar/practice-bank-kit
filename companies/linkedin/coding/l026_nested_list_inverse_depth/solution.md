# l026 solution: Nested list sum weighted by inverse depth

**Clarifying questions:**

- Does an empty list count toward the maximum depth? I assume that only integers count, so `[1, [[]]]` gives 1.
- Does a zero count? Yes, because it is an integer. `[5, [0]]` gives 10.
- What do I return when there are no integers? I return 0.
- How deep can the nesting be? The limit is $10^3$, which equals Python's default recursion limit, so I avoid recursion.
- Do I get plain lists or an interface with `isInteger()` and `getList()`? The method is the same for both.

**Brute force:** Make one pass to find the maximum depth $D$, and then make a second pass that adds $v \cdot (D - d + 1)$ for each integer $v$ at depth $d$. This already takes $O(N)$ time, where $N$ counts all integers and lists. A slower version searches for $D$ again at every integer, and it takes $O(N^2)$ time. The better solution below needs only one pass.

**Optimal approach:** Split the weight into a part that is the same for every integer and a part that is known during the walk.

$$\sum v\,(D - d + 1) = (D + 1)\sum v - \sum v\,d = (D + 1)\,S - T$$

The key insight is that $D$ appears only as a multiplier of the plain sum $S$. The walk can therefore collect $S$, the ordinary depth-weighted sum $T$ and the largest integer depth $D$ together, and use $D$ at the end.

1. Keep a stack with one iterator for each open list. The size of the stack is the current depth.
2. Take the next element from the top iterator. If it is an integer, update $S$, $T$ and $D$.
3. If it is a list, push its iterator and continue inside it. The outer iterator remembers where to resume.
4. When the top iterator has no more elements, pop it.
5. Return $(D + 1)S - T$.

A recursive function that carries the depth is shorter, and it has the same $O(N)$ time and depth-bound space. It is a fair first version when the nesting is shallow.

Here is a dry run on `[1, [4, [6]]]`.

| Integer | depth | S | T | D |
| --- | --- | --- | --- | --- |
| 1 | 1 | 1 | 1 | 1 |
| 4 | 2 | 5 | 9 | 2 |
| 6 | 3 | 11 | 27 | 3 |

The answer is $4 \cdot 11 - 27 = 17$.

**A second good approach:** Go through the structure level by level. Keep a running sum of all integers seen so far, and add it to the answer after each level. An integer at depth $d$ is added once for each level from $d$ to $D$, which is $D - d + 1$ times. This is the source's sample solution, and `inverse_depth_sum_any_element` uses it. It needs care with empty lists, as follow-up 1 explains.

**Why it is optimal:** Every weight is at least 1, so changing one integer by 1 changes the answer when the shape stays the same. An algorithm that skips an integer would return the same value for both inputs, and one of the two would be wrong. It must also look inside every list, because an unopened list could be empty or could hold a nonzero integer that changes the answer. The time is therefore $\Omega(N)$, and one pass matches it. I do not claim that the $O(H)$ space is the smallest possible.

**Complexity:** Here $N$ is the number of integers and lists, $H$ is the deepest list nesting, $W$ is the largest number of elements on one level, and $L$ is the text length. One addition or multiplication counts as a constant step.

| Function | Time | Extra space |
| --- | --- | --- |
| `inverse_depth_sum` | $O(N)$ | $O(H)$ |
| `depth_sum` | $O(N)$ | $O(H)$ |
| `inverse_depth_sum_any_element` | $O(N)$ | $O(W)$ |
| `inverse_depth_sum_text` | $O(L)$ | $O(1)$ beyond the text, for integers of bounded length |

**Variants:**

1. **Text input:** The formula needs only the current depth, and in text the depth is the number of open brackets. One counter replaces the stack because there is only one kind of bracket. The rest of the code checks the grammar. A value must come at the start and after a comma, and a closing bracket may follow an opening bracket or a value. In an interview, `json.loads` plus the base function is a fair first answer, but it builds the whole list and its parser can hit a recursion limit on deep input.
2. **Every element counts for the depth:** The level method gives this rule directly, because it runs one round for each level that holds any element. Each round adds the running sum, even when the level holds only empty lists.
3. **Ordinary weights:** The answer is $T$, which the base walk already computes.

**Follow-ups:**

1. **Why do empty lists matter, and which solution gets them wrong?** "The base rule defines the maximum depth by integers. If an empty list raised it, every weight would grow by one or more without any deeper integer. The short level-by-level solution makes this mistake on `[1, [[]]]`. It runs a second round for the empty list and returns 2, while the correct answer is 1. The fix is to remember the answer as it was after the last level that held an integer, and to return that value."
2. **What about 100,000 levels?** "A recursive Python solution fails near 1000 levels by default. My stack of iterators lives on the heap, so it handles this depth. It holds one small iterator for each open list."
3. **Can you avoid a separate pass for the maximum depth?** "Yes, in two ways. The formula $(D+1)S - T$ uses $D$ only at the end, and the level method never needs $D$ at all."
4. **Can it overflow 32 bits?** "Yes. A chain of about 1000 lists leaves room for about 9000 integers in the outermost list. With values of $10^4$ and weights near 1000, the answer is about $9 \times 10^{10}$. A signed 32-bit integer stops near $2.1 \times 10^9$, so I would use a 64-bit type in Java or C++. Python integers do not overflow."
5. **How do you split the work?** "Each machine walks its share of the outermost elements and returns $(S, T, D)$. I add the $S$ values, add the $T$ values and take the largest $D$, and then I apply the formula once. The order of merging does not matter. If one inner list is also split off and measured with its own depth starting at 1, I shift it by its real offset $k$. Its $T$ becomes $T + kS$, and its $D$ becomes $D + k$ when it holds an integer."
6. **What changes with the interface?** "Only the type check changes. I call `isInteger()` where I now test for a list, `getInteger()` to read the value and `getList()` to get the inner iterator."

**Pitfalls:**

- The maximum depth must come from integers and not from the number of open lists. The code updates it only when it reads an integer.
- A test such as `if value:` skips a deepest zero and gives a wrong maximum depth.
- The formula uses $D + 1$. Using $D$ gives the deepest integers the weight 0.
- In Python, `isinstance(True, int)` is true, so a `bool` needs its own check.
- After an inner list ends, the walk must continue with the rest of the outer list. `[[2, [3], 4], 5, [6]]` tests this, and its answer is 42.
- A level-by-level loop must fix the size of the current level before it adds children. Building a separate list for the next level avoids this error.
- `str.isdigit` accepts digits from other scripts, so the text parser compares with the ten ASCII digits.

**How to say it in the interview:**

1. "Let me restate it. Outer integers weigh the most, the deepest integers weigh 1, and I return the weighted sum. I will check two cases first: empty lists do not count for the depth, and zeros do."
2. "The direct way takes two passes, one for the maximum depth and one for the weights. That is linear already, but I can do it in one pass."
3. "The weight is $D + 1$ minus the depth, so the total is $(D + 1)$ times the plain sum, minus the ordinary depth-weighted sum. I collect both sums and the maximum depth in one walk."
4. "The depth can reach 1000, so I use an explicit stack of iterators. The stack size is the depth."
5. "On `[1, [4, [6]]]` I get $S = 11$, $T = 27$ and $D = 3$, so the answer is 17, which matches."
6. "This takes $O(N)$ time and space proportional to the nesting depth. I would also test a flat list, negative numbers, a zero at the deepest level and nested empty lists."
