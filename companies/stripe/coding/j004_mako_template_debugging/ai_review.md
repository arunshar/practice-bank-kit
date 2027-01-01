# j004 AI review card

**Task:** Build a small template engine in the style of Mako. It finds template files in an ordered list of directories, and it splits template text into plain text, `${...}` expressions, control lines, defs and includes. It rebuilds each Python expression from its syntax tree, and it compiles the whole template to Python code that `render` executes. The full contract is in `question.md`, and its Assumptions section settles the unclear cases. This card does not use the files `buggy_engine.py` and `warmup_engine.py`.

**What you have:** An AI assistant produced `ai_candidate.py` from that prompt. It has the same public interface as the reference solution. Nobody has reviewed it yet, so treat it as a pull request from a confident colleague.

**Your job in 30 minutes:**

1. Read the code against the contract before you run anything.
2. Find the problems. A green test does not prove that a rule is followed.
3. Prove each problem with a small failing input, the output you get, and the output you expect.
4. Fix each problem in `ai_candidate.py` with the smallest change that repairs the root cause.
5. Say which test you would add next, and write it.

**Commands:** Run these from the root of the bank.

```bash
practicebank test j004 --target candidate
git checkout -- coding/j004_mako_template_debugging/ai_candidate.py
```

The first command runs the candidate against the tests. The second one restores the original candidate once the card is committed, so you can practice again.

**Talk while you work:** Say what you expect from a line before you check it. Name the rule in the contract that a problem breaks, and say how a user would notice it.

Open `ai_review_answers.md` only after you finish.
