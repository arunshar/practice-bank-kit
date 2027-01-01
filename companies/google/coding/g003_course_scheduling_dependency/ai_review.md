# g003 AI review card

**Round:** This card practices the AI-assisted code-review round. You get code that an AI assistant wrote, and you must find its bugs, prove each one, and fix it.

**Task:** The problem is the course-scheduling family in `question.md`, which has the full statement and the assumptions. Part 1 asks for one valid course order from prerequisite pairs, and its follow-up groups the courses into semesters. Part 2 removes damaged nodes and everything that depends on them, then asks for an order of the survivors or a clean path between two nodes. Its follow-up lets a path cross damaged nodes and asks for the fewest crossings. Part 3 asks whether ordered sequences can merge into one order that keeps every sequence's relative order. Its follow-ups ask whether that merge is unique and which merge comes first in list order.

**The code:** An AI assistant produced `ai_candidate.py` for this prompt. It implements the same public functions as `solution.py`, so the same test file runs against it. Treat it as a pull request from a teammate who used an assistant. It looks finished, and the docstrings sound sure of themselves.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` from top to bottom before you run anything. Check each function against the statement and the assumptions in `question.md`.
2. List every problem you find. A problem can be a wrong answer, a crash, or a complexity that does not match the claim.
3. Prove each problem with a small failing input. Write down the input, the output the code gives, and the output it should give.
4. Fix each problem with the smallest change that makes it correct.
5. Say which tests caught each problem and which tests are still missing. If no existing test caught a problem, write the test that would have caught it.

Say your reasoning out loud as you go, as you would with an interviewer watching. Do not open `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank.

```bash
practicebank test g003 --target candidate                                                  # the candidate against the tests
git checkout -- coding/g003_course_scheduling_dependency/ai_candidate.py   # restore the original candidate
```

A green test run does not mean you are done. The tests may not cover every rule in `question.md`.
