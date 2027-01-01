# m031 solution: Longest run of consecutive integers

The source page names the main idea, which is a hash set that expands only from run starts. It also names sorting as an acceptable first step and the follow-up that returns the run. The proofs and the other variants are my own work.

**Clarifying questions:**

- Does position in the list matter, or only the values? The source says that only the values matter.
- Can values repeat, and can they be negative? I allow both, and a repeat counts once.
- What should an empty list return? The source says 0.
- Do you want the length or the run itself? The base problem returns the length, and the run is the follow-up to expect.
- May I use extra memory that grows with the list? The linear solution needs it.

**Brute force:** Take each value and search the whole list for value + 1, then value + 2, and so on. Each search costs $O(n)$. There are $n$ starting values and up to $n$ steps for each one, so the worst case is $O(n^3)$ time with $O(1)$ extra memory. Sorting is a better first step. It takes $O(n \log n)$ time, and one pass over the sorted list then skips repeats and counts neighbors that differ by 1. The source accepts this version as a start, and it warns that most interviewers then ask for linear time.

**Optimal approach:** Put all values in a hash set, so a membership check takes $O(1)$ expected time. A value $v$ starts a run exactly when $v - 1$ is absent. Walk upward only from those starts, and keep the longest length.

The key insight is that every run has exactly one start. If the code also walked from the middle of a run, it would count the same members again. Checking for $v - 1$ removes that repeated work with one lookup.

For the source example `[100, 4, 200, 1, 3, 2]`, the starts are 1, 100 and 200. The walk from 1 reaches 4, and the other two walks stop at once, so the answer is 4.

For `[8, 3, 20, 5, 4, 21, 6]`, the starts are 3, 8 and 20. The value 7 is absent, so 8 is a start of its own. The walks cover 3 to 6, 8 alone, and 20 to 21. The longest length is 4.

**Why it is optimal:** Any correct deterministic algorithm must read every element when $n \ge 2$. Suppose it skips position $i$ on the list $0, 2, 4, \dots, 2(n-1)$, where the answer is 1. Change that element to 1 more than one of the other elements. The answer becomes at least 2, but the algorithm sees the same data and still returns 1. So $\Omega(n)$ reads are needed, and the hash set solution matches that bound in expected time.

**Complexity:** The time is $O(n)$ expected. The outer loop does one start check for each distinct value. Each distinct value belongs to one run, so all the walks together visit it at most once, plus one failed lookup at the end of each run. The extra memory is $O(n)$ for the set.

**Variants:**

1. **Return the run:** It is enough to remember where the best run starts, because the start and the length fix every member. `longest_run_bounds` keeps the pair `(first, last)` of the best run, and `longest_run_members` writes out the values between them. Set order is arbitrary, so the code compares first values when lengths tie. Writing out a run of length $L$ adds $O(L)$ time and memory, and $L \le n$, so the bounds stay $O(n)$.
2. **Values that arrive one at a time:** `RunTracker` stores a run length for each value in a dictionary, and it keeps that length correct only at the two ends of each run. A new value $v$ joins the run that ends at $v - 1$ to the run that starts at $v + 1$. The new length is left + 1 + right, and the code writes it at both new ends. Each `add` takes $O(1)$ expected time. A repeated value must return early. Its neighbors are already in the same run, so the sum would count their members again. Adding 1, 2 and then 1 would report 3.
3. **Run in list order:** `longest_ordered_run` stores the longest ordered run that ends at each value. Reading $v$ sets `best_ending[v] = best_ending[v - 1] + 1`, where a missing entry counts as 0. The stored numbers never decrease, so the newest result can replace the old one. The time is $O(n)$ expected and the memory is $O(n)$.

**Follow-ups:**

1. **Justify the running time:** The nested loop looks quadratic, but the inner loop runs only from starts. Each successful step of the inner loop reaches a new value, and no other walk reaches that value, because a value belongs to one run. The total over all starts is therefore at most the number of distinct values. That is what constant amortized time per element means here: one walk can be long, but all walks together take at most $n$ steps. The bound is an expected one, because it relies on $O(1)$ hash lookups. Many colliding keys could push a lookup to $O(n)$ and the total to $O(n^2)$. Python's integer hash is not randomized, so a hostile caller could build such an input. Sorting gives a guaranteed $O(n \log n)$ in that case.
2. **No extra memory:** Sort the list in place and scan it once. A heapsort takes $O(n \log n)$ time and $O(1)$ extra memory. This changes the caller's list, so I would ask first. Python's own `list.sort` can use $O(n)$ temporary memory.
3. **Values on many machines:** Partition by value range, so neighboring values land on the same machine. Each machine removes repeats and reports three facts: its best run, the run that touches the low end of its range, and the run that touches the high end. A final step goes through the ranges in order and joins runs that meet at a boundary. A range that is completely full passes the open run on to the next range. Partitioning by hash would send neighbors to different machines, so it does not suit this problem. I would sample the data to choose ranges of similar size.
4. **Deletes:** Keep a count for each value, and act only when a count falls to 0. A delete in the middle splits a run in two, and `RunTracker` cannot find the ends of a run from its middle. I would store the runs as separate intervals in a balanced search tree keyed by first value, with a second ordered multiset of lengths. An add merges at most two intervals, and a delete splits one. Each operation takes $O(\log n)$, and the largest length answers the query.
5. **Number sizes:** In C++, computing `v - 1` for the smallest `int` or `v + 1` for the largest `int` is undefined behavior. Java wraps around, so the largest and smallest values would look like neighbors. Converting to a 64-bit type before the arithmetic fixes both cases for 32-bit input. Python integers do not overflow.

**Pitfalls:**

- The source names one common bug, which is to forget that values can repeat. A hash set removes the copies without extra code.
- Looping over the list repeats a full walk for each copy of a run start. A list with $n$ zeros and the values 0 to $n - 1$ then takes $O(n^2)$ time. Loop over the set.
- Leaving out the check for $v - 1$ still gives the right answer, but one long run takes $O(n^2)$ time. A correctness test alone does not catch this, so the tests also time a long run.
- In the sorting solution, a repeated value must be skipped. It must not reset the count.
- Returning 1 for an empty list is a common error when the best length starts at 1.
- `range(first, last)` leaves out the last member of the run, so the code uses `last + 1`.
- Changing the set while looping over it raises an error in Python.

**Practice target:** The source suggests writing the hash set version in under 8 minutes, and then explaining the cost of the inner loop aloud.

**How to say it in the interview:**

1. "I want the longest group of values that go up by 1. Position does not matter and repeats count once. Is that right?"
2. "Sorting solves this in $O(n \log n)$. I think a hash set gets it to linear time."
3. "A value starts a run only if the value 1 below it is missing. I will walk upward only from those starts."
4. "The loops are nested, but each distinct value is walked over once, so the total is linear in expectation."
5. "I will code it and trace a small list with a repeat, a negative value and two separate runs. Then I will check the empty list."
6. "If you want the run itself, I also remember the first value of the best run, and I rebuild the members from it."
7. "If values arrive one at a time, I can store the run length at both ends of each run and merge in constant expected time."
