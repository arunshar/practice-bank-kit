# p146: solution

The statement, Examples 1 to 3 and the limits come from the source. The variants and the follow-ups are practice additions. The code is adapted from the ByteDance bank (b005), which holds the same task.

**Clarifying questions:**

1. Which bracket types can appear? The source names round, square and curly brackets.
2. Is the empty string valid? The source never sends one, and I assume yes.
3. Can other characters appear, and should I reject them or skip them? The source says no. I make them invalid.
4. How long is the string, and how deep can the nesting go? At 10,000 characters a valid string can nest 5,000 deep, so I use a loop.
5. Do you want only true or false, or also the position of the error?

**Brute force:** A valid string that is not empty contains an adjacent pair such as `()`, because the first closing bracket sits right after the bracket that it closes. Deleting that pair does not change whether the string is valid. So we can delete adjacent pairs until nothing changes, and the string is valid when nothing is left. Each pass costs $O(n)$. A fully nested string such as `((()))` loses only one pair per pass, so the total is $O(n^2)$ time and $O(n)$ space.

**Optimal approach:** Only the most recent open bracket can be closed next. A stack gives that bracket in $O(1)$ time.

1. Scan the string once from left to right.
2. For an opening bracket, push the closing bracket that it will need.
3. For any other character, pop the stack and compare. The string is invalid if the stack is empty or the popped value is different.
4. At the end, the string is valid only if the stack is empty.

Pushing the needed closing bracket keeps the code short, because one comparison covers both the wrong type and a character that is not a bracket. This trace shows Example 3, `"[(])"`:

| Step | Character | Stack after the step | Action |
|---|---|---|---|
| 1 | `[` | `]` | Push `]`. |
| 2 | `(` | `]` `)` | Push `)`. |
| 3 | `]` | `]` | Pop `)`, which is not `]`, so return `False`. |

**Why it is optimal:**

- **Time:** Any correct algorithm must read every character of a valid string. Suppose it skips one character. Change that character from an opening bracket to a closing one, or the other way around. The numbers of opening and closing brackets are now different, so the new string is invalid. The algorithm sees the same data and still answers valid, which is wrong. So $n$ reads are needed on a valid string, and the scan matches this bound.
- **Space for one pass:** Take any two different strings of $k$ opening brackets chosen from `(` and `[`. The suffix that closes the first string makes it valid, but it makes the second string invalid. So a one-pass algorithm must be in a different memory state after each of the $2^k$ strings. That needs at least $k$ bits, and $k$ can be $n/2$. A one-pass method therefore needs $\Omega(n)$ bits in the worst case.
- **Limit of the space argument:** It covers only one-pass methods. A method that can move back in the string needs only a few counters, as follow-up 3 shows. The version here then costs $O(n^2)$ time.

**Complexity:** The time is $O(n)$, because each character is pushed at most once and popped at most once. The extra space is $O(d)$, where $d$ is the largest number of brackets open at once. In the worst case $d = n$, for example when every character is an opening bracket.

**Variants:**

1. **Round brackets only:** With one type, every item on the stack is the same, so the stack height is enough. `is_valid_round_only` keeps one counter. It fails when the counter drops below zero, and it also fails when the counter is not zero at the end. It takes $O(n)$ time and $O(1)$ extra space. One counter per type does not work for several types, because `"[(])"` would pass.
2. **Brackets inside other text:** `is_valid_ignoring_text` skips characters that are not brackets, in $O(n)$ time. It treats a bracket inside a quoted string as a real bracket, so `print(')')` fails. A real code checker needs a tokenizer first.
3. **Custom bracket types:** `is_valid_with_pairs` takes the table as an argument. It rejects a table where one character has two roles. With `|` as both the opening and the closing bracket, the scan could not tell which one it sees. For a table of $p$ pairs the time is $O(n + p)$ on average, because both the table and the set of seen characters are hash tables.

**Follow-ups:**

1. **Error position:** `first_error` stores the indices of the open brackets on the stack. A bad character is reported at its own index, with one of three kinds: not a bracket, nothing to close, or wrong type. If the scan finishes with open brackets, the function reports the leftmost one, which is the bottom of the stack. Some tools report the innermost one, so I would ask which the user wants. It takes $O(n)$ time and $O(d)$ space.
2. **Input in chunks:** `is_valid_stream` keeps the stack between chunks, so a pair can span a boundary. Memory is one chunk plus the nesting depth, and the file length does not matter by itself. The function stops at the first error, which saves reading. For untrusted input I would also set a maximum depth, because a file of only opening brackets would fill the memory.
3. **Constant extra memory:** `is_valid_constant_space` keeps a count of open brackets and does not store them. For each closing bracket it walks left and counts depth without looking at types, until the depth returns to zero. That position holds the partner, because the stack method pairs the same two positions and its height does not depend on types either. The function then compares the two types. It uses a few integers and takes $O(n^2)$ time in the worst case, such as a fully nested string. In a language with mutable strings, the front of the input array can also serve as the stack. That gives $O(n)$ time but destroys the input.
4. **Parallel check:** This part has no code in `solution.py`. Each worker reduces its chunk with a stack. Every matched pair disappears, and a pair of different types proves that the whole string is invalid. The rest has the form "closing brackets, then opening brackets". To merge two neighboring results, match the open brackets of the left one against the closing brackets of the right one, starting from the inside. The brackets that remain form a result of the same shape. The merge is associative, so the results can be combined in a tree as long as the order is kept. The string is valid when the final result is empty. A deeply nested string shrinks very little, so the merges can still handle $O(n)$ data.
5. **Testing:** I would run one test for each way to fail and one for each valid shape.
   - The valid shapes are the empty string, one pair, side-by-side pairs and nested pairs.
   - `"(]"` tests the wrong type, and `"[(])"` tests crossed pairs.
   - `"("` and `"(()"` test the check at the end.
   - `")"` and `"())"` test a closing bracket on an empty stack.
   - `"(a)"` tests the rule for other characters.
   - A string with 100,000 nested pairs tests depth and speed.
   - Random strings against the brute force can find a case that I did not think of. Most random strings are invalid, so I also build valid strings and change one character.

**Pitfalls:**

- Returning `True` at the end without checking the stack accepts `"("`.
- Popping without checking for an empty stack crashes on `")"`.
- Counting each type separately accepts `"[(])"`.
- Testing `ch in "([{"` is a substring test in Python. It is correct for one character, but a dictionary lookup states the intent better.
- A recursive solution can raise `RecursionError` on deep nesting, because Python's default limit is 1000.
- An odd length proves that the string is invalid in the base problem. That shortcut is wrong when other characters are skipped.

**How to say it in the interview:**

1. "The string holds only the three bracket types, and I will treat an empty string as valid. Is that right?"
2. "Only the most recent open bracket can be closed next, so I will use a stack."
3. "When I see an opening bracket, I push the closing bracket that it needs. When I see anything else, it must equal the value that I pop."
4. "The string fails in three ways: the stack is empty at a closing bracket, the type is wrong, or something is still open at the end."
5. "Each character is pushed and popped at most once, so the time is $O(n)$. The space is $O(n)$ in the worst case."
6. "Now I will run the tests: valid shapes first, then one test for each way to fail, then a deep string."
