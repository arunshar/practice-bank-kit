# n005 AI review card

An AI assistant was given the n005 prompt, and it produced `ai_candidate.py`. The code has not been reviewed. You are the reviewer.

## The task

The code answers stock price questions with a model that can call tools. It has four parts:

- **Agent loop:** `run_agent` calls the model, runs the tools that it asks for, sends the results back, and stops with a status.
- **Price tools:** `make_price_tool` returns one close per call, and `make_batch_price_tool` returns many closes per call.
- **One-turn plan:** `run_one_turn` makes one model call that submits a plan, and `execute_plan` carries out that plan with exact arithmetic.
- **Evaluation:** `evaluate_agent` scores an agent on a list of questions and expected facts.

Read `question.md` for the full statement. Its Assumptions section fixes the exact behavior, so use it to decide whether a result is wrong.

## Your job in 30 minutes

1. Read `ai_candidate.py` and find the problems.
2. Prove each problem with a failing input. State the output that you get and the output that you expect.
3. Fix each problem with a small change.
4. Say which tests were missing, and write them.

Explain your reasoning aloud as you go. Keep `solution.py` and `ai_review_answers.md` closed until you finish.

## Commands

Run these commands from the root of the bank. The first one runs the candidate against the tests:

```bash
practicebank test n005 --target candidate
```

This command restores the original candidate once the card is committed:

```bash
git checkout -- coding/n005_stock_price_agent/ai_candidate.py
```
