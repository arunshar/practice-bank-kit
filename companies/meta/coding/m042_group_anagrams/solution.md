# m042 solution: Group anagrams

**Clarifying questions:**

- Does the order of groups, or the order inside a group, matter? The source says no for the base problem.
- Which characters can appear? I accept any character in the base version. I ask whether the input is only `a` to `z`, because that allows a cheaper method.
- Are uppercase and lowercase letters the same? I treat them as different.
- Can strings repeat or be empty? I keep every repeat, and all empty strings form one group.
- How many strings are there, and how long can one be? The answer decides which key I use.

I write $n$ for the number of strings, $k$ for the longest length, and $N$ for the total number of characters.

**Brute force:** Keep a list of groups. Compare each new string with the first member of every group, and count characters to test whether the two are anagrams. There can be $n$ groups, so this makes up to $n(n-1)/2$ comparisons of $O(k)$ each. The time is $O(n^2 k)$.

**Optimal approach:** Give every string a key that is equal for two strings exactly when they are anagrams. Then one pass with a hash map from key to group finishes the job. The key insight is that a good key removes all pairwise comparisons.

There are two standard keys:

1. **Sorted string:** Sorting puts the characters in one fixed order, so "eat", "tea" and "ate" all become "aet". It works for any characters and takes one line. It costs $O(k \log k)$ per string.
2. **Letter counts:** For `a` to `z`, count each letter in an array of 26 slots and use the array as a tuple. It costs $O(k + 26)$ per string. Two strings are anagrams exactly when all 26 counts agree, so this key is exact too.

For the source example, "eat" opens the group "aet" and "tea" joins it. Then "tan" opens "ant", "ate" joins "aet", "nat" joins "ant", and "bat" opens "abt". The three groups match the expected output.

`group_anagrams` uses the sorted key because it is short and accepts every character. `group_lowercase_anagrams` uses the count key. The source advises knowing both and choosing the count tuple under time pressure.

**Why it is optimal:** Any correct deterministic algorithm must read every character when $n \ge 2$ and $k \ge 1$. Take $n$ copies of the string "aaa...a" with length $k$, so the right answer is one group. Suppose the algorithm skips one character. Change that character to "b", and the right answer becomes two groups. The algorithm sees the same data and gives the same output shape, so it is wrong on one of the two inputs. This proves a lower bound of $\Omega(nk)$. The count key matches it in expected time, because 26 is a constant. The sorted key is a factor of $\log k$ above it.

**Complexity:**

| Function | Expected time | Extra memory besides the output |
|---|---|---|
| `group_anagrams` | $O(n k \log k)$ | $O(N)$ for the keys |
| `group_lowercase_anagrams` | $O(n(k + 26))$ | $O(26n)$ for the keys |
| `group_anagrams_by_size` | base cost plus $O(g \log g)$ for $g$ groups | base cost plus $O(g)$ |
| `group_chunked_words` | $O(N + n)$ plus the number of pieces | $O(\min(k, A))$ per word, for $A$ distinct characters |

The times are expected values because they rely on hash map lookups. Hashing or comparing a key costs time proportional to its size, and that cost is already included.

**Variants:**

1. **Largest group first:** `group_anagrams_by_size` sorts the finished groups by length in descending order. Python's sort is stable even with `reverse=True`, so equal sizes keep their first-seen order. Sorting in ascending order and then reversing the list would flip the ties.
2. **Lowercase letters only:** `group_lowercase_anagrams` uses the 26 counts. The range check matters because `ord(char) - ord("a")` is negative for "Z", and a negative index silently writes to the wrong end of a Python list.
3. **Strings that arrive in pieces:** `group_chunked_words` updates counts piece by piece and never holds a whole word. The key is a frozenset of (character, count) pairs, because the order in which characters first appear must not matter. Sorting would need the whole word in memory.

**Follow-ups:**

1. **Groups by size:** Sort the group lists by length. This adds $O(g \log g)$ time, where $g \le n$. Group sizes are integers from 1 to $n$, so a bucket for each size would do it in $O(n)$. I would write the one-line sort, because grouping usually costs more. If only the largest few groups are needed, a heap of size $m$ takes $O(g \log m)$.
2. **Very large k:** Switch from sorting to counting, which drops the $\log k$ factor and keeps each key at 26 numbers. The count key is not better for every length, because it pays for 26 slots even on short words. I timed the key step alone in Python 3.14 on one laptop with random lowercase words. For length 5, sorting took about 0.2 microseconds and the counting loop took 0.3 to 0.4. For length 1,000,000, sorting took about 90 milliseconds and the loop took 30 to 45. If a string does not fit in memory, count it in pieces as in variant 3.
3. **Unicode text:** The 26-slot array no longer works. Use the sorted string, or a map of character counts turned into a frozenset. One visible character can also have two encodings, such as a single "é" or "e" plus an accent mark. I would ask whether to normalize the text to NFC first. Letters built from several code points may need to be split into grapheme clusters, which the standard library does not do.
4. **Prime products:** Unique factorization makes the product an exact key when integers are unbounded. The product grows to $O(k)$ bits, so multiplying one letter at a time costs $O(k^2)$ bit operations on a long string. In a fixed 64-bit integer the product overflows, and two different groups can then get the same key. Counts are simpler and safer.
5. **Many machines:** Each machine computes the key of its own strings and sends each string to machine `hash(key) mod m`. All anagrams then meet on one machine, which groups them locally. The hash must be the same on every machine, and Python's built-in string hash is randomized for each process, so I would use a fixed hash function. One very common key can overload a machine. To handle that, I would let several machines hold parts of that group and join the parts at the end.
6. **Stream with queries:** Keep the hash map from key to group alive. Adding a word computes its key and appends to one group. A query computes the key and returns that group. Each costs $O(k + 26)$ expected with the count key, plus the size of the returned group. If memory is tight, store word ids or only group sizes.

**Pitfalls:**

- A Python list cannot be a dictionary key, so the counts must become a tuple.
- Joining counts as text without a separator causes false matches. Counts of 1 and 11 give "111", and so do counts of 11 and 1.
- A set of letters is a wrong key, because "aab" and "abb" have the same letters.
- `sorted(word)` returns a list, so it needs `"".join(...)` or `tuple(...)` before it can be a key.
- `itertools.groupby` joins only neighbors, so it fails unless the words are first sorted by key.
- Calling the sorted version $O(nk)$ leaves out the $\log k$ factor.

**How to say it in the interview:**

1. "I need to group strings that have the same characters with the same counts. Can I return groups in any order, and is the input only lowercase letters?"
2. "Comparing every pair costs $O(n^2 k)$. I would rather give each string a key that all its anagrams share."
3. "The sorted string works as a key and costs $O(k \log k)$. With 26 letters, a tuple of counts costs $O(k)$, so I will use that."
4. "I make one pass, append each word to the list for its key, and return the lists."
5. "I will trace the example, then check an empty string, a repeated word, and "aab" against "abb"."
6. "If you want the largest groups first, I sort the lists by length. That adds $O(g \log g)$ for $g$ groups."
