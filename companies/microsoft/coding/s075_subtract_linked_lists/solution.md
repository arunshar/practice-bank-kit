# s075: Solution

**Clarifying questions:**

1. Does the first node hold the most significant digit? The card says yes.
2. Is `l1` guaranteed to be at least `l2`? The card says yes, and the code raises `ValueError` when it is not.
3. May I change the input lists? The card does not say, so the main solution leaves them alone.
4. What should I return for zero? The answer is a single `0` node.
5. How long can the lists be? They can have $10^5$ digits, which rules out built-in fixed-size integers and plain recursion in Python.

The candidate's own line gives no rules, so asking these questions matters in a real round.

**Brute force:** Subtraction starts at the ones digit, but a singly linked list only moves forward. A direct method walks from the head again for every column. With $n = \max(|l_1|, |l_2|)$, this takes $O(n^2)$ time and $O(1)$ extra space besides the answer. Turning each list into one integer is shorter, but the problem forbids it.

**Optimal approach:** A stack gives back the last item first, so it reverses the reading order.

1. Push the digits of each list onto its own stack. Python lists work as stacks.
2. Pop one digit from each stack. Use 0 when a stack is empty.
3. Compute $d = x - y - \text{borrow}$. When $d < 0$, add 10 and set the borrow to 1. Otherwise set the borrow to 0.
4. Save the digit. The smallest possible value of $d$ is $0 - 9 - 1 = -10$, so one added 10 is enough.
5. After the last column, remove the zeros at the high end.
6. Build the answer by putting each new node in front of the previous one. This restores the forward order.

For `1000 - 1`, the column values before the fix are $-1, -1, -1, 0$. The digits become `9, 9, 9, 0` from the ones side. The high zero goes away, and the answer is `999`.

A borrow that remains after the last column means that `l1` was smaller than `l2`.

**Why it is optimal:** Consider `l1 = 88...8` and `l2 = 11...1`, with `l2` no longer than `l1`. Suppose that a program skips one digit. Changing that digit to 9 in `l1`, or to 2 in `l2`, keeps the input legal and changes the answer. The program would give the same output for both inputs, so it would be wrong on one of them. A correct program must therefore read all $|l_1| + |l_2|$ digits of such an input, and the method above does linear work.

**Complexity:** The time is $O(m + n)$ for lists of $m$ and $n$ nodes, which is the same order as $O(\max(m, n))$. The stacks and the answer use $O(m + n)$ space. Variant 2 removes the stacks.

**Variants:**

1. **Addition (`add_lists`):** The stacks stay the same, and a carry replaces the borrow. The loop also runs while a carry remains, because `999 + 1` needs a new digit.
2. **Small memory (`subtract_lists_low_memory`):** This method works from the high digit down and fixes borrows later.
   - First count both lengths, so that the columns line up.
   - Compute $d = x - y$ for each column. When $d \ge 0$, append it.
   - When $d < 0$, borrow from the last nonzero digit of the answer. Lower that digit by 1, change every zero after it to 9, and append $d + 10$.
   - One pointer to the last nonzero node is enough. After a borrow, the new digit $d + 10$ is between 1 and 9, so it becomes the new last nonzero digit.
   - Later borrows never touch the nodes before that pointer. Each node therefore changes from 0 to 9 at most once, and the total time stays $O(m + n)$.
   - The extra space is $O(1)$ besides the answer, and the inputs never change.
   - A borrow can turn the first digit into 0. The code then drops that node, so the answer never starts with a zero.
3. **Any order of size (`subtract_lists_signed`):** Pad the shorter digit list with zeros and compare from the high digit down. Swap the two numbers when `l1` is smaller, subtract, and return the sign as a flag. Equal numbers give `False` and `0`.

**Follow-ups:**

1. **Solving it when the inputs may change:** Reverse both lists in place, subtract from the ones digit, and put each result node in front. Then reverse both inputs again to restore them. This takes linear time and $O(1)$ extra space besides the answer. It is unsafe when another thread reads the lists, or when the two lists share nodes. Variant 2 avoids both problems.
2. **Least significant digit first:** No stack is needed, because the lists already run in the order of the borrow. Walk both lists once and append each digit at the tail. The high zeros are now at the end, so remember the last nonzero node and cut the list after it.
3. **Recursion:** The call stack can replace the explicit stacks once the lengths are aligned. The depth equals the number of digits. Python's default limit is 1000 calls, so an input of $10^5$ digits fails. Other languages can overflow the thread stack.
4. **More digits per node:** Let each node hold $k$ digits and work in base $10^k$. The borrow then adds $10^k$. The number of steps falls by a factor of $k$, and the order of growth stays linear. Every block except the first needs zero padding when it is printed.
5. **Testing:** Compare with Python integers on small random inputs, and use many 0 and 9 digits to force long borrow runs. Add equal numbers, answers that lose many digits, a one-digit list, an input of $10^5$ digits and an illegal order. Also check that the inputs did not change.

**Pitfalls:**

- Forgetting to subtract the borrow in the next column gives a wrong answer on `1000 - 1`.
- Removing all zeros returns an empty list for `5 - 5`. The answer must be one `0` node.
- Stopping when `l2` runs out loses the high digits of `l1` and any borrow that is still open.
- Aligning the two lists at their heads subtracts digits from different columns.
- Using `isdigit` in the string form accepts characters that are not ASCII digits.
- In variant 2, forgetting to change the zeros between the two columns to 9 breaks `1000 - 1`.

**How to say it in the interview:**

1. "I will confirm the rules first: the high digit comes first, `l1` is at least `l2`, and zero is one node."
2. "Subtraction starts at the ones digit, and the list starts at the other end. Two stacks reverse the order without changing the inputs."
3. "I pop a digit from each stack, subtract with the borrow, and add 10 when the value is negative."
4. "I remove the high zeros and then build the answer from the back, so the order is correct."
5. "Let me trace `1000 - 1`, and then `5 - 5` for the zero case."
6. "Time and space are linear. If you want less memory, I can work from the front and keep a pointer to the last nonzero digit, which removes the stacks."

**Reuse note:** The bank has a related entry about adding signed numbers stored as strings (ByteDance b043). It has a different input format and different rules, so this entry has its own code. Both use the same borrow step.
