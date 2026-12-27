# f066: Reverse a string in place, solution

The source gives only a title and keywords, and one keyword is two pointers. The other keyword is stack, and it most likely belongs to the minimum stack question from the same report (f067).

**Clarifying questions:**

- Do I get a mutable list of characters, or an immutable string?
- Should I change the input and return nothing, or return a new string?
- Is one list item one character, or can the text be raw UTF-8 bytes?
- May I use built-in helpers such as `list.reverse()`? I expect the answer to be no.

**Brute force:** Push every character onto a stack, and then pop them back into positions $0, 1, 2, \ldots$ of the list. The last character pushed comes out first, so the order is reversed. This takes $O(n)$ time and $O(n)$ extra memory, so it breaks the memory rule.

**Optimal approach:** The character at index $i$ belongs at index $n - 1 - i$, and the character there belongs at index $i$. The two characters only need to trade places, so one swap puts both of them in their final position.

1. Set `left` to the first index and `right` to the last index.
2. While `left < right`, swap the two characters, move `left` up by one and move `right` down by one.
3. Stop when the two indices meet or cross. In a list of odd length they meet at the middle character, which is already in place.

The loop invariant proves that this is correct. Every position outside `left..right` holds its final character, and every position inside still holds its original one. Each swap keeps this true, and at the end at most one position is left inside.

For `["f", "l", "a", "k", "e"]`, the first swap gives `e l a k f` and the second gives `e k a l f`. Both indices are then 2, so the loop stops.

**Why it is optimal:** Take a list whose characters are all different. Reversal must change every position except the middle one of an odd length, which is $2\lfloor n/2 \rfloor$ positions. Each one needs at least one write, so any method that changes the list needs $\Omega(n)$ time. One swap changes at most two positions, so a method built on swaps needs at least $\lfloor n/2 \rfloor$ of them. This loop uses exactly that many. The extra memory is two indices, which is $O(1)$.

**Complexity:**

| Function | Time | Extra memory |
|---|---|---|
| `reverse_string` | $O(n)$, with $\lfloor n/2 \rfloor$ swaps | $O(1)$ |
| `reverse_range` | $O(\text{stop} - \text{start})$ | $O(1)$ |
| `rotate_left` | $O(n)$, with at most $n$ swaps | $O(1)$ |
| `reverse_utf8` | $O(n)$ for $n$ bytes | $O(1)$, with one block of fixed size for the check |

**Variants:**

1. **Part of the list:** `reverse_range` runs the same loop from `start` to `stop - 1`. It checks the bounds first, because a negative index in Python would silently count from the end.
2. **Rotation:** Split the list into $A$, the first $k$ characters, and $B$, the rest. Reverse $A$, reverse $B$, and then reverse the whole list. Reversing a joined list also swaps the order of its parts, so the result is $B$ followed by $A$. Reduce $k$ modulo $n$ first, and handle $n = 0$ before that step.
3. **UTF-8 bytes:** Reverse all the bytes. The characters are now in the right order, but the bytes inside each one are backwards. Scan once and reverse each character again. A continuation byte has the form `10xxxxxx`, so the first byte of any other form ends the current character. The code checks the whole buffer before it changes anything, so bad input leaves the buffer untouched.

**Follow-ups:**

1. **Immutable strings:** A Python `str` cannot change, so the work needs a new string and $O(n)$ memory. In real code I would write `text[::-1]`. In an interview I can convert with `list(text)`, run the loop, and join the result.
2. **Visible characters:** A list of code points is not enough. The letter `e` followed by a combining accent is two code points, and a plain reversal puts the accent before its letter. Some emoji are several code points held together by joiners. I would split the text into grapheme clusters with a library that follows the Unicode rules, and then reverse the clusters. The method for UTF-8 bytes also works here: reverse everything, and then reverse each cluster again.
3. **A large file:** For a single-byte encoding, read one block from the front and one from the back. Reverse each block in memory and write it to the other block's place, then move both positions inward. When the part left in the middle is at most two blocks long, read it whole, reverse it and write it back. This uses $O(B)$ memory and $O(n/B)$ block transfers for block size $B$. A crash in the middle leaves a half-reversed file, so I would write a new file and rename it when there is enough disk space.
4. **Many threads:** The swaps touch separate pairs, so each thread can take its own range of `left` values with no locks. The gain is limited by memory bandwidth, because each step does very little computation. In standard CPython the global interpreter lock stops threads from running this loop in parallel. I would measure before I add threads.
5. **Linked list:** A singly linked list has no cheap step backward, so the index loop does not fit. Walk the list once and point each node at the node before it. This takes $O(n)$ time and $O(1)$ extra memory.

**Pitfalls:**

- Running the loop over all $n$ positions swaps each pair twice and restores the original list.
- `chars = chars[::-1]` only gives a new list to the local name, so the caller sees no change. `chars[:] = chars[::-1]` changes the caller's list, but it builds an $O(n)$ copy.
- A recursive version uses $O(n)$ stack memory. It also reaches Python's default recursion limit of 1000 on a list of a few thousand characters.
- In C++, `size_t right = n - 1` wraps to a huge number when $n = 0$, so check for the empty string first. In C, do not swap the ending zero byte.
- Reversing raw UTF-8 bytes without the second pass breaks every character that is longer than one byte.

**How to say it in the interview:**

1. "I will confirm that the input is a mutable list of characters, that I change it in place, and that extra memory must be constant."
2. "A stack would reverse it in linear time, but it needs linear memory."
3. "The characters at index i and index n minus 1 minus i trade places, so I can swap from both ends and move inward."
4. "I stop when the indices meet, so an odd middle character stays put. Lengths zero and one never enter the loop."
5. "I will run it on an even length, an odd length, one character and an empty list."
6. "This takes n over 2 swaps and two indices. If the text is Unicode, I would ask what counts as a character."
