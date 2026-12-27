# c006 AI review card

**Task:** Two players share one terminal and play Battleship from the first ship to the winner. The code needs a `Game` class that enforces placement, phases, turns and hits, a `PlayerView` that hides the opponent's ships, and a `play` loop that reads typed lines. It also supports two options, `extra_turn_on_hit` and `allow_touching`. The full statement is in `question.md`, and its rules decide what counts as correct.

**The code:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public names as the reference solution. Nobody has reviewed it yet.

**Your job in 30 minutes:**

1. Read `question.md`, and then read `ai_candidate.py` from top to bottom before you run anything.
2. Find the problems. Compare the code with each rule in the statement, including the options.
3. Prove each problem with a small failing input. Write down the expected output and the output that the code gives.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write at least one of them.

Speak your reasoning aloud as you work. A passing test run does not prove that the code follows the whole statement.

**Commands:** Run these from the root of the bank.

```text
practicebank test c006 --target candidate
git checkout -- coding/c006_terminal_battleship/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate, and it works once the card is committed.

Do not open `ai_review_answers.md` until your time is up.
