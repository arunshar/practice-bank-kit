# Run a code-review drill

Run a review drill on a question that has an `ai_candidate.py`.

Input: an id. With no input, list the questions of the bank that have a drill with `ls <bank folder>/coding/*/ai_candidate.py` (use `bank/coding` for the original bank) and let the person choose.

1. Show `ai_review.md`. Ask the person to read `ai_candidate.py` against `question.md` before any test runs.
2. Keep `ai_review_answers.md`, `solution.py` and `solution.md` closed. Do not say how many bugs there are or where they are.
3. Ask for the findings. Each one needs a line, an input that shows the problem and a fix.
4. If the person is stuck, ask which kinds of input the code has not been checked against. Do not point at a line.
5. When the list is in, run `practicebank --bank <bank> test <id> --target candidate`, and let the person fix the file.
6. When the person says that the review is done, open `ai_review_answers.md`. Report the bugs found, the bugs missed and the false alarms.
7. Suggest a result and log it with `practicebank --bank <bank> review log <id> <result>`.
8. Offer to restore the file with `git restore <path to ai_candidate.py>`, and wait for a yes.
