# d002 AI review card

**Situation:** An AI assistant was given the d002 prompt, and it produced `ai_candidate.py`. The code reads well, but nobody has reviewed it. You decide whether it can be merged.

**Task in short:** The module hands orders to dashers in round-robin order. Dashers sit in slots `0 .. n-1`, and a removal moves the last entry into the empty slot. The module also holds a fair rotation, random and weighted pickers, a delivery assignment service, two traffic routers and a consistent hash ring with an optional load limit. Each picker operation must keep its stated running time. Read `question.md` for the full statement, and read its Assumptions section with care, because it settles the edge cases.

**Your job in 30 minutes:**

1. Read the whole file and write down what must be true between calls.
2. Find the problems in the code.
3. Prove each problem with a small failing input, and state the expected output next to the actual output.
4. Fix each problem without changing a public name, a signature or a running time.
5. Say which tests were missing, and write the ones that you would add.

Read before you run anything. A passing test suite is evidence, but it does not prove that the code is correct. Talk aloud as you would with an interviewer.

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test d002 --target candidate

# Restore the candidate once the card is committed.
git checkout -- coding/d002_dasher_picker_debugging/ai_candidate.py
```

**Files to leave closed:** Do not open `ai_review_answers.md`, `solution.py` or `solution.md` until your time is up. The file `buggy_starter.py` belongs to a different drill.
