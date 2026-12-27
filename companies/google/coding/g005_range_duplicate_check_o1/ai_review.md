# g005 AI review card

**Format:** This card practices the AI-assisted code-review round. You get code that an AI assistant wrote, and you must find its problems, prove each one, and fix it.

**Task:** The array `a` is fixed, and each query names an inclusive range `[l, r]`. The code must report whether every value in that range appears only once. It covers four parts. The first part answers one query with a hash set. The second part is a sliding-window check that asks whether two equal values sit at most `k` positions apart. The third part answers many queries after $O(n)$ preprocessing, with $O(1)$ per query. The last part supports point updates, once with a linear rebuild and once with a segment tree. Read `question.md` in this folder for the full statement, the examples and the assumptions.

**What you have:** An AI assistant produced `ai_candidate.py` from that prompt. It implements the same public API as the reference: `is_distinct_set`, `has_duplicate_within_k`, `build_prev`, `RangeDistinct` and `DynamicRangeDistinct`. Treat it as a pull request from a teammate who used an assistant.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` against the stated rules and complexity targets in `question.md`.
2. Find every problem you can. A problem can be a wrong answer, a crash, a rule from the statement that the code ignores, or a cost that breaks the stated limits.
3. Prove each problem with a concrete failing input, the output the code gives, and the output it should give.
4. Fix each problem with the smallest change that makes it correct.
5. Say which tests were missing. For any problem the existing tests do not catch, write a unittest method that does.

Talk through your reasoning as you go, the way you would with an interviewer watching.

**Commands:** Run these from the root of the bank.

- `practicebank test g005 --target candidate` runs the candidate against `test_solution.py`.
- `practicebank test g005 --target candidate --quiet` prints a one-line pass count.
- `git checkout -- coding/g005_range_duplicate_check_o1/ai_candidate.py` restores the original candidate after you edit it.

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish. A green test run does not mean the code is correct, so read the code as well as the test output.
