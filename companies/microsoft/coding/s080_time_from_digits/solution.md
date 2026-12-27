# s080: Solution

**Clarifying questions:**

- Must I use all four digits, each exactly once? The statement says yes.
- Is `24:00` valid? It is not, because the hour stops at 23.
- What should I return when nothing works? The statement asks for `-1`.
- In the counting version, do repeated digits create repeated times? I assume that each different time counts once.

**Brute force:** Walk through all 1440 minutes of the day. Format each one as four digits, sort them, and compare them with the sorted input. The last match is the answer. This takes 1440 checks for every input, which is constant time. The tests use this method as an independent check.

**Optimal approach:** Four digits have at most $4! = 24$ orders, so try each order. Read the first two digits as the hour and the last two as the minute. Keep the order only when the hour is at most 23 and the minute is at most 59. The latest time is the largest `(hour, minute)` pair. The key insight is that the search space is tiny, so a complete search is both simple and easy to trust. A set of pairs also removes duplicates, and that same set answers the counting and listing versions.

**Why it is optimal:** The work is at most 24 checks, so it is $O(1)$. A correct algorithm must also read all four digits on some inputs. For `0 0 0 0` the answer is `00:00`, and changing any one digit to 1 changes the answer to `10:00`. An algorithm that skipped a digit would return the same answer for both inputs, and one of those answers would be wrong.

**Complexity:** With exactly four digits, time and space are both $O(1)$. For $n$ digits in general, the method takes $O(n \cdot n!)$ time, and the set can hold up to $n!$ readings.

**Variants:**

1. **Count the times:** Return the size of the set. `1 2 3 4` gives 10 times. A run over all 715 digit multisets showed that the largest count is 18, and only the digits `0 1 2 3` reach it.
2. **List the times:** Sort the set and format each pair.
3. **Earliest time:** Take the minimum of the set in place of the maximum.
4. **Six digits with seconds:** There are at most $6! = 720$ orders. Read three pairs and check them against 23, 59 and 59.

**Follow-ups:**

1. **Why not pick the largest digit greedily?** A good early choice can leave digits that fit nowhere. With `2 0 6 6`, the greedy choice starts with hour 20 and leaves minute 66. The right answer is `06:26`. A greedy method would need a check that the remaining digits still work, and that check is already most of the full search.
2. **How do repeated digits matter?** They do not change the maximum, because a duplicate order gives the same time again. They do change a count. The digits `0 0 0 0` have 24 orders but form one time, so the count needs a set.
3. **How would I write the search by hand?** I would use depth-first search with a `used` array and stop early when a field is too large. The recursion depth is only 4. To skip duplicates, I sort the digits and ignore a digit when its equal left neighbor is unused. This sketch shows the idea, and it is not part of the tested code.

   ```python
   def search(path):
       if len(path) == 2 and 10 * path[0] + path[1] > 23:
           return
       if len(path) == 4:
           if 10 * path[2] + path[3] <= 59:
               found.append(tuple(path))
           return
       for i, digit in enumerate(digits):       # digits is sorted
           if used[i] or (i and digit == digits[i - 1] and not used[i - 1]):
               continue
           used[i] = True
           path.append(digit)
           search(path)
           path.pop()
           used[i] = False
   ```

4. **What about more digits?** Six digits need only 720 orders, compared with 86,400 seconds in a day. For many more digits, $n!$ grows too fast. I would then store how many of each digit remain and fill one two-digit field at a time, from the largest allowed value down. That avoids equal orders and lets the search stop at the first complete answer. Its worst case can still be exponential in the number of fields.
5. **What about millions of calls?** Only 715 different multisets of four digits exist. I would sort the digits, use them as a key, and compute the whole table once by walking through the 1440 minutes. Each call then becomes one lookup.
6. **What if digits can be reused?** The problem becomes "next closest time". I would step forward one minute at a time from the given time, wrap at midnight, and stop at the first time whose digits all belong to the allowed set. If the allowed digits come from the given time, the loop ends within 1440 steps, because the given time itself qualifies.

**Related problem:** The source links this question to the public problem "Largest Time for Given Digits".

**Pitfalls:**

- Printing `4:0` in place of `04:00` loses the leading zeros. Format each field with two digits.
- Using 0 as the "nothing found" marker is a bug, because `00:00` is a real answer whose value is 0. Test whether the set is empty, or start from -1.
- Writing `hour <= 24` or `minute <= 60` accepts times that do not exist.
- Counting orders gives wrong counts when digits repeat.
- Returning the integer -1 in one branch and text in the other makes the return type inconsistent.

**How to say it in the interview:**

1. "I need to use all four digits once, and I should keep leading zeros. I will return -1 when nothing is valid."
2. "Four digits have at most 24 orders, so I can check every one in constant time."
3. "For each order, I build the hour and the minute, and I check them against 23 and 59."
4. "I keep the valid pairs in a set. The maximum is the latest time, and the size is the number of different times."
5. "I considered a greedy choice, but 2, 0, 6, 6 breaks it, because hour 20 leaves minute 66."
6. "I will test 1 2 3 4, four fives, four zeros, and 2 4 0 0, which checks that 24:00 is rejected."
