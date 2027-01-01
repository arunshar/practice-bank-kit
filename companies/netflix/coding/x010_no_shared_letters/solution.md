# x010 solution: Count pairs of names that share no letters

**Clarifying questions:**

- Do I count positions or different names? The base problem counts positions, so equal names are separate elements.
- Do you want the count or the pairs themselves? This choice changes the best possible running time.
- Which characters can appear, and does case matter? The source says a to z.
- Can a name be empty? The source says no. An empty name would be compatible with everything.
- How large is the list, and how many different letter sets do you expect?

**Brute force:** Compare every pair of names, and build a set of letters for one name to test the other. With names of up to $L$ letters this takes $O(n^2 L)$ time. One reported interviewer accepted this version, so write it quickly and then improve it.

**Optimal approach:** There are two steps, and the interview code needs only these two.

1. **Turn each name into one integer, called a bit mask:** Bit 0 stands for a, bit 1 for b, and so on up to bit 25 for z. The bit is 1 when the letter occurs in the name. Repeated letters set the same bit again, so they change nothing.
2. **Compare masks with a bitwise AND:** The result keeps only the bits that are 1 in both masks. It is 0 exactly when the names share no letter.

The key insight is that only the set of letters matters. The order and the number of copies of a letter do not. Names with the same mask are therefore interchangeable, so the code counts how many names have each mask. When masks $A$ and $B$ satisfy $A \mathbin{\&} B = 0$, they add $\text{count}(A) \cdot \text{count}(B)$ pairs.

This is the second source example:

| Name | Mask (d c b a) |
|---|---|
| `ab` | 0011 |
| `cd` | 1100 |
| `a` | 0001 |
| `bcd` | 1110 |

The AND is 0 for (ab, cd), (cd, a) and (a, bcd), so the answer is 3. The source prints 2 for this input, and I found no reading of the stated rules that gives 2. The code follows the rules and returns 3.

**Why it is optimal:** The answer depends on what is allowed to grow.

- **Correctness:** Each index pair falls into one pair of masks. Two names in one group share all their letters, and every name has at least one, so no pair inside a group counts. Pairs across two groups are all compatible or all incompatible, so the product counts them exactly once.
- **The group method is quadratic in the worst case:** Let $D$ be the number of different masks. The method tests $D(D-1)/2$ mask pairs. $D$ is at most $\min(n, 2^{26}-1)$, so it can be as large as $n$ here.
- **A fixed alphabet allows linear time in $n$:** Let $k$ be the alphabet size and $S$ the total number of letters. The method in variant 3 takes $O(S + k 2^k)$ time. For constant $k$ and names of bounded length, that is $O(n)$. No correct method can do better than linear time in the worst case. Suppose that all names are `a` and a method skips one of them. Changing the skipped name to `b` changes the answer from 0 to $n-1$, and the method would not notice.
- **A growing alphabet looks hard:** Deciding whether one compatible pair exists is the orthogonal vectors problem. A standard conjecture says that no fixed $\varepsilon > 0$ gives an $O(n^{2-\varepsilon})$ method that works for every alphabet of size $c \log n$. This is a conjecture, so I would present it as evidence and not as a proof.

**Complexity:**

| Function | Time | Extra memory |
|---|---|---|
| `count_disjoint_pairs` | $O(S + D^2)$ | $O(D)$ |
| `count_unique_name_pairs` | $O(S + D^2)$ | $O(S)$ |
| `list_unique_name_pairs` | $O(S + U^2)$ for $U$ different names | $O(S)$ plus the output |
| `count_pairs_any_characters` | $O(S + D \cdot m \cdot n / w)$ | $O(S + k n / w)$ |
| `count_pairs_small_alphabet` | $O(S + k 2^k)$ | $O(n + 2^k)$ |

Here $m$ is the largest number of different characters in one name, and $w$ is the number of bits that the machine handles in one step.

I measured these times on an Apple M4 Pro with random names:

| Test | Time |
|---|---|
| `count_disjoint_pairs`, 4,000 names of 5 to 8 letters | 0.24 s |
| `count_pairs_any_characters`, 200,000 names of 5 to 8 letters | 2.7 s |
| `count_pairs_any_characters`, 200,000 names of 1 to 50 letters | 6.4 s |
| `count_pairs_small_alphabet`, 200,000 names over 16 letters | 0.09 s |
| C++ version of the group method, 200,000 names of 5 to 8 letters | 16 s |
| C++ version of the table method with all 26 letters, same names | 0.6 s |

The C++ versions were a one-time experiment, and this folder does not keep them. The group method in Python would need roughly ten minutes for 200,000 names of this kind. That is an estimate from the quadratic growth, and I did not run it.

**Variants:**

1. **Unique pairs:** Remove repeated names first and keep the first position of each. Then run the same code. Compare the names as text at this step, because `ab` and `ba` are different names with one mask.
2. **Any characters:** Turn the table around. For each character, store one large integer whose bit $p$ says that the name at position $p$ contains it. For a name, OR the integers of its characters. The bits that stay 0 mark its partners, so one bit count replaces up to $n$ comparisons. Every pair is seen from both sides, so divide the sum by 2. An empty name sees itself as a partner, so subtract those self pairs first. This method is still quadratic in the worst case, but it handles many names per machine step. Its weak point is memory. With 200,000 names, each different character costs about 52 KB at the peak, because its byte buffer and the integer built from it exist at the same time. So 26 letters need about 1.4 MB, but 20,000 different characters would need about 1 GB. In that case I would build the integers for one block of positions at a time and add up the counts.
3. **Small alphabet:** The partners of a name are the names whose letters all lie inside the complement of its mask. Build a table over all $2^k$ letter sets that says how many names lie inside each set. Start with the count of each exact mask. Then process one letter at a time, and add the entry without that letter to the entry with it. This is called the sum over subsets method. Each different mask then needs one lookup. Subtract the self pairs of empty names and divide by 2.

**Follow-ups:**

1. **Make each check cheaper:** Use the bit masks above, which is also what the reported interviewer suggested. Building the masks takes $O(S)$ time once, and each check becomes one AND of two small integers. Another reported interviewer doubted the idea, so show the four masks above and work through one AND by hand.
2. **Reach about $O(n \log n)$:** Say first that sorting the masks does not solve it, because compatible masks need not be near each other in sorted order. Then offer the table method, which is linear in $n$ for a fixed alphabet. For 26 letters the table has $2^{26}$ entries, about 67 million. That takes 256 MiB with 4-byte counters and about 870 million additions. This is practical in C++ and too slow in plain Python. For an alphabet that grows with $n$, mention the conjecture above. You can also ask which method the interviewer has in mind, since no commenter in the source found one.
3. **Characters beyond a to z:** Python integers have no fixed width, so a map from each character to its own bit is enough for the group method. In Java or C++, use a bitset with one bit per character in use. If you hash the characters into a fixed number of bits, an AND of 0 proves that two names are compatible. A nonzero AND may come from two different characters with the same hash, so check those pairs exactly. Agree on case folding and Unicode normalization before you compare.
4. **Print every pair:** The output itself can be quadratic. With half of the names `a` and half `b`, there are $n^2/4$ pairs. No method can print that many pairs in $O(n \log n)$ time, so offer a count, a page of results or a generator.
5. **Names arrive one at a time:** Keep the count per mask. For a new name, add the counts of all stored masks whose AND with it is 0, and then store it. Each arrival costs $O(D)$ time after its mask is built. With a small alphabet, a table of the counts inside each set gives one lookup per arrival, but each arrival must then update every superset of the new mask.
6. **Testing:** Run the first example, then one name, equal names, anagrams, the letters a and z, and a name with all 26 letters. After that, compare the fast version with the brute force on small random lists. A reported candidate said that all code had to run and that the interviewer asked about edge cases. Another candidate did not finish this part and still advanced, and that candidate said that communication mattered a lot.

**Pitfalls:**

- In Python, `mask_a & mask_b == 0` works because `&` binds tighter than `==`. In C++ and Java it does not, so write `(a & b) == 0` there.
- Do not drop repeated names in the base problem. The input `a a b b b` has 6 pairs, and the unique reading gives 1.
- Do not add 1 per pair of masks. Multiply the two group sizes.
- The count can pass the 32-bit range. With 100,000 names `a` and 100,000 names `b`, the answer is $10^{10}$, so use a 64-bit integer in C++ or Java.
- Upper case letters break code that shifts by `ord(ch) - 97`. A negative shift raises an error in Python, and it is undefined behavior in C++.
- Do not promise $O(n \log n)$ for the group method. It is quadratic when most masks differ.

**How to say it in the interview:**

1. "I will confirm the rule first. I count positions, so two equal names are two elements, and the names use only a to z."
2. "The direct solution compares every pair of names. I can write it in a minute, and I will keep it as a check for the faster version."
3. "Only the set of letters matters. I will store it as 26 bits in one integer, and two names are compatible when the AND of their integers is 0."
4. "Many names can share one mask, so I group them and multiply the group sizes. I will trace `ab cd a bcd` by hand, and I get 3."
5. "This is quadratic in the number of different masks. For a fixed alphabet, a table over all letter sets makes it linear in the number of names, but the table has 67 million entries."
6. "I will now run the examples, the edge cases and a random comparison with the direct solution."
