# w066: Solution

**Clarifying questions:**

- Must the text give only the same value, or exactly the same tree? The answers differ for `a + (b + c)`.
- Is the arithmetic exact, or do we have integer division or floating-point numbers?
- Is there a unary minus or a power operator? The prompt has neither, and I want to know whether they come later.
- Can a leaf be a number, and can it be negative?
- How deep can the tree be?
- Do you want spaces around the operators?

**Brute force:** Put a pair around every operator node except the root, and then try to remove pairs. To find the fewest, try every set of pairs, parse each text and compare the values. With $n$ operators there are $2^{n-1}$ sets, so this works only for tiny trees. The tests use it as the check.

**Optimal approach:** Whether a child needs a pair depends only on three things: the operator of its parent, its own top operator and its side. So one walk over the tree is enough.

1. Give each operator a level. `+` and `-` have level 1, and `*` and `/` have level 2. A leaf has a higher level than every operator.
2. A left child needs a pair when its level is lower than the level of the parent. Equal levels are fine, because the reader groups from the left.
3. A right child needs a pair when its level is lower. It also needs one when the levels are equal and the parent is `-` or `/`.
4. Write the left part, the operator and the right part, and put the pairs where the rules ask for them.

The code keeps an explicit stack of nodes and finished pieces of text, and it joins all pieces once at the end. The more common recursion is `serialize(node, parent_op, side)`. It is shorter to write, and it is fine when the depth is small.

**Why the value stays the same:** Only one case drops a pair that changes the shape of the tree. It is a right child of equal level under `+` or `*`. The child is then a chain such as $t_1 - t_2 + t_3$. The reader groups from the left and gets $((a + t_1) - t_2) + t_3$, which equals $a + (t_1 - t_2 + t_3)$. The same holds for $a \cdot (t_1 / t_2 \cdot t_3)$.

**Why it is optimal:** Look at each kind of pair that the code writes, and remove only that pair.

- *Lower level:* The operator next to the lost pair takes one end of the child and leaves the rest. For example, `(a + b) * c` turns into $a + bc$.
- *Equal level on the right of `-` or `/`:* The operator of the child now works on the left part, so the last operand gets the opposite sign or moves across the fraction line. For example, `a - (b - c)` turns into $a - b - c$.

So no pair can be dropped alone. This does not rule out a different set with fewer pairs, so I also tested that. A program tried every set of wrapped subtrees for every tree with up to four operators and different leaves. The rule gave the smallest count each time.

For variant 1 there is a short proof. Suppose that a right child $v$ has the same level as its parent and has no pair. The reader finds both operators at the same depth and builds the left one first. The result of the parent then becomes an operand of $v$, so the tree is different. A child of a lower level without a pair is split in the same way. Every pair of the rule is therefore in every correct text.

In terms of time, every correct text holds all leaves and all operators. The walk handles each node once and does constant work besides copying names.

**Complexity:** Let $N$ be the number of nodes and $L$ the total length of the leaf names. The output has $O(N + L)$ characters, because each node adds at most one operator with two spaces and one pair. The time is $O(N + L)$, and so is the space for the pieces and the result. A version that joins strings at every level can take $O(N^2)$ time on a deep tree, because it copies the same text again and again.

**Variants:**

1. **Same tree back:** Every right child of equal level now gets a pair, and not only those under `-` and `/`. In the code this is one flag. The bound does not change.
2. **Power and unary minus:** The levels are now 1 for `+` and `-`, 2 for `*` and `/`, 3 for the unary minus, 4 for `^` and 5 for a leaf. For each place, the code knows the smallest level that may stand there without a pair.

   | Place | Smallest level without a pair | Reason |
   |---|---|---|
   | left of `+ - * /` | the level of the operator | These group from the left. |
   | right of `+ - * /` | one level higher | An equal operator there would be built first on its left. |
   | left of `^` | 5 | `a ^ b ^ c` groups from the right, and `-a ^ b` means $-(a^b)$. |
   | right of `^` | 3 | A minus after `^` can only belong to the exponent. |
   | after a unary minus | 3 | `-a * b` would read as $(-a) \cdot b$. |

   The random tests compare the number of pairs with all possible sets here too.
3. **Read the text back:** Keep one stack of finished operands and one stack of waiting operators. Before a new operator is stored, build every waiting operator with a higher level. Also build those with an equal level, unless the operator is `^`. A minus where an operand is expected is unary, and it waits without building anything. An opening parenthesis blocks the building until its partner arrives. Each operator is stored once and built once, so the time is linear in the length of the text.

**Follow-ups:**

1. *Integer division.* I give the exact tree. With integer division, $2 \cdot (3 / 2) = 2$ but $2 \cdot 3 / 2 = 3$. The rewriting step of the base problem needs exact numbers.
2. *Check without an answer key.* I parse the text with an independent parser and compare values for random variable values. Python's own parser works, because it has the same levels for these four operators. I use fractions with large random parts, so that two different formulas almost never agree by chance. For variant 1, I compare the trees directly. For the count, I compare with the brute force on all small trees.
3. *Proof and the meaning of "fewest".* The argument is above. The count holds when each pair goes around a subtree of the input. If pairs may go anywhere, fewer can be enough. The tree for `a - (b - (c - d))` needs two pairs, but `a - (b - c) - d` has the same value with one. If operators may change too, `a - b + c - d` needs none. I would say this aloud and ask which reading the interviewer wants. The rule in the source is the first reading.
4. *Very deep trees.* A recursive version passes Python's default recursion limit of 1000 on such a tree. The stack version has no such problem, and the tests run chains of 30000 operators.
5. *Floating-point numbers.* They can differ in the last digits, because `a + (b + c)` and `(a + b) + c` round at different moments. Use variant 1 when the exact bits matter.
6. *A new operator.* I add its level to the table. If it is neither left nor right grouping, as with many comparison operators, both sides need a level that is strictly higher. The walk itself does not change.

**Preparation notes from the source:**

- Write the table of levels and the table of grouping directions before you write the walk.
- Trace about five mixed expressions by hand, and include some that need pairs.
- Test by reading the text back and comparing values on random inputs. Compare the tree shape only if you chose the exact rule.

**Pitfalls:**

- Adding a pair for every right child of equal level is correct for the value, but `a + (b + c)` then has a pair too many.
- Adding a pair only for lower levels prints `a - (b - c)` as `a - b - c`, which has a different value.
- Treating `/` like `*` on the right side breaks `a / (b * c)`.
- `a * (b / c)` needs no pair over exact numbers. It needs one with integer division.
- Accepting the leaf `-3` in the base problem can print `a - -3`, and a power in variant 2 would bind to the 3 first.
- For `^` the sides swap roles, so the left child needs the pair when the levels are equal.

**How to say it in the interview:**

1. "First I want to settle one point. Must the text give the same value or the same tree? I start with the same value over exact numbers."
2. "Each operator has a level. A child needs a pair when it binds more loosely than its parent."
3. "For equal levels the side matters. The left child is fine, because reading goes from the left. The right child needs a pair only under minus and division."
4. "I walk the tree once and collect pieces in a list, so the time is linear in the output."
5. "I check it by parsing the text again and comparing values on random inputs."
6. "If you use integer division, I wrap every right child of equal level. Then the same tree comes back."
