# g014 AI review card

**Format:** This card practices the AI-assisted code-review round. You get code that an AI assistant wrote, and you must find its problems, prove each one, and fix it.

**Task:** The input is an undirected tree with `n` nodes labeled `0` to `n - 1`. For every node, the code must return the sum of its path lengths to all other nodes. The weighted version gives each edge a positive weight, and a path length is then the sum of the weights along it. The target is $O(n)$ time with no recursion, because the tree can be a chain of 200000 nodes. The code also parses the reported text format, which is `n` followed by `n - 1` lines of `u v w`. Read `question.md` in this folder for the full statement, the examples and the assumptions.

**What you have:** An AI assistant produced `ai_candidate.py` from that prompt. It implements the same public API as the reference: `sum_of_distances_weighted`, `sum_of_distances` and `solve_text`. Treat it as a pull request from a teammate who used an assistant.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` against the stated rules, edge cases and complexity target in `question.md`.
2. Find every problem you can. A problem is any behavior that disagrees with `question.md`, including its examples, its assumptions and its complexity target.
3. Prove each problem with a concrete failing input, the output the code gives, and the output it should give.
4. Fix each problem with the smallest change that makes it correct.
5. Say which tests were missing. For any problem the existing tests do not catch, write a unittest method that does.

Talk through your reasoning as you go, the way you would with an interviewer watching.

**Commands:** Run these from the root of the bank.

- `practicebank test g014 --target candidate` runs the candidate against `test_solution.py`.
- `practicebank test g014 --target candidate --quiet` prints a one-line pass count.
- `git checkout -- coding/g014_tree_distance_sum_reroot/ai_candidate.py` restores the original candidate after you edit it.

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish. A green test run does not mean the code is correct, so read the code as well as the test output.
