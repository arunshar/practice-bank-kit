# m022 AI review card

**Task:** A kitchen order holds several dishes, and each dish is a fixed list of steps at named stations. Every chef has their own time for each station. The code must check a proposed schedule, build a simple baseline schedule, improve on it for large orders, and find the earliest possible finish for small orders. It must also play a list of dish and chef decisions, find the best order when each step keeps its fastest chef, give a lower bound on the finish time, work for any number of chefs, and handle chefs who lack a skill. The full statement, with its contracts and assumptions, is in [question.md](question.md).

**About this card:** It is a practice drill of mine. The source reports a code review step, but it publishes no code and no bug.

**What you have:** An AI assistant produced `ai_candidate.py`. It covers the whole API, and it is presented as finished. Nobody has reviewed it.

**Your job in 30 minutes:**

1. Read the code against the statement before you run anything.
2. Find the problems.
3. Prove each problem with a small failing input, the output that the code gives, and the output that you expect.
4. Fix each problem in `ai_candidate.py` with the smallest correct change.
5. Say which tests were missing, and write them. A green test run does not prove that the code is correct.

Talk aloud as you work, because the interviewer grades your reasoning as well as your fixes.

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test m022 --target candidate

# Restore the original candidate once the card is committed.
git checkout -- coding/m022_kitchen_orders_three_chefs/ai_candidate.py
```

Do not open `ai_review_answers.md`, `solution.md` or `solution.py` until you finish.
