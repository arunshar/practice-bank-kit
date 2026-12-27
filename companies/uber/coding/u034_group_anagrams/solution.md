# u034: solution

Here $N$ is the number of strings, $K$ is the length of the longest one, $L$ is the total number of characters, $G$ is the number of groups, and $A = 26$ is the alphabet size. The source example is correct, and the tests include it.

**Clarifying questions:**

- Are all characters lowercase English letters, or can any text appear?
- Can there be empty strings or duplicates, and do I keep every copy?
- Does the output order matter?
- How many strings are there, and how long can one be?
- Does the input fit in memory? This prepares the follow-up on large data.

**Brute force:** Compare each string with one member of every group found so far. One comparison counts characters and costs $O(K)$ expected time. There can be $N$ groups, so the total is $O(N^2 K)$. With $N = 100000$ different strings this is about $5 \cdot 10^9$ comparisons, which is too slow.

The usual first improvement is `group_anagrams_baseline`. It sorts the characters of each string and uses the result as a hash map key. That costs $O(NK \log K)$ time.

**Optimal approach:** The key insight is that anagrams differ only in order, and letter counts ignore order. Two strings are anagrams exactly when their 26 letter counts are equal. The counts are therefore a perfect key, and one scan of the string produces them.

1. Make a list of 26 zeros for the string.
2. Scan the string and add 1 to the slot of each letter.
3. Turn the list into a tuple, because a dict key must be hashable.
4. Append the string to the list stored under that key.
5. Sort each list, and then sort the lists by their first string. Only the judged output needs this step.

For `eat` the slots of a, e and t hold 1. The strings `tea` and `ate` give the same tuple, so all three share a list. The string `tan` has an n in place of the e, so it goes elsewhere.

**Why it is optimal:** Take $N \ge 2$ copies of the string that repeats the letter `a` $K$ times, with $K \ge 1$. The correct answer is one group. Suppose an algorithm leaves one character unread. Changing that character to `b` puts its string in a different group, but the algorithm sees the same data and gives the same answer. It is wrong in one of the two cases. So it must read all $L = NK$ characters of this input, and the worst case needs $\Omega(L)$ time. The grouping step takes $O(L + AN)$ expected time. For a fixed alphabet and strings that are not empty, this is $O(L)$ and meets the bound. This argument covers the grouping only, and I make no such claim for the sorted output.

**Complexity:** Hash map times are expected.

| Step | Time | Extra space |
|---|---|---|
| Grouping with counts | $O(L + AN)$ | $O(N + AG)$ |
| Grouping with sorted strings | $O(NK \log K)$ | $O(N + L)$ in the worst case |
| Sorting the output | $O((L + N) \log N)$ | $O(N)$ |

- **The 26-slot cost:** The source page gives $O(L)$ for the grouping. That leaves out the 26 slots per string, which matter when strings are short. With $A$ fixed and empty strings allowed, the exact form is $O(L + N)$.
- **The sorting cost:** The source page gives $O(L + N \log N)$ with the output sort. That treats one string comparison as constant time. A comparison may read a shared prefix of up to $K$ letters. One level of a merge sort reads at most $O(L + N)$ characters, which gives the bound in the table.

**Variants:**

1. **Text input and output:** `solve_text` reads the count, reads that many lines, and prints with `json.dumps`. Empty strings make this harder than it looks, because they are blank lines. The page's sample code calls `splitlines()`, so for the text `2`, newline, `a`, newline it silently drops the final empty string. My reader accepts this case and raises an error when more lines are missing.
2. **Any characters:** A list with one slot per Unicode code point would need 1,114,112 slots. `group_anagrams_any_text` stores only the characters that occur, as a frozen set of (character, count) pairs. I would also ask what a character means. The letter é can be one code point or two, so I would agree on a normal form such as NFC and apply `unicodedata.normalize` first. Case folding is a separate product decision.
3. **Compare with a simple version:** I timed the full functions once with Python 3.14, on random letters a to z. Both inputs have 1,000,000 characters.

   | Input | Counts | Sorted string | Any characters |
   |---|---|---|---|
   | 100,000 strings of 10 letters | 101 ms | 74 ms | 290 ms |
   | 10,000 strings of 100 letters | 41 ms | 48 ms | 64 ms |

   The built-in sort runs in C, and my counting loop runs in Python. Counting has the better growth rate, but strings here have at most 100 letters. The sorted key is a fair practical choice at this size, and I would say so.

**Follow-ups:**

1. **Space:** The extra space is $O(N + AG)$. The output lists hold $N$ references, and each group stores one key of 26 counts. In the worst case every string is its own group, so $G = N$ and the keys take $O(AN)$, which is $O(N)$ for a fixed alphabet. The input strings take $O(L)$ more if you count them, so the total is $O(L + N)$.
   - **Constants:** On Python 3.14 a tuple of 26 items takes 256 bytes, so 100,000 groups need about 26 MB for the keys. The strings have at most 100 letters, so each count fits in one byte. The key `bytes(counts)` then takes 59 bytes and works the same way. It raises an error for a count above 255, so it depends on the length limit.
2. **Very large data:** I would first ask what is large. The stated limits fit easily on one machine. The approach then depends on two cases.
   - **Input larger than memory, one machine:** `group_large_file` reads the file as a stream and writes each string into one of $P$ temporary files, chosen by a hash of its key. All anagrams have the same key, so they land in the same file. Then it loads one file at a time, groups it as before, writes the groups and frees the memory. The data is written once and read twice. Peak memory is about the size of the largest part plus $P$ write buffers. Choose $P$ so that one part fits well inside memory, and stay below the limit on open files.
   - **Many machines:** This is the same idea as a shuffle. Each worker computes keys next to its data and sends each string to the machine given by the hash of the key. Each machine then finishes its groups alone. The hash must be the same in every process. Python randomizes string hashes per process, so the code uses `zlib.crc32`.
   - **Skew:** One very common key can overload a machine or a file, and a larger $P$ does not split a single key. If only group sizes are needed, count locally and send partial sums. If many strings are exact copies, send (string, count) pairs. Otherwise add a small random suffix to the hot key and accept that its group is stored in several pieces.
   - **Sorted output:** The function writes groups in any order. A global order needs one more external merge sort on the first string of each group.
   - **Failures:** Workers write to a temporary location and rename the result when they finish, so a retry does not leave duplicates. The bank's code does not do this for the output file.
3. **Live input:** `LiveAnagramGroups` keeps the same hash map between calls. An add costs $O(k)$ expected time for a string of length $k$. A query costs $O(k)$ plus the size of the answer, because it returns a copy. The query uses `get`, so asking about an unknown string does not create an empty group.
4. **Product of primes:** Exact products work, because every integer above 1 has one prime factorization. The trouble is their size. With the primes 2 to 101, ten letters `z` give $101^{10}$, which exceeds $2^{64}$. A 64-bit integer keeps the product modulo $2^{64}$, so different strings can collide. For example, 64 letters `a` contribute $2^{64}$, which becomes 0. Then 64 letters `a` plus `b` and 64 letters `a` plus `c` get the same key and are wrongly grouped. Python integers do not overflow, but the product of 100 letters can need 666 bits, and each multiplication gets slower.

**Pitfalls:**

- A list cannot be a dict key. Convert the counts to a tuple.
- The set of letters is not enough, because `aab` and `abb` have the same set.
- Joined digits need a separator. The counts $(1, 11)$ and $(11, 1)$ both read `111` without one.
- `ord(char) - ord("a")` is negative for uppercase letters, and Python then counts at the wrong end of the list. Check the range.
- The first string seen in a group may not be its smallest. Sort inside each group before you sort the groups.
- Blank lines are real empty strings in the text format, so do not strip or skip them.
- In the large-file version, a variable that still holds the last part keeps that memory alive while the next part loads.

**How to say it in the interview:**

1. "Two strings are anagrams when their letter counts match. May I assume lowercase English letters, and does the output order matter?"
2. "I need a key that is the same for all anagrams. A sorted copy of each string works, and it costs $O(NK \log K)$ in total."
3. "Counts carry the same information, so I will scan each string once and use a tuple of 26 counts as the key. That is linear in the input size for a fixed alphabet."
4. "Let me write it with a dict from the key to a list of strings, and then trace `eat`, `tan`, `tea` and an empty string."
5. "The extra space is one reference per string plus 26 counts per group. The worst case is when every string is its own group."
6. "For data that does not fit in memory, I would partition the strings by a stable hash of the key. Each partition holds complete groups, so I can finish them one at a time or on separate machines. I would watch for one very common key."
