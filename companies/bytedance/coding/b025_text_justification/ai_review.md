# b025 AI review card

**Task:** The code lays out words as lines of exactly `width` characters, and each line takes as many words as fit. There are five functions:

- `layout_page` is the base problem. It gives each paragraph its own alignment and draws a border around the page.
- `justify` makes lines flush on both sides, with the extra spaces in the left gaps. The last line and any single-word line are left-justified.
- `justify_breaking` first cuts words that are longer than the width.
- `justify_stream` takes words one at a time and returns an iterator over the lines.
- `balanced_lines` chooses the line breaks with the smallest total penalty.

Read [question.md](question.md) for the full statement. Its **Variants** and **Assumptions** sections are part of the contract, so check the code against each rule there.

**Where the code came from:** An AI assistant produced [ai_candidate.py](ai_candidate.py) from that prompt. Nobody has reviewed it yet. You are the reviewer, and you decide whether it can be merged.

**Your job in 30 minutes:**

1. Read the code before you run anything, and write down what you suspect.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives, and the expected output.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write them.

Speak your reasoning aloud, as you would in the interview. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until the time is up.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test b025 --target candidate
```

Restore the original candidate after your attempt. This works once the card is committed:

```bash
git checkout -- coding/b025_text_justification/ai_candidate.py
```
