# Review brief: spatial block folds

An assistant wrote `ai_candidate.py` for the task in `question.md`. The team plans to use it to report the score of a soil moisture model. A mistake here would not crash. It would change a reported score without any warning.

## Steps

1. Start with `question.md`, and list every rule that a correct split must satisfy.
2. Read `ai_candidate.py` without running it. Compare each block of code with one rule.
3. For every problem that you suspect, write a small input, the expected output, and the output that you predict from the candidate.
4. Run the candidate on your inputs and compare the results with your predictions.
5. Fix the code with the smallest change that you can defend.
6. Write one property test that would have caught each problem without a hand-made input.

## Rules

- Keep the answer file and both solution files closed until your findings are written.
- A style remark is not a finding. A finding needs an input that gives a wrong result.
- The candidate may also contain choices that look odd and are correct. Say so when you find one.

**Suggested time:** 25 minutes.
