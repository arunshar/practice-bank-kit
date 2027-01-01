# g120: Count the ways to spell a word with chemical element symbols

**Clarifying questions:**

- Does case matter? The example answers this. `Physics` is spelled with `H`, so case must be ignored.
- Do you pass me the symbols, or may I fix the table in the code? I take them as an argument, which also makes testing easier.
- Do you want the number of ways, or only whether one exists? The source asks for the number.
- What is the answer for an empty word? I return 1, for the spelling with no symbols.

**Brute force:** A word of $n$ letters has $n - 1$ gaps, and each gap is cut or not cut. Try all $2^{n-1}$ choices and check every piece. This costs $O(n \cdot 2^n)$. The tests use it as the check.

**Optimal approach:** The number of ways to finish the word depends only on the position, and not on the symbols used before it. Write `ways[i]` for the count of spellings of the part of the word that starts at index `i`.

1. Set `ways[n] = 1`, because nothing is left to spell.
2. Go from right to left. For each symbol length, which is 1 or 2, add `ways[i + length]` when the letters from `i` to `i + length` form a symbol.
3. Return `ways[0]`.

For `physics`, the values are as follows.

| i | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| letter | p | h | y | s | i | c | s | end |
| `ways[i]` | 4 | 4 | 4 | 4 | 2 | 2 | 1 | 1 |

At index 3, `S` adds `ways[4] = 2` and `Si` adds `ways[5] = 2`. At index 5, `C` adds `ways[6] = 1` and `Cs` adds `ways[7] = 1`.

**Why it is correct:** Every spelling of the rest of the word starts with exactly one symbol. Spellings with first symbols of different lengths are different, so their counts add up. By induction from the right end, every entry is right.

**Why it is optimal:** Take a word of $n$ letters `h`. It has one spelling. If any letter becomes `q`, the count becomes 0. A correct method must therefore read all $n$ letters, so the time is $\Omega(n)$ in the word length.

**Complexity:** Let $S$ be the total number of letters in the symbols.

- **Time:** Building the set takes $O(S)$. Each index tries two lengths, so the word takes $O(n)$ set lookups and additions. The total is $O(S + n)$ in the usual expected sense for a hash set.
- **Longer symbols:** With symbols of up to $L$ letters, each index tries up to $L$ lengths and copies up to $L$ letters for each. The total is then $O(S + nL^2)$.
- **Space:** The set and the table take $O(S + n)$.
- **Large numbers:** The bounds count one addition as one step. The count can have about $0.69n$ bits, so additions become slower for very long words.

The source quotes $O(n)$ time and space, which leaves out the symbol set.

**Variants:**

1. **Case must match:** Run the same method without changing the case. With real symbols, the answer is 0 or 1. Each symbol has exactly one capital letter, and it comes first, so the capital letters of the word fix every cut. This is another sign that the source ignores case, because its answer is 4.

**Follow-ups:**

1. **List the spellings:** First go from right to left and keep, for each index, only the symbols after which the rest can be finished. Then walk these choices from the left with a stack. Each path leads to at least one spelling, so no work is wasted on dead ends. With $K$ spellings, the walk takes $O(nK)$ time, and the spellings together hold $nK$ letters. The code uses a stack, so a word of 5000 letters does not reach the recursion limit.
2. **Letters one at a time:** The same count also works from the left. The number of spellings of the first $i$ letters is the sum over the symbols that end at letter $i$. Only the last two counts and the last two letters are needed. Each letter takes $O(1)$ time for symbols of one or two letters, and the memory beyond the symbol set is $O(1)$ numbers.
3. **Size of the count:** With two lengths, the count is at most `ways(n - 1) + ways(n - 2)`, which is the Fibonacci rule. The word `cscscs...` reaches this bound, because `C`, `S`, `Cs` and `Sc` are all symbols. The count for 91 letters still fits in a signed 64-bit integer, and the count for 92 letters does not. Python integers grow as needed. In C++ or Java, I would ask for the answer modulo a given number.
4. **Each element at most once:** The position alone is no longer enough, because the symbols used before now matter. `CoC` has the spellings `C O C` and `Co C`, and only the second one is left. I would use backtracking with a set of used symbols, which can take exponential time. The 118 symbols have 222 letters in total, so a longer word has no such spelling.
5. **Many words:** Put the symbols in lower case into a set once, and then count each word in time linear in its length. The set is only read, so many threads can share it. The letters J and Q appear in no symbol, so a word with one of them gives 0 at once.

**Pitfalls:**

- **Returning true or false:** The question asks for the number of ways. Starting from `ways[n] = 1` and adding gives it.
- **Comparing `si` with `Si`:** Change the symbols and the word to the same case before the first lookup.
- **Taking the longest symbol first:** A greedy choice finds at most one spelling. The word `hos` has three, which are `H O S`, `H Os` and `Ho S`.
- **Plain recursion without a memo:** It solves the same suffix many times. On `cscs...` the work grows like the Fibonacci numbers.
- **Going past the end:** In Python, `word[i:i + 2]` at the last letter gives one letter and no error. That letter may be a symbol, so the code must check that the end is inside the word.
- **Unicode letters:** In Python, `lower()` turns the Kelvin sign into the ASCII letter `k`. The code rejects all characters outside the ASCII letters.

**How to say it in the interview:**

1. "The example uses `H` for the small `h`, so I will ignore case. Is that right?"
2. "At any position, the symbols before it do not matter. I need only the number of ways to finish from there."
3. "So `ways[i]` is the sum over a one-letter and a two-letter symbol at `i`, and `ways[n]` is one."
4. "I will trace `physics` from the right. I expect 2 at the `c`, 4 at the `s` before `i`, and 4 at the start."
5. "The time is linear in the word plus the symbol table. I can also reduce the table to two numbers."
6. "I will test a word with no spelling, one spelling and several, and the empty word."
