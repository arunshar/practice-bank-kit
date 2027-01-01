# b081: Valid parentheses with a wildcard, solution

The report gives the base task, the listing follow-up and the request to write and run your own tests. The variants and the other follow-ups are practice choices, and `question.md` labels them.

**Clarifying questions:**

1. A star can be `(`, `)` or nothing, so it stands for at most one bracket. Is that right? The reported task says so.
2. Is the empty string valid? I assume yes.
3. Can other bracket types or other characters appear? I assume that they cannot, and I raise an error when they do.
4. Do you want only true or false, or also the strings? I start with true or false.
5. For the listing, in which order do you want the strings? The task asks for distinct strings and names no order, so I return them sorted.
6. Can this editor run code? The reported round expected it. Other ByteDance reports say that the Lark editor has no run button, so ask before you plan your time.

**Brute force:** Try all three meanings of every star and check each result with a counter. With $s$ stars there are $3^s$ results, and each check costs $O(n)$. The total is $O(3^s \cdot n)$ time and $O(n)$ space for the current string. A table over position and balance removes the repeated work and costs $O(n^2)$ time.

**Optimal approach:** The balance is the number of `(` minus the number of `)` read so far. A string is valid when its balance never goes below zero and ends at zero. The stars create several possible balances, and the key insight is that these balances form one unbroken range. So two integers, `low` and `high`, describe all of them.

1. Start with `low = high = 0`.
2. For `(`, add 1 to both values. For `)`, subtract 1 from both.
3. For `*`, subtract 1 from `low` and add 1 to `high`.
4. If `high` is below zero, return `False`, because every choice has already failed.
5. If `low` is below zero, set it to zero, because those choices have failed and the others remain.
6. At the end, return `True` exactly when `low` is zero.

The range has no gaps for this reason. Suppose that the possible balances are exactly the integers from `low` to `high`. A bracket moves the whole range by one step. A star gives the union of the range moved down, kept in place and moved up, and that union is again an unbroken range. Removing the negative values cuts off only the lower end. The range at the start is the single value zero, so the claim holds after every character.

This trace shows `"(*))"`:

| Character | Range after the step | Comment |
|---|---|---|
| start | 0 to 0 | Nothing has been read. |
| `(` | 1 to 1 | There is one open bracket. |
| `*` | 0 to 2 | The star closes, does nothing or opens. |
| `)` | 0 to 1 | The raw range is -1 to 1, and the value -1 is dropped. |
| `)` | 0 to 0 | The raw range is -1 to 0. Zero remains, so the answer is `True`. |

**Why it is optimal:**

- **Time:** Take the valid input `()()...()`, which has no star. Suppose that an algorithm skips one character of it. Replace that character with the opposite bracket. The two bracket counts now differ, so the new string is invalid, but the algorithm sees the same data and gives the same answer. So any correct algorithm reads all $n$ characters of this input, and $\Omega(n)$ time is needed in the worst case. The scan matches this bound.
- **Space for one pass:** Consider the prefixes that hold 0, 1, 2 and up to $m$ opening brackets. The suffix with exactly $k$ closing brackets makes only the prefix with $k$ opening brackets valid. So a one-pass algorithm needs $m+1$ different memory states, which takes at least $\log_2(m+1)$ bits. Two counters use $O(\log n)$ bits, so they match this bound up to a constant factor.

**Complexity:** The base solution takes $O(n)$ time and $O(1)$ extra space, counting each integer as one word.

| Function | Time | Extra space |
|---|---|---|
| `checkValidString`, `can_be_valid_stream` | $O(n)$ | $O(1)$ |
| `can_be_valid_two_stacks`, `shortest_valid_string` | $O(n)$ | $O(n)$ |
| `count_assignments` | $O(n^2)$ additions | $O(n)$ counters |
| `can_be_valid_multi_type` | $O(n^3)$ | $O(n^2)$ |
| `list_valid_strings_backtracking` | $O(n + n \cdot A + n \cdot K \log K)$ with the final sort | $O(n + n \cdot K)$ with the output |
| `iter_valid_strings` | $O(n)$ setup, then $O(n^2)$ for each string | $O(n^2)$ |
| `allValidStrings` | $O(n + n^2 \cdot K)$ | $O(n^2 + n \cdot K)$ with the output |

Here $A$ is the number of choices that work, and $K$ is the number of different valid strings.

**Variants:**

1. **Return one string:** `shortest_valid_string` uses two stacks of indices, one for `(` and one for stars.
   - A `)` takes a real `(` when one is open. Otherwise it takes a star, which becomes `(`. If neither exists, the answer is `None`.
   - After the scan, each remaining `(` takes a star to its right, which becomes `)`. The unused stars become nothing.
   - The result is as short as possible. Without the stars, the matching leaves $a$ closing brackets and $b$ opening brackets unmatched. Adding one bracket reduces $a + b$ by at most 1, so at least $a + b$ stars are needed. The method uses exactly that many.
2. **Count the choices:** `count_assignments` stores the number of ways to reach each balance and updates the list for every character. For 20 stars it returns 50,852,019, while there are only 23,714 different strings.
3. **Several bracket types:** Two counters are not enough, because the order of the open types matters. `can_be_valid_multi_type` asks the question for every substring `text[i:j]`.
   - If the first character is a star, it can act as nothing, and the answer for `text[i+1:j]` decides.
   - Otherwise the first character opens a pair that closes at some index `k`. The part inside the pair and the part after it must both be valid.
   - Two stars never need to form a pair, because both can act as nothing.
4. **Input in chunks:** `can_be_valid_stream` keeps the two integers between chunks, so chunk boundaries do not matter. It stops reading when `high` falls below zero.

**Follow-ups:**

1. **List every valid string:** First I say that the list can grow exponentially with the number of stars. The source says that interviewers expect this remark and a word about pruning, and that plain backtracking is enough.
   - The simple version gives each star three branches: `(`, `)` and nothing. It keeps the running balance, leaves a branch when the balance is negative, and puts each finished string with balance zero into a set.
   - That version is correct, but it can still walk through many branches that never finish. `list_valid_strings_backtracking` adds a second prune.
   - Before the search, I go through the text from right to left. For each index I store the range of balances from which the rest of the text can still end valid. This is the same range argument in reverse.
   - Then a depth-first search tries the meanings of each star. It leaves a branch when the balance is outside the stored range. Every branch that it enters therefore ends in a valid string.
   - Different choices can give equal strings. For example, `"***"` has 4 valid choices and 2 different strings. `list_valid_strings_backtracking` uses a set to remove the repeats, and it sorts at the end.
   - Its recursion depth is $n$, so a text of about 1,000 characters raises `RecursionError` in Python. `allValidStrings` gives the same result with its own stack.
2. **Output size:** The list can be exponential. For $n$ stars, the output is every valid string of length at most $n$, so the count is $\sum_{k=0}^{\lfloor n/2 \rfloor} C_k$, where $C_k$ is the Catalan number. Any method that writes the full list needs at least that much time.
   - `iter_valid_strings` is a generator, so the caller can stop early or write to a file.
   - It searches over output prefixes. For each prefix it stores every input position that could have produced it, so equal strings share one branch and no set of results is needed.
   - Every branch leads to an output, so at most $O(n)$ steps lie between two outputs. Each step costs $O(n)$, which gives $O(n^2)$ time for each string.
3. **The low value:** A balance below zero means that some `)` has nothing to close, and later characters cannot repair it. Those choices must be dropped, and the smallest balance that is still allowed is zero. The input `"*)("` breaks the code without this step. The raw low values are -1, -2 and -1, so a final test such as `low <= 0` would accept it. The correct low values are 0, 0 and 1, so the answer is `False`. The source names the opposite failure on `"(*))"`. Its raw low value ends at -2, so a final test `low == 0` without this step rejects a valid string.
4. **Two stacks:** `can_be_valid_two_stacks` uses the same matching as variant 1.
   - Matching a `)` with a real `(` first is safe. Suppose that a solution agrees with this method on every earlier `)`, but it matches the current `)` with a star. Then the open `(` is closed by a later `)` or by another star. Match the current `)` with that `(` instead. The first star can now take the later `)`, or both stars can act as nothing. The new solution is still valid, and it agrees with the method for one more `)`.
   - The choice of star does not matter when a `)` needs one. At that moment no `(` is open, so every `(` that stays open until the end lies to the right of all the stars seen so far. Those stars could not close it.
   - The indices matter in the last step, because a star before the `(` cannot close it. The input `"*("` tests this rule.
5. **Testing:** The source suggests five kinds of cases: empty, only stars, balanced, deeply unbalanced and mixed. It also suggests a small helper that checks a finished string. This block is short enough to type in the interview, and it passes with `solution.py`.

   ```python
   def validate(text):
       depth = 0
       for char in text:
           depth += 1 if char == "(" else -1
           if depth < 0:
               return False
       return depth == 0

   cases = {"": [""], "**": ["", "()"], "(())()": ["(())()"],
            "(((((((*": [], "(*)(*": ["()()"]}
   for text, strings in cases.items():
       assert checkValidString(text) == bool(strings), text
       assert sorted(allValidStrings(text)) == strings, text
       assert all(validate(s) for s in strings), text
   print("all cases pass")
   ```

   With more time, I would add these cases.
   - One star and one pair test the smallest inputs.
   - `"(*)"`, `"(*))"` and `"((*)"` use all three meanings of a star.
   - `"*("` and `"*)("` test that a star on the left cannot close a bracket on its right.
   - `")*"` tests an early failure.
   - All 3,280 strings of length 0 to 7 can be compared with the brute force.
   - A string of 100,000 characters tests speed and depth.

**Pitfalls:**

- Leaving out the step that raises `low` to zero accepts `"*)("` when the final test is `low <= 0`. When the final test is `low == 0`, it rejects valid inputs such as `"*"` and `"(*))"`.
- Testing only that the number of stars covers the difference between the bracket counts ignores the order. It accepts `"*("`.
- In the two-stack method, comparing only the stack sizes at the end also accepts `"*("`.
- Returning the choices without removing repeats lists `"()"` three times for `"***"`.
- Pruning only when the balance is negative is correct, but it can search an exponential number of dead branches. The input of 60 stars followed by `(` shows this.
- `None` and `""` are different answers in variant 1, so a truth test such as `if not result` is wrong.
- The answer from the two counters does not extend to several bracket types. For `"(*]"` the brackets balance by count, but the types do not match.

**How to say it in the interview:**

1. "I will assume that a star is one opening bracket, one closing bracket or nothing, and that the empty string is valid. Is that right?"
2. "Brute force tries three meanings for each star, which is exponential. I only need to know which balances are possible."
3. "The possible balances form one unbroken range, so I can store just the lowest and the highest value."
4. "If the highest value falls below zero, I return false. If the lowest value falls below zero, I raise it to zero, because those choices have already failed."
5. "At the end the string is valid if the lowest value is zero. That is one pass, linear time and constant space."
6. "I will now write five cases and run them: empty, only stars, balanced, deeply unbalanced and mixed."
7. "To list all the strings, I backtrack over the stars. The list itself can grow exponentially with the number of stars, so the running time can too."
8. "I prune when the balance is negative and use a set for equal strings. If you want more, I can compute from the right which balances can still finish, so the search never goes deeper into a dead branch."
