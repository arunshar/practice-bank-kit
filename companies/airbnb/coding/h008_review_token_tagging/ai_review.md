# h008 AI review card

An AI assistant produced `ai_candidate.py` in this folder. You are the reviewer, and you decide whether the code can ship.

**Task:** The code receives a guest review and a map from known names to labels. It must return the review with each chosen name written as `[label]{original text}`. Matching ignores case and treats any run of whitespace as equal, but the output keeps the review exactly as the guest typed it. The file has three functions:

- `tag_review` is the base version.
- `tag_review_many_tokens` must return the same result for a very large token map.
- `tag_review_whole_words` must refuse any match that cuts a word in two.

Read `question.md` first. It has the full statement, and its Assumptions section is the contract for this review.

**Your job (30 minutes):**

1. Read the code and say in one or two sentences how each function works.
2. Find the problems.
3. Prove each problem with a small failing input, the output that the code gives, and the expected output.
4. Fix each problem in `ai_candidate.py` with the smallest change that you can defend.
5. Say which tests were missing, and write them.

Read the code before you run the tests, and talk while you read. A passing test suite does not prove that the code is correct.

**Commands:** Run these from the root of the bank.

- `practicebank test h008 --target candidate` runs the candidate against the tests.
- `git checkout -- coding/h008_review_token_tagging/ai_candidate.py` restores the original candidate once the card is committed. It discards your edits.

Open `ai_review_answers.md` only after you finish.
