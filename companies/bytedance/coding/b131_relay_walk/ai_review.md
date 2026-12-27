# b131 AI review card

**Task:** You start at position 0 on a line and must get a package to `target`. At a relay point, a drone carries you forward a fixed distance (10 by default). The code must report the total distance walked and the relay points used. It must also solve the fewest-steps variant. Read [question.md](question.md) for the full statement, the assumptions and the examples.

**Situation:** An AI assistant produced [ai_candidate.py](ai_candidate.py) from that statement. It defines `walking_distance`, `relays_used` and `fewest_steps`.

**Your job (30 minutes):**

1. Read the code.
2. Find the problems in it.
3. Prove each problem with a failing input and the output you expect.
4. Fix each problem.
5. Say which tests were missing.

**Commands:** Run these from the root of the bank.

- `practicebank test b131 --target candidate` runs the candidate against the tests.
- `git checkout -- coding/b131_relay_walk/ai_candidate.py` restores the candidate once the card is committed.
