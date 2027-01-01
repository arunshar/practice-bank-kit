# p130 AI review card

**Your role:** An AI assistant wrote `ai_candidate.py` in this folder as its answer to this question. You are the reviewer who decides whether the code can ship. You have 30 minutes.

**The task the assistant received:** Given a string, find the length of the longest contiguous piece in which no character repeats. The assistant also had to write these parts:

- `answer_for_line(line)` answers for one raw line of program input, which may end with a line break.
- `longest_unique_length_alt(s)` solves the base problem in a second way.
- `longest_unique_length_ascii(s)` handles ASCII text with a fixed amount of memory.
- `longest_unique_substring(s)` returns the piece itself.
- `longest_at_most_k_copies(s, k)` allows up to `k` copies of each character.
- `LongestUniqueStream` keeps the answer current while the text arrives in chunks.

Read `question.md` for the full statement. Its **Variants** and **Assumptions** sections are the contract for this review.

**Your job:**

1. Read the code before you run anything, and say aloud what each function promises.
2. Find the problems.
3. Prove each problem with a failing input. Write down the output that the code gives and the output that the contract requires.
4. Fix each problem with the smallest change that you can defend.
5. Before you run `test_solution.py`, write your own test for each problem.

**Commands:** Run these from the root of the bank.

```
practicebank test p130 --target candidate
```

This command runs the assistant's code against the tests in `test_solution.py`.

```
git checkout -- coding/p130_longest_distinct_substring/ai_candidate.py
```

This command restores the original candidate file, once the card is committed.

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until your time is up. Start from the contract. A failing test shows that something is wrong, but you still have to name the cause.
