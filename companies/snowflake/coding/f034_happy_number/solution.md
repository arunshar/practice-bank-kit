# f034: Solution

**Clarifying questions:**

- How large can $n$ be? The source says up to $2^{31} - 1$.
- What should zero or a negative number do? I raise an error.
- Should I write the simple version first and reduce the memory afterwards? The report says that the interviewer expects this order.

**Brute force:** Follow the values and keep them in a list. Stop at 1, or stop when a value is already in the list. If the path has $L$ distinct values, the list searches cost $O(L^2)$ in total. The digit work comes on top of that.

**Optimal approach:** Follow the values and keep them in a set. Before each step, check whether the current value is 1 or is already in the set. If it is 1, the number is happy. If it is in the set, the path has entered a loop. Each value has exactly one next value, so the path will repeat that loop and never reach 1.

The key insight is that the path is short, because large values shrink fast. A number with $d$ digits has a digit-square sum of at most $81d$, since each digit adds at most $9^2 = 81$. An input up to $2^{31} - 1$ has at most 10 digits, so one step gives at most 810. This is the bound that the source quotes. The exact maximum is 730, from 1999999999. After the next step, a value of at most three digits gives at most $3 \cdot 81 = 243$. The path then stays between 1 and 243, so it must reach 1 or repeat a value.

**Why it is optimal:** Any correct method must read every digit in the worst case. Take $n = 10^{d-1}$, which is a 1 followed by zeros. It is happy, since its sum is 1. If a method skips one of the zeros, change that zero to 1. The sum becomes 2, and 2 is not happy. If it skips the leading 1, change it to 2. The sum becomes 4, and 4 is not happy. The method saw the same digits in both cases, so one of its answers is wrong. This gives a lower bound of $d$ digit reads, and both versions below match it up to a constant factor.

**Complexity:** Let $d$ be the number of digits, and count arithmetic on one machine word as one operation.

| Version | Time | Extra space |
| --- | --- | --- |
| `is_happy` | $O(d)$ digit operations | a set of at most 20 values for inputs up to $2^{31} - 1$ |
| `is_happy_fixed_memory` | $O(d)$ digit operations | a few integers |

The first step costs $O(d)$. For inputs up to $2^{31} - 1$, every later value has at most three digits and the path is short, so the rest costs a constant amount. The limit of 20 comes from a run. Every start from 1 to 730 stores at most 19 values, and the input itself adds one more.

With a fixed limit on $n$, both versions are $O(1)$ in the strict sense. Say this, and then explain that the second version keeps a fixed number of integers by design, without needing the bound.

**Variants:**

1. **Fixed memory:** Use Floyd's cycle detection. One value moves one step at a time and the other moves two steps. If the number is happy, the fast value reaches 1 and stays there. If not, both values enter the loop. The gap between them then shrinks by one each round, so they meet at a value other than 1. The fast value starts one step ahead, because equal starting values would end the loop at once.
2. **Very long numbers:** Count how often each digit appears, and add count times digit squared. The code calls `str.count` once per digit character, so it makes ten linear scans. That is still $O(d)$ time, and `is_happy` then runs on a much smaller number. One step never changes the answer, because $n$ and its digit-square sum lie on the same path. Repeated division by 10 on a huge Python integer takes quadratic time in $d$.

**Follow-ups:**

1. **Constant extra space:** I replace the set with a slow and a fast value, as in `is_happy_fixed_memory`. The set stores the whole path, while this version stores two positions on it. It recomputes some steps, so it does more arithmetic to save memory. Another version stops at 1 or 4, because every unhappy number enters the loop 4, 16, 37, 58, 89, 145, 42, 20. That fact needs a check of all starts from 1 to 243, and I ran it for 1 to 999. I would offer Floyd first, because it needs no such fact.
2. **Why it ends, and how much is stored:** One step takes the input to at most 810, the next step takes it to at most 243, and the path never leaves that range again. A path in a finite range must repeat. The set holds at most 20 values for this input limit.
3. **Very many calls:** Store the answers for 1 to 810 once at startup. Each call then does one digit-square sum and one table read. The table never changes, so threads can share it without a lock. For larger inputs, repeat the step until the value fits in the table.
4. **Testing:** I test both examples, the number 1, the loop value 4 and the largest input. I then compare both versions with a simple simulation that takes 400 steps and checks whether it ended at 1. Zero and negative numbers get their own tests. The tests check answers only, so they do not measure memory. A reader has to confirm that by looking at the code.

**Pitfalls:**

- Leaving out the loop check makes the function run forever on 2.
- Starting the slow and fast values at the same number, with a `while slow != fast` loop, skips the loop and returns the wrong answer for 19.
- Moving the fast value only one step keeps the gap fixed, so an unhappy number may run forever.
- Returning `True` when the two values meet is wrong. They also meet for unhappy numbers, so compare the value with 1.
- A negative number can loop forever with floor division, because `-1 // 10` is `-1` in Python. Validate first.
- `isinstance(True, int)` is true in Python, so reject `bool` on purpose if you validate types.
- `str.isdigit` accepts characters outside 0 to 9, such as a superscript two.

**How to say it in the interview:**

1. "I replace the number with its digit-square sum until I see 1 or a value that I have seen before."
2. "I will trace 19, which goes 82, 68, 100, 1, and then 2, which comes back to 4."
3. "I write a small helper for one step, and I keep the seen values in a set."
4. "The set stays small. A 10-digit number drops to at most 810 in one step, and then to at most 243."
5. "To use constant space, I keep the same helper and replace the set with a slow and a fast value. If the fast one reaches 1, the number is happy. If they meet elsewhere, it is not."
6. "I will run 1, 19, 2 and the largest input through both versions and check that they agree."
