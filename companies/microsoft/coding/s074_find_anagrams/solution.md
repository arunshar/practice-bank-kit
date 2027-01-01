# s074: solution

Here $n$ is the number of words, $k$ is the length of the longest string, $T$ is the total number of characters in the words and the target, and $A = 26$ is the alphabet size. The source example is correct, and the code reproduces it.

**Clarifying questions:**

- Are all words lowercase English letters, or can I see other characters?
- Does a word that equals the target count as a match?
- Do I keep duplicates, and is the output in input order?
- Is there one target, or will many targets arrive for the same list?
- Do you want whole words from a list, or matches inside one long text? The source shows signs of both forms, so this question matters.

**Brute force:** For each word, cross off its letters one at a time in a copy of the target. One word costs up to $O(k^2)$, so the list costs $O(nk^2)$. A better first version sorts the letters of the target and of every word, and then compares. Sorting costs $O(nk \log k)$ in total.

**Optimal approach:** The key insight is that an anagram changes only the order of the letters. The count of each letter stays the same, so the 26 counts describe the whole anagram group. One scan of a word gives these counts.

1. Make a list of 26 zeros, and add 1 to the slot of each letter in the word.
2. Turn the list into a tuple. A tuple is hashable, so it can also serve as a hash map key.
3. Compute the key of the target once.
4. Go through the words in order and keep each word whose key equals the target key.

For `listen` and `silent`, the slots for e, i, l, n, s and t hold 1 and all other slots hold 0. The word `google` has a 2 in the slots for g and o, so its key differs.

**Why it is optimal:** Take a list of $n$ copies of the word that repeats `a` $m$ times, and use the same word as the target. The correct answer is the whole list. Suppose an algorithm leaves one character unread in this input. If we change that character to `b`, the correct answer changes, but the algorithm sees the same data and gives the old answer. So a correct algorithm must read all $T$ characters of this input, and the worst case needs $\Omega(T)$ time. The count key meets this bound when the alphabet has a fixed size and the words are not empty.

**Complexity:**

| Function | Time | Extra space beyond the input and output |
|---|---|---|
| `find_anagrams` | $O(T + nA)$, which is $O(T)$ for non-empty words and fixed $A$ | $O(A)$ for keys, plus $O(n)$ references for the checked copy |
| `solve_text` | $O(T + nA)$ | $O(T + n)$ for the lines |
| `find_anagram_starts` | $O(N + M)$ expected for a text of length $N$ and a target of length $M$ | one count per distinct target character |
| `find_anagrams_any` | $O(T + n)$ expected | $O(n)$ references for the checked copy, plus one count per distinct character of a word and of the target |
| `AnagramIndex` | $O(T + nA)$ expected to build, and $O(M + A)$ expected plus the answer size per query | $O(A)$ per group, plus $n$ references |

**Variants:**

1. **Matches inside one long text:** `find_anagram_starts` slides a window with the length of the target over the text. It keeps `need[c]`, which is the count of `c` in the target minus its count in the window. It also keeps the number of target characters whose need is not zero. Each step adds one character and removes one, so it costs $O(1)$ expected time. When every need is zero, the window holds all $M$ target characters. The window never holds more than $M$ characters, so it holds nothing else and it is a match. Rebuilding the key for every window would cost $O(NM)$.
2. **Any characters:** A fixed list with one slot for each of the 1,114,112 Unicode code points would waste memory. `find_anagrams_any` counts only the characters that occur. A `Counter` is not hashable, so use `frozenset(Counter(word).items())` when you need a hash map key.
3. **Many targets, one list:** `AnagramIndex` groups the words by key once, in a hash map. Each target then needs one key and one lookup. Here the hashable key pays off. Tuple equality also settles hash collisions, because the map compares full keys.

**Follow-ups:**

1. **Which keys could you use:**

   | Key | Cost per word of length $k$ | Comment |
   |---|---|---|
   | Sorted letters | $O(k \log k)$ | It is the shortest code, and it works for any characters. |
   | Tuple of 26 counts | $O(k + A)$ | It is linear and exact, but it needs a known alphabet. |
   | Set of (character, count) pairs | $O(k)$ expected | It works for any characters, with a larger constant. |
   | One packed integer | $O(k + A)$ while the integer fits a few machine words | It is exact only when every field is wide enough. |
   | Product of primes | $O(k)$ for a fixed-size integer | It is wrong after overflow. |

   I timed this code once with Python 3.14 on random letters. The sorting version in the table is a one-line list comprehension with `sorted`, and it skips the input checks.

   | Input | 26 counts | Sorted letters | `Counter` |
   |---|---|---|---|
   | 20,000 words of 8 letters | 16.7 ms | 6.9 ms | 26.1 ms |
   | 200 words of 1,000 letters | 12.1 ms | 18.3 ms | 6.5 ms |
   | 2 words of 100,000 letters | 16.4 ms | 18.0 ms | 10.3 ms |

   Sorting wins for short words here, because it runs in C and my counting loop runs in Python. I would say so in the interview, and still give the linear key as the main answer.
2. **One integer as the key:** `integer_key` is safe. It gives each letter a field of $w$ bits, where $w$ is the bit length of the longest word's length. A count then never spills into the next field. The key has $26w$ bits, so a 64-bit integer allows only $w = 2$, which covers words of up to 3 letters. `prime_product` is not safe. Exact products are unique, because every integer above 1 has one prime factorization. But ten letters `z` already exceed $2^{64}$, and reduced products collide. Modulo $2^{64}$, 64 letters `a` followed by `b` and 64 letters `a` followed by `c` both give 0. Modulo $10^9 + 7$, `orttt` and `acekvy` both give 26130830. The tests check both cases.
3. **Do you need a hash map:** No. One target needs only equality between two keys, so `find_anagrams` never hashes anything. A hash map helps when there are many targets or when you must return all groups.
4. **Skip work:** Words of a different length cannot match, so compare lengths first. You can also stop counting when a letter goes above its count in the target. Both checks keep the same worst case. The base function does not skip words, because the assumptions say that it checks every character. In an interview with trusted input, I would add the length check.
5. **The list does not fit in memory:** Read the words one at a time, compare each key with the target key, and write matches at once. The state is one key of 26 counts plus the current word. With several machines, send the target key to all of them and give each one a part of the file. Join the outputs in the order of the parts to keep the input order.
6. **Case and accents:** That is a product decision, so I would ask. To ignore case, apply `casefold` to both sides before the key. For accents, the letter é can be one code point or two, so I would first apply one normal form such as NFC with `unicodedata.normalize`. Return the original words, not the changed ones.

**Pitfalls:**

- A set of letters is not enough, because `aab` and `abb` have the same set.
- A list cannot be a hash map key, so convert the counts to a tuple.
- `ord(char) - ord("a")` is negative for uppercase letters. Python would then count from the end of the list without an error, so check the range.
- If you join the counts into a string, use a separator. The counts $(1, 11)$ and $(11, 1)$ both read `111` without one.
- The target is the last line of the text input. Do not treat it as one more list word.
- When nothing matches, the program still prints one empty line.
- In the window variant, remove the character that leaves before you test for a match.

**How to say it in the interview:**

1. "I will confirm the task first. I return whole words from the list, in input order, with duplicates, and the words hold only a to z. Is that right?"
2. "Two words are anagrams when their letter counts match. Sorting each word gives a valid key in $O(k \log k)$."
3. "Counting is linear. I will use a tuple of 26 counts, because a tuple is hashable and it compares exactly."
4. "I compute the target key once and keep each word whose key is equal. Let me write it and trace `listen`, `google` and `enlist`."
5. "The total time is $O(T)$ for $T$ characters, and I must read every character in the worst case, so this is the best order of growth."
6. "If many targets arrive, I store the words in a hash map by this key. For matches inside a long text, I slide a window and update the counts. I would avoid a product of primes, because it overflows and collides."
