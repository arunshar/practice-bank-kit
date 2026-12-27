# i060: Count and Say, solution

**Clarifying questions:**

- Is term 1 the string `"1"`, and is the numbering 1-based?
- What is the largest $n$? The common form stops at 30, and the source states no limit.
- Should I return one term, or print every term up to $n$?
- Does the sequence always start at `"1"`, or can the start be any digit string?

**Brute force:** The direct method starts at `"1"` and applies one description step $n-1$ times. A careless version copies the whole output on every append. One step that produces $L$ characters then costs up to $O(L^2)$.

**Optimal approach:** Keep only the current term. Scan it once, group equal neighbors into runs, and collect the pieces in a list. Join the list at the end of the step. The key insight is that a term depends only on the term before it, so nothing older needs to be stored. In Python, `itertools.groupby` returns exactly these runs.

```text
term = "1"
repeat n-1 times:
    term = for each run in term: (run length) + (digit)
```

**Why it is optimal:** The answer has $L_n$ characters, so a method that returns the whole string needs at least $L_n$ steps to write it. Building term $n$ this way costs $O(L_1 + L_2 + \dots + L_n)$. John Conway showed that the lengths grow by a factor of about $1.3036$ per term in the long run. A sum that grows geometrically is at most a constant times its last item, so the total is $O(L_n)$. I quote Conway's result and do not prove it here.

**Complexity:** Time is $O(\sum_{i \le n} L_i)$, which is $O(L_n)$ by the result above. Extra memory is $O(L_n)$ for the current and the next term. A simple bound is $L_{i+1} \le 2 L_i$ in this sequence, because each run has at least one digit and produces two characters. For $n = 30$ the length is 4462.

**Variants:**

- **One description:** `say` runs a single step and checks that the input holds only ASCII digits.
- **Another start:** `term_from` runs the same loop from any seed. A seed can hold a run of 10 or more, and then the count has two or more digits.
- **One character at a time:** `iter_term` chains $n-1$ lazy description stages. Each stage keeps only its current run. In this sequence a run has at most 3 digits, so memory is $O(n)$. Reading a whole term still takes time in proportion to the total length produced by all the stages.

Bank question i059 works from the decoding direction and lists every encoding of a string. It is a separate question.

**Follow-ups:**

1. **Which digits appear:** Only `1`, `2` and `3` appear. A term after the first is a list of pairs (count, digit), and neighboring pairs have different digits. Suppose four equal digits $d$ stand in a row. If they start at a pair boundary, two neighboring pairs are both $(d, d)$, so they share a digit. If they start in the middle of a pair, that pair has digit $d$ and the next pair is $(d, d)$, so again two neighbors share a digit. Both cases are contradictions, so every run has length at most 3. Term 1 holds only `1`, and induction then gives the claim for every term.
2. **Growth:** In this sequence one step at most doubles the length. In the long run the factor is about $1.3036$ (Conway's result). The length is therefore exponential in $n$, so returning the whole string takes exponential time in $n$.
3. **A start that never changes:** `"22"` describes itself, because it is two 2s.
4. **Going back:** For a term after the first in this sequence, yes. Every count is one digit, so the string splits into pairs, and each pair expands to its run. For an arbitrary seed with long runs, the answer may not be unique. For example, `"1211"` describes `"21"`, and it also describes a run of 121 ones.
5. **Tests:** I would check $n = 1$, the first few terms by hand, and the largest $n$. I would check that the last run is written, that a run of length 3 is counted fully, and that bad values of $n$ are rejected. I would compare the step function with a regular-expression version on random strings.

**Pitfalls:**

- The last run is easy to lose when the piece is written only on a change of digit.
- Writing the digit before the count gives a different sequence.
- The loop runs $n-1$ times, and running it $n$ times returns the next term.
- Converting a term to an integer is wasteful, and recent Python versions limit very long conversions.
- `str.isdigit` accepts non-ASCII digits, so the code compares against the ten ASCII digits.

**How to say it in the interview:**

1. Restate the rule and check it on terms 1 to 4 aloud.
2. Ask about the limit on $n$ and about the start value.
3. Say that each term depends only on the one before, so you keep one string.
4. Write one step that reads runs, and then call it $n-1$ times. Mention the last run.
5. Give the cost in terms of the output length, and say that the length grows exponentially in $n$.
6. Test $n = 1$ and $n = 4$ by hand, and offer the streaming version if memory matters.
