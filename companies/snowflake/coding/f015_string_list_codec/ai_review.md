# f015 AI review card

**Task:** A list of strings must travel through a channel that carries only one string. `encode` packs the list and `decode` restores it exactly, for any content, for empty strings and for the empty list. The code also has three formats that the question fixes: a separator with escaping, a fixed-width length header, and a byte format with UTF-8 sizes. A streaming decoder reads the base format from chunks that can be cut anywhere. Every decoder is strict and raises `ValueError` for malformed input. Read [question.md](question.md) for the full statement, including the variants and the assumptions.

**What you get:** An AI assistant produced `ai_candidate.py` as its answer to this task. Nobody has reviewed it yet.

**Your job, in 30 minutes:**

1. Read the code and compare it with the rules in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, and write down the expected output.
4. Fix each problem with a small change.
5. Say which tests were missing.

Talk while you work, as you would in the interview. Do not open `ai_review_answers.md`, `solution.md` or `solution.py` before you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test f015 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/f015_string_list_codec/ai_candidate.py
```

The restore command discards your fixes. Copy the file to another place first if you want to keep a copy.
