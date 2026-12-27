# f007 AI review card

**Task:** A wiki is visible only through a helper that lists the links of one page. Find the smallest number of clicks from a start page to a target page, and treat each helper call as the expensive step. The code also covers the follow-ups: the route itself, a crawl of every reachable page with one or many threads, a click count with threads, a batched search, and wrappers for retries, caching and a rate limit. Read [question.md](question.md) for the full statement, including the examples and the assumptions.

**What you get:** An AI assistant produced `ai_candidate.py` as its answer to this task. Nobody has reviewed it yet.

**Your job, in 30 minutes:**

1. Read the code and compare it with the rules in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, and write down the expected output.
4. Fix each problem with a small change.
5. Say which tests were missing.

Talk while you work, as you would in the interview. Do not open `ai_review_answers.md` or `solution.py` before you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test f007 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/f007_fewest_wiki_clicks/ai_candidate.py
```

The restore command discards your fixes. Copy the file to another place first if you want to keep a copy.
