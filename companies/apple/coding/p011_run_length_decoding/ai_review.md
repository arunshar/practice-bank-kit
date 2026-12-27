# p011 AI review card

**Task:** A short form of a text lists letters, and each letter may have a whole number after it that says how many copies to write. A letter with no number stands for one copy. The module must offer four functions:

- `decode_run_length(s)` returns the full text.
- `decode_json(text)` does the same for a JSON object that holds the encoded string.
- `encode_run_length(text)` turns a text back into the short form.
- `decode_stream(chunks)` decodes an encoded string that arrives in pieces, and it yields the text in small pieces.

The full statement, the limits and the detailed rules are in `question.md`. Read its Assumptions section before you start. Every function should take time linear in its input plus its output, and it must raise `ValueError` on bad input.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code looks clean, and nobody has reviewed it yet. You own it from now on.

**Your job (30 minutes):**

1. Read the code before you run anything, and say aloud what each function promises.
2. Find the problems. Look at correctness, edge cases and running time.
3. Prove each problem. Show a failing input with the output you get and the output you expect, or show a measurement.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write them.

**Commands:** Run these from the root of the bank.

This command runs the candidate against the tests:

```
practicebank test p011 --target candidate
```

This command restores the original candidate once the card is committed:

```
git checkout -- coding/p011_run_length_decoding/ai_candidate.py
```

A green test run does not prove that the code is correct. The answer key is in `ai_review_answers.md`. Open it only when your time is up.
