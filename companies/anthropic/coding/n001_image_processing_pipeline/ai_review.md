# n001 AI review card

**Setting:** An AI assistant received the prompt for this question and produced `ai_candidate.py`. The code reads well, and the assistant said that it was finished. You are the reviewer who decides whether it can ship.

**Task that the code should solve:** A folder holds images, and another folder holds JSON pipelines. Each pipeline is an ordered list of image steps. The program writes one output file for every pair of image and pipeline. It has a plain sequential version, a version with processes and a version with threads. It also has a version for damaged inputs that reports a reason for each missing output. The helper `run_pipelines` reuses intermediate images when pipelines start with the same steps, and `choose_workers` picks a worker count. The full statement, with its follow-ups and assumptions, is in [question.md](question.md).

**Your job in 30 minutes:**

1. Read `ai_candidate.py` and compare it with the statement. The image functions at the top are the supplied library, and their contract is in the statement too.
2. Find the problems. Look at correctness, error handling, time and memory.
3. Prove each problem with a failing input. Write down the expected output and the output that you get.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write at least one of them.

Say your reasoning aloud as you work. Read the code once before you run the tests, because a passing test does not prove that a rule is covered.

**Commands:**

Run these from the root of the bank. The first command runs the candidate against the tests.

```bash
practicebank test n001 --target candidate
```

The second command restores the original candidate once the card is committed.

```bash
git checkout -- coding/n001_image_processing_pipeline/ai_candidate.py
```

The tests start real process pools. If every pool test stops with `PermissionError`, your shell is blocking semaphores, so use a normal terminal.

Open `ai_review_answers.md` only after you have written down your findings.
