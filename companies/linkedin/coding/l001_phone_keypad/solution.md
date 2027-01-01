# l001 solution: Phone keypad

**Clarifying questions:**

- Do you want every letter string, or only the known words that match? This decides between the two forms.
- Does a word have to use the whole number, or can it match only the first digits?
- Is there one query, or many queries against the same word list?
- What should happen for 0 and 1, for capital letters and for repeated words?
- Does the output order matter?

I write $n$ for the number of digits, $W$ for the number of words, $L$ for the total number of letters in the words, and $k$ for the number of matches.

**Brute force:**

- **Form A:** Try every string of $n$ letters from the whole alphabet and keep the ones that match the digits. With 26 letters this costs $O(n \cdot 26^n)$.
- **Form B:** Generate every letter string for the number, then keep the ones that are in a set of known words. Building the set costs expected $O(L)$ and the strings cost up to $O(n \cdot 4^n)$, so the total is up to $O(L + n \cdot 4^n)$. This method ignores how small the dictionary is. A 10-digit number already gives between $3^{10} = 59{,}049$ and $4^{10} = 1{,}048{,}576$ strings. The source names this as the weaker answer.

**Optimal approach:**

- **Form A:** Use backtracking. Choose a letter for the first digit, then for the second, and record the string when every digit has a letter. Every partial string leads to at least one full answer, so no work is thrown away. The code in `solution.py` keeps the current choices in a list and moves to the next string like an odometer. This avoids recursion.
- **Form B:** Turn the question around. A number can stand for many strings, but a word maps to exactly one number. So encode the words and never expand the number. For one query, skip words of the wrong length and compare the others letter by letter. For many queries, encode each word once and group the words by that digit string, which is called the signature. A query is then one dictionary lookup.

This short recursive form of Form A is the one to write on a whiteboard. Its depth is $n$, so Python's default recursion limit of 1000 applies. It also skips the check for invalid digits, so `"203"` raises `KeyError` here. Say that you would check the digits first and raise `ValueError`, as `solution.py` does.

```python
def letter_combinations(digits):
    if not digits:
        return []
    result, path = [], []

    def extend(i):
        if i == len(digits):
            result.append("".join(path))
            return
        for letter in KEYPAD[int(digits[i])]:
            path.append(letter)
            extend(i + 1)
            path.pop()

    extend(0)
    return result
```

**Why it is optimal:**

- **Form A:** Let $P$ be the product of the number of letters on each pressed key. The answer holds $P$ different strings of length $n$, so writing it takes at least $n \cdot P$ steps. The algorithm takes $O(n \cdot P)$, which matches.
- **Form B, one query:** Suppose that all $W$ words have length $n$ and all of them match. Assume that a correct algorithm skips one letter. We could change that letter to one from a different key, and the algorithm would still return the old word, which is now wrong. So it must read all $L$ letters in this case. The same argument with one matching word shows that it must read all $n$ digits. The one-pass solution costs $O(n + L)$ in the worst case, so it matches this bound.
- **Form B, many queries:** A query has to read its $n$ digits and list its $k$ words, so $O(n + k)$ is the best possible for a query that matches.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `letter_combinations` | $O(n \cdot 3^a 4^b)$ | $O(n)$ besides the output |
| `words_for_number` | $O(n + W + n \cdot m)$ | $O(k)$ references |
| `KeypadDirectory` build | expected $O(L)$ | $O(L)$ |
| `KeypadDirectory.lookup` | expected $O(n + k)$ | $O(k)$ |
| `TypeaheadDirectory` build | expected $O(L)$ | $O(L)$ nodes and references |
| `TypeaheadDirectory.suggest` | expected $O(p + r)$ | $O(r)$ |
| `SharedKeypadDirectory` update | expected $O(L)$ | $O(L)$ for the new snapshot |

Here $a$ counts the digits with three letters and $b$ counts the digits 7 and 9, which have four. The value $m$ is the number of words of length $n$, $p$ is the number of typed digits, and $r$ is the number of returned words. The word "expected" is there because these bounds rely on hashing. Building the letter map adds a constant 26 steps on the standard keypad.

**Variants:**

1. **JSON input:** `answer_request` parses the object, calls the one-query function and prints the array. A phone number that arrives as a JSON number is refused, because its leading zeros are already gone.
2. **Many queries:** `KeypadDirectory` groups words by signature. For a single query the direct comparison is better, because it stores no index.
3. **Suggestions while typing:** `TypeaheadDirectory` is a trie over digits. Each node keeps the words that pass through it in first-seen order, so a query walks $p$ nodes and copies the first `limit` words. A lighter design stores a word only at its last node and walks the subtree at query time. That design uses less memory and makes short inputs slow. In a real product each node would keep only its top few words by score.
4. **Shared by threads:** `SharedKeypadDirectory` publishes immutable snapshots. Follow-up 5 explains it.

**Follow-ups:**

1. **Time complexity:** Form A costs $O(n \cdot 4^n)$ in the worst case, and the tight form is $O(n \cdot 3^a 4^b)$. The factor $n$ is the cost of building each string. Form B costs expected $O(L)$ to build and $O(n + k)$ for each query.
2. **Repeated queries:** Build the signature index once at startup. With $Q$ queries the total falls from $Q$ passes over the word list to one pass plus the size of the queries and their answers. A result cache on top gives little here, because a cache lookup hashes the same digits as the index lookup. A cache helps when an answer needs extra work, such as ranking or a remote call.
3. **Constrained dictionary:** The panel was collapsed, so this is my reading of the title. If the dictionary is small, encoding its words is far cheaper than expanding the number, and this is the reason for the signature idea. If the task requires generating letters, walk a trie of the known words and stop as soon as the current letters start no word. If the dictionary does not fit in memory, write (signature, word) pairs to a file sorted by signature and find a number by binary search, or split the pairs across machines by a hash of the signature.
4. **Other keypads:** The keypad is an argument, so another language is only another map. The encoding step does not change. Text needs care, because one visible letter can be stored as one code point or as a base letter plus an accent. Normalize the words and the keypad to the same form, for example NFC, and agree on case folding before encoding. Some letters stay as several code points even after NFC, and then the map needs keys that are longer than one code point. Keep one index per keypad, because the same word can have different signatures.
5. **Thread safety:**
   - **Lookups:** An index that never changes after it is built needs no lock for reading, as long as it is published safely.
   - **Updates:** Build a complete new index on the side and then swap one reference to it. Readers that already hold the old snapshot finish on it. Writers hold a lock from reading the old words until publishing the new ones, because otherwise two writers can start from the same list and one update is lost.
   - **Several reads in one request:** Read the reference once and use it for the whole request, as `lookup_many` does.
   - **Publishing:** In CPython a single attribute read or write is atomic. In Java the field should be `volatile` or an `AtomicReference`.
   - **ConcurrentHashMap:** It makes each single call safe, but "check, then update" is two calls. Use `computeIfAbsent` or `compute` for such steps, and store immutable lists as values. It also gives no consistent view across several keys during an update.
   - **Caching:** A thread can compute a result from the old dictionary and store it after the update. Put the version in the cache key, or let each snapshot own its cache so that both disappear together. Give the cache a size limit and guard its check-then-insert step with a lock.
   - **Frequent updates:** A full rebuild costs $O(L)$ each time. Collect updates into batches first. If that is not enough, split the index by signature and replace only the parts that changed.

**Pitfalls:**

- Form A with an empty input must return `[]`. The plain recursion returns `[""]` without the early check.
- The keys 7 and 9 have four letters, so the formula $3^n$ is wrong.
- `zip` stops at the shorter input, so a missing length check makes `car` match 2273377.
- `str.isdigit` accepts characters such as a superscript two. Compare with the ten ASCII digits.
- Returning the stored group itself lets a caller change the index. Return a copy.
- An integer phone number loses its leading zeros.
- A second problem often shares the hour, so pace matters. The source suggests that you can write Form A from memory in under five minutes.

The four source examples are correct, and all of them are in the tests.

**How to say it in the interview:**

1. "Let me check which form you want. Do I list every letter string, or do I filter a list of known words?"
2. "For all strings I use backtracking, with one position per digit. The output has $3^a 4^b$ strings of length $n$, so the time is that product times $n$, and no algorithm can beat the output size."
3. "For known words I avoid generating strings. One number means many strings, but each word has exactly one digit signature, so I encode the words."
4. "For one query I compare directly. For many queries I group the words by signature, build once in $O(L)$, and answer each query in $O(n + k)$."
5. "I will trace 228 with cat, bat, act and cab. The first three encode to 228 and cab encodes to 222, so I return three words."
6. "If threads share this, I keep each index immutable and swap in a new one on update. If you want suggestions while typing, I move from the hash map to a trie over digits."
