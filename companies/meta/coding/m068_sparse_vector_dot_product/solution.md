# m068 solution: Dot product of two sparse vectors

**Clarifying questions:**

- Are the two vectors guaranteed to have the same length? The source says yes, and I raise an error otherwise.
- Will one stored vector be used in many dot products? If so, the cost of building the stored form is shared across them.
- Can one vector be much denser than the other? This decides which vector I loop over.
- Can values be negative? They can, so a result of 0 does not prove that the vectors share no position.
- Do the vectors arrive as full lists or already as index and value pairs? The base problem gives full lists.

**Brute force:** Keep both full lists and add `nums1[i] * nums2[i]` for every $i$. This takes $O(n)$ time per query and $O(1)$ extra memory. With $n = 10^5$ and only ten nonzero entries, almost all of that work multiplies by zero.

**Optimal approach:** I store each vector as a hash map from index to nonzero value.

A position adds to the sum only when both entries are nonzero. So every useful position appears in the smaller map, and I can ignore every index that is missing from it.

1. Build the map once by scanning the list and keeping the nonzero values.
2. For a query, pick the map with fewer entries.
3. For each index and value in it, look up the index in the other map. A missing index counts as 0.
4. Add the products.

For the source example, the maps are `{0: 1, 3: 2, 4: 3}` and `{1: 3, 3: 4}`. I loop over the second map. Index 1 is missing from the first map, and index 3 gives $4 \cdot 2 = 8$. The answer is 8, which agrees with the source.

**Why it is optimal:** Let $k_1$ and $k_2$ be the nonzero counts, with $k_1 \le k_2$.

- **Query:** Consider inputs where every nonzero index of the sparser vector is also nonzero in the other one. Suppose an algorithm skips the value at one of those $k_1$ indices. Changing that value changes the answer, because its partner is not zero, and the algorithm cannot notice. So $\Omega(k_1)$ time is needed in the worst case, and the hash map meets this bound in expectation.
- **Building:** The stored form must work with any later partner. If the build skips position $i$, a partner that is 1 at $i$ and 0 elsewhere gives a wrong answer for some input. So the build needs $\Omega(n)$ time, and one scan meets that bound.

**Complexity:** Here $k_1 \le k_2$ are the nonzero counts of the two vectors and $k$ is the count for one vector.

| Operation | Time | Extra memory |
|---|---|---|
| `SparseVector(nums)` | $O(n)$ expected | $O(k)$ stored |
| `SparseVector.dot_product` | $O(k_1)$ expected | $O(1)$ |
| `SparseVector.dot_product_dense` | $O(k)$ | $O(1)$ |
| `TupleVector(length, pairs)` with $p$ pairs | $O(p \log p)$ | $O(p)$ |
| `TupleVector.from_dense` | $O(n)$ | $O(k)$ stored |
| `TupleVector.dot_product` | $O(\min(k_1 + k_2,\ k_1 \log k_2))$ for $k_2 \ge 2$ | $O(1)$ |
| `multiply_matrices` | $O(mr + rn + mn + F)$ | $O(r + \text{nonzeros of } b)$ plus the output |

The word "expected" assumes that hash lookups take constant time on average. `from_dense` stays linear because Python's sort takes linear time on input that is already in order. In the last row, $a$ is $m \times r$ and $b$ is $r \times n$. $F$ is the number of nonzero products $a_{ik} b_{kj}$.

**Variants:**

- **Tuples only:** I keep `(index, value)` tuples sorted by index. Two methods work on this form.
  - **Two pointers:** I walk both lists together and advance the pointer with the smaller index. When the indices match, I add the product and advance both. This takes $O(k_1 + k_2)$ time.
  - **Binary search:** I loop over the shorter list and search the longer list for each index. This takes $O(k_1 \log k_2)$ time. It is the answer that the source reports. Each search can start where the last one stopped, because the indices increase.
  - **Choice:** The code estimates both costs and takes the cheaper method. Two pointers win when the counts are similar, and binary search wins when one list is much shorter.
- **One dense vector:** I loop over the sparse map and read the other list directly by index. The dense vector needs no conversion, and each lookup is an array read.
- **Matrix product:** Row $i$ of the result is the sum over $k$ of $a_{ik}$ times row $k$ of $b$. I first list the nonzero entries of each row of $b$. Then I skip every zero $a_{ik}$ and add only nonzero products. A matrix times a vector is the case where $b$ has one column.

**Follow-ups:**

1. **One very sparse vector and one dense vector:** Loop over the sparse one and look up each index in the other. The cost depends only on the smaller nonzero count. If the dense vector is already a list, I index into it and skip the hash map.
2. **Tuples without hash maps:** Sort the tuples by index. Use binary search from the sparser side when the sizes are very different, and two pointers when they are similar. A refinement is galloping search. It doubles its step from the last position and then does a binary search inside the last step. It takes $O(k_1 \log(1 + k_2 / k_1) + k_1)$ time, so one method covers both cases.
3. **When the sparse form is worse:** Each stored entry needs an index as well as a value, and a hash map adds its own overhead. A plain array also reads memory in order and can use vector instructions. So a dense array can win on both memory and speed when many entries are nonzero. I would measure the break-even density on real data.
4. **Changing one entry:** With a hash map, I set the new value, or delete the key when the new value is 0. Both take $O(1)$ expected time. With sorted tuples, an insertion can shift $O(k)$ entries. For many updates I would keep a small buffer of changes and merge it from time to time.
5. **One query against millions of vectors:** I would build an inverted index, which maps each position to a list of `(vector id, value)` entries. A query reads only the lists for its own nonzero positions and adds the products into a score per vector. Vectors that share no position with the query are never touched. To split the work over machines, each machine holds a subset of the vectors, and the results are merged at the end.
6. **Number sizes:** One product can reach $10^8$, and $10^5$ of them can reach $10^{13}$. That does not fit in 32 bits, so C++ needs `long long` and Java needs `long`. The product must also be widened before the addition if the limits on the values grow. Python integers do not overflow.

**Pitfalls:**

- Looping over the denser vector gives the right answer but loses the speed. Swap first.
- Storing zeros by accident makes the "sparse" form as large as the input.
- In the two-pointer method, both pointers must advance after a match.
- The binary search must handle an index that is larger than every index in the long list.
- A negative index in a pair silently reads from the end of a Python list. The constructor rejects it.
- The build is $O(n)$, so building both vectors for a single query is no faster than brute force overall. The gain comes from reuse, or from input that already arrives as pairs.

**Source notes:** The source solution uses the same hash map method. It makes one recursive call to swap the vectors, and I swap two local names. The matrix variant had only a title and keywords in the source, so its contract and example are mine.

**How to say it in the interview:**

1. "I will confirm that the lengths match and ask whether one vector may be much denser than the other."
2. "The direct sum is $O(n)$ per query, and most of it multiplies by zero."
3. "Only positions that are nonzero in both vectors matter. So I will store index to value for the nonzero entries and loop over the smaller map."
4. "Let me write the class, then trace the example. Only index 3 is shared, so the result is 2 times 4, which is 8."
5. "The build is $O(n)$ once. Each query takes expected time proportional to the smaller nonzero count. I would test all zeros, no shared index, negative values and one position."
6. "Without hash maps, I would keep sorted tuples. I would use two pointers for similar sizes and binary search when one list is much shorter."
