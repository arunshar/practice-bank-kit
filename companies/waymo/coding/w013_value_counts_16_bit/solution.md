# w013 solution: Count 16-bit values without a hash table

**Clarifying questions:**

- Does the bound of 2^16 apply to the values, to the array length, or to both?
- Are the values unsigned? A signed 16-bit type would need an offset of 32768.
- How large can n be? The answer decides the type of a count.
- Must the output be in ascending order, and should values with a count of 0 be left out?
- In C++, what is the element type behind the pointer? May the pointer be null when n is 0?
- Does the function run once on a large array, or many times on small arrays?

**Brute force:** Take each item, check whether its value was already reported, and if not, scan the whole array to count it. Sort the pairs at the end. With $d$ distinct values this takes $O(nd)$ time, which is $O(n^2)$ when all values differ. A better first answer is to sort a copy and measure each run of equal values. That takes $O(n \log n)$ time and $O(n)$ space.

**Optimal approach:** Use the value itself as an array index.

1. Create an array `counts` with 65536 zeros, one slot for each possible value.
2. For each item `v`, check that it is in range and add 1 to `counts[v]`.
3. Scan the slots from 0 to 65535. Output the index and the count of every slot that is not 0.

The key insight is that the set of possible keys is small and known in advance. A hash table squeezes a large key space into a few buckets, and collisions come from that squeeze. Here every key has its own slot, so two different values never share one. The index order is also the value order, so the output needs no sort. This structure is called a direct-address table.

The method is correct because each item adds 1 to exactly one slot. After the first loop, `counts[v]` equals the number of times that `v` occurs. The scan visits each value once in ascending order, so it reports each present value once.

**Why it is optimal:** Any correct algorithm must read all $n$ items. Suppose that it skips one item on some input. Change that item to a different valid value. The counts change, but the algorithm sees the same data and gives the same answer, so it is wrong on one of the two inputs. The time is therefore $\Omega(n)$. The table method takes $O(n + 2^{16})$ time, and $2^{16}$ is a constant, so it matches the bound. This argument covers only time as n grows. It does not show that 65536 slots is the least possible memory, and sorting can be faster for a small array.

**Complexity:** Let $U = 65536$. Time is $O(n + U)$ and extra space is $O(U)$, whatever n is. In C++, a table of 32-bit counts takes 256 KiB, and a table of 64-bit counts takes 512 KiB. `render_input` also stores the $n$ input tokens.

**Variants:**

- **The version in the interview:** With hash tables allowed, one pass builds a map from value to count. This takes $O(n)$ expected time. The ascending order then needs a sort of the $d$ distinct keys, which adds $O(d \log d)$.
- **Pointer and length:** `count_values_prefix` is the Python model. The real C++ is in `value_counts.hpp`, and `test_value_counts.cpp` tests it. A `uint16_t` element cannot be out of range, so the C++ loop needs no range check. An `int` pointer would need one. C++ also cannot check that the pointer really has n items behind it, so the caller must guarantee that.
- **32-bit values:** A direct table would need $2^{32}$ slots, which is 16 GiB with 32-bit counts. `count_values_32_bit` sorts the values by their low 16 bits and then by their high 16 bits. Each pass is a stable counting sort, so the second pass keeps the order of the first among equal high halves. Equal values then sit next to each other, and one scan measures the runs. Time is $O(n + U)$ and space is $O(n + U)$. In an interview, sorting with `std::sort` and measuring runs is a good simple answer.

**Follow-ups:**

1. **Weakness of a hash table:** A hash table maps many possible keys to a limited number of buckets, so different keys can share a bucket. In the worst case all keys fall into one bucket. Each operation then walks a chain of up to $d$ keys, and the whole count takes $O(nd)$ time. The average cost is constant only when the hash function spreads the keys well. An attacker who knows the hash function can choose keys that collide. There are practical costs as well. A chained table such as `std::unordered_map` follows pointers to separate nodes, which is hard on the cache. Growing the table forces a rehash, and iteration gives no sorted order.
2. **Using the bound to remove collisions:** Give each of the 65536 possible values its own slot, as the main solution does. The interviewer suggested this array. It behaves like a hash table with the identity function as its hash and one bucket for each possible key. Each update is then one array access in the worst case. The bound on the values makes this safe. A bound on the array length alone would not, because an array with the single item 70000 would index outside the table.
3. **Type of a count:** A count can reach n, so the type must hold n. With n up to $10^6$, an unsigned 32-bit integer is enough. A 16-bit count holds at most 65535. With 65536 copies of one value it wraps to 0, and the scan then treats the value as absent. If n really is below $2^{16}$, as the candidate's report says, a 16-bit count is safe and the table shrinks to 128 KiB.
4. **Many calls on small arrays:** With 50 items, clearing and scanning 65536 slots costs far more than the counting. Sort a small copy and measure runs, which takes $O(n \log n)$ time. Another choice is to keep one table between calls and a list of the values that were touched. Sort that list for the output, and reset only those slots. As a rough guide, $n \log_2 n$ passes $n + 65536$ near $n = 5700$. The real crossover depends on the machine, so I would measure it.
5. **Several threads:** Give each thread its own table and its own part of the array. No thread writes to shared data while it counts, so no lock is needed. Join the threads, add the tables slot by slot, and scan the total. With $p$ threads the time is about $O(n/p + pU)$ when one thread adds the tables, and the memory is $O(pU)$. One shared table needs atomic adds, and threads that hit the same popular value then wait for each other. This question fits the lock debugging task that came earlier in the same interview.

**Pitfalls:**

- A table of 65535 slots is one too small. The value 65535 needs index 65535, so the size must be 65536.
- In Python, a negative value silently updates a slot from the end of the list. The code raises `ValueError` instead.
- In C++, the loop `for (uint16_t v = 0; v < 65536; ++v)` never ends, because `v` wraps from 65535 to 0. Use a wider loop variable.
- In C++, a local array is not set to zero unless you write `= {}`. A large local array can also overflow a small thread stack. A `std::vector` avoids both problems.
- `sizeof(nums) / sizeof(nums[0])` does not give the length when `nums` is a pointer. Use the length that was passed in.
- Python's `dict`, `set` and `Counter` are all hash tables, so the rule bans them. The tests check results only, so check this rule yourself.
- Calling the time $O(n)$ without naming the $2^{16}$ term hides the cost for small arrays.

**Source check:** The numbered example in the source is correct. The report and the source page disagree about what is below $2^{16}$, the array length or the values. The solution uses the bound on the values, as follow-up 2 explains.

**How to say it in the interview:**

1. "I will first confirm the bound. Every value is between 0 and 65535, n can be up to a million, and the output is in ascending order."
2. "A hash map is the usual answer. Its weakness is that keys can collide, and in the worst case every lookup walks one long bucket. It also gives no sorted order."
3. "There are only 65536 possible values, so I can give each value its own slot in an array. No two values can collide, and the index order is already the output order."
4. Write the two loops while you speak. Point out the table size of 65536, the count type, and the loop variable that is wider than 16 bits.
5. "The time is O(n + 65536), and the extra memory is about 256 kilobytes with 32-bit counts. Every item must be read, so linear time is the best we can do."
6. Test the example by hand, then n = 0 and the value 65535. Close with the limits of the method: "For small arrays I would sort, and for 32-bit values I would use a radix sort."
