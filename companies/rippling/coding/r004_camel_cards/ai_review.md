# r004 AI review card

**Task:** Two players hold hands of digit cards, and the program decides who wins. It compares the hand types first and then the cards from newest to oldest. The ranking must accept new hand types without a change to the comparison code. The program also completes a hand with missing cards in the strongest or weakest way, and it reports the result that two partly lost hands can prove. The full statement, with the rankings, the variants and the assumptions, is in [question.md](question.md).

**The code:** An AI assistant produced [ai_candidate.py](ai_candidate.py) from that statement. It has the same public interface as the reference solution. Nobody has reviewed it yet.

**Your job in 30 minutes:**

1. Read the code against the statement before you run anything.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives and the output that the statement expects.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say what tests were missing, and write them down.

Talk aloud while you work, as you would in the interview. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` before you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test r004 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/r004_camel_cards/ai_candidate.py
```
