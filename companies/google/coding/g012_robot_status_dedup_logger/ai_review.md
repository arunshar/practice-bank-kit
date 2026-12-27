# g012 AI review card

**Format:** This card practices the AI-assisted code-review round. You get code that an AI assistant wrote, and you must find its problems, prove each one, and fix it.

**Task:** A robot sends a stream of status events, and each event is an integer time and a text message. The screen hides an event when the same message was displayed during the last 10 seconds, and only a displayed event counts as a display. The code covers three parts. The first part is the base filter for events in time order, with a flag that decides whether a gap of exactly 10 seconds is shown or hidden. The second part is the same filter with memory bounded to the messages shown in the last window, at $O(1)$ amortized cost per event. The third part is a logger rate limiter whose timestamps can arrive out of order, with its own exact contract for the window and for equal timestamps. Read `question.md` in this folder for the full statement, the examples and the assumptions.

**What you have:** An AI assistant produced `ai_candidate.py` from that prompt. It implements the same public API as the reference: `RobotStatusFilter`, `filter_stream`, `BoundedRobotFilter`, `OutOfOrderLogger` and `process_logger_input`. Treat it as a pull request from a teammate who used an assistant.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` against the rules in `question.md` and the cost targets in the task above.
2. Find every problem you can. A problem can be a wrong answer, a missed rule, or a broken complexity bound.
3. Prove each problem with a concrete failing input, the output the code gives, and the output it should give.
4. Fix each problem with the smallest change that makes it correct.
5. Say which tests were missing. For any problem the existing tests do not catch, write a unittest method that does.

Talk through your reasoning as you go, the way you would with an interviewer watching.

**Commands:** Run these from the root of the bank.

- `practicebank test g012 --target candidate` runs the candidate against `test_solution.py`.
- `practicebank test g012 --target candidate --quiet` prints a one-line pass count.
- `git checkout -- coding/g012_robot_status_dedup_logger/ai_candidate.py` restores the original candidate after you edit it.

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish. A green test run does not mean the code is correct, so read the code as well as the test output.
