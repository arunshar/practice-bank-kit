# u116 solution: Letter combinations for a phone number

**Clarifying questions:**

- What should an empty input return? The source says an empty list. A list that holds one empty string is wrong.
- Can the input hold 0 or 1? The source says no, and my code raises `ValueError` for them.
- Does the order of the strings matter? The source says no.
- Do you want all the strings at once, or does the caller read them one by one?

I write $n$ for the number of digits and $P$ for the number of output strings. If $a$ digits have three letters and $b$ digits have four, then $P = 3^a 4^b \le 4^n$.

**Brute force:** Try every string of $n$ letters over the 26 letters and keep the ones that fit the digits. This costs $O(n \cdot 26^n)$ time. For $n = 4$ it tests $26^4 = 456{,}976$ strings, and at most $4^4 = 256$ of them are answers.

**Optimal approach:** Use backtracking. Keep a list `path` with the letters chosen so far. For the current digit, append one of its letters, solve the rest of the digits, and then remove that letter before you try the next one. When `path` has one letter per digit, join it and store the string. Every partial path leads to at least one answer, so the search has no dead ends.

**Why it is optimal:** The output holds $P$ different strings of $n$ letters. Writing them one letter at a time takes $n \cdot P$ steps, and the algorithm takes $O(n \cdot P)$ time.

**Complexity:** The recursion tree has one node per partial path. Each level has at least three times as many nodes as the level above it, so all levels together have fewer than $1.5 P$ nodes. Each of the $P$ leaves costs $O(n)$ for the join.

| Function | Time | Working memory beyond the output |
|---|---|---|
| `letter_combinations` | $O(n \cdot P)$ | $O(n)$ for the path and the call stack |
| `letter_combinations_without_recursion` | $O(n \cdot P)$ | $O(n \cdot P)$ for the previous layer |
| `iter_letter_combinations` | $O(n)$ setup, then $O(n)$ per string | $O(n)$ |
| `words_for_number` | $O(n + L)$ for $L$ letters in all words | $O(n + m)$ references for $m$ matches |

These bounds are for $n \ge 1$. An empty input takes $O(1)$ time in the first three functions. The bound for `words_for_number` is an expected one, because the dictionary of found words hashes them. The recursion is $n$ calls deep, and the output becomes too large long before $n$ comes near Python's limit of about 1000 calls.

**Variants:**

1. **Without recursion:** Start with a list that holds one empty string. For each digit, replace the list by every old string followed by every letter of the key. After the last digit, the list is the answer. I call each of these lists a layer.
2. **One string at a time:** Keep the index of the letter in use at each position, and step to the next string like an odometer. Increase the last position. When a position has used its last letter, reset it and move one place to the left. A recursive generator also works, but each string then passes through $n$ nested generators. `itertools.product` does the same job in real code.
3. **Known words only:** Do not expand the number. A number stands for many strings, but each word has exactly one digit string. Compare each word with the number, one letter at a time, and check the lengths first.

**Follow-ups:**

1. **Time of each version:** Both take $O(n \cdot P)$, which is $O(n \cdot 4^n)$ in the worst case. The factor $n$ is the length of each string. In the layered version, layer $i$ copies $P_i$ strings of length $i$, and the layers grow by a factor of at least 3, so the last layer dominates the sum.
2. **Working memory of each version:** The recursion keeps one path and $n$ stack frames, so it needs $O(n)$. The layered version keeps a full layer. While it builds the last layer, it still holds the previous one, which has at least a quarter and at most a third as many strings. This difference matters only when the caller does not need the whole list. If the function returns a list, the output itself takes $O(n \cdot P)$ space in both versions.
3. **Empty input without the special case:** The recursion reaches its base case at once and stores the empty path, so it returns `[""]`. The layered version also returns `[""]`, because that is its starting list. The source asks for `[]`, so both need the early return.
4. **Many numbers and one word list:** Encode each word once as its digit string, and group the words by that string in a dictionary. The build takes expected $O(L)$ time. A query then takes expected $O(n + m)$ time for $m$ matches.
5. **String at position $k$:** The letters on each key are in alphabetical order, so the list can be read as a counter with mixed bases. Start from the last digit. Take $k$ modulo the number of letters on that key to get the letter, divide $k$ by that number, and move left. This takes $n$ steps and builds no other string. Here $k$ starts at 0.

**Pitfalls:**

- Returning `[""]` for an empty input is the most common mistake.
- The keys 7 and 9 have four letters, so $3^n$ is the wrong count.
- Forgetting `path.pop()` leaves old letters in the path.
- Storing `path` itself stores one shared list. Store a joined copy.
- `str.isdigit` accepts digits of other scripts, and `int` converts many of them. Look each character up in the keypad.
- `zip` stops at the shorter input, so a missing length check lets `car` match 2273377.

**How to say it in the interview:**

1. "An empty input returns an empty list, every digit is 2 to 9, and the order is free. Is that right?"
2. "I pick one letter per digit. I append a letter, solve the rest, and remove the letter again."
3. "There are up to $4^n$ strings of length $n$, so the time is $O(n \cdot 4^n)$, and the output alone is that large."
4. Write the recursive version, then trace `"23"`. The path goes a, ad, back to a, ae, back to a, af, and then b.
5. "I can also build the list layer by layer. That version has no call stack, but it keeps a whole layer in memory, while the recursion keeps only one path."
6. "My first tests are an empty input, and the key 7, because it has four letters and not three."
