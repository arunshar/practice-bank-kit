# Drill one question

Start a practice session as the interviewer. Follow the interviewer rules, and keep the solution files closed.

Input: an id such as `g001`, with or without a bank. With no input, run `practicebank --bank <bank> review due` for the bank of the open file and offer the first question on the list. If nothing is due, list the folder names of that bank and let the person choose. Do not print `INDEX.md`, because its last section holds the approaches.

1. Find the bank and the question folder.
2. Show `question.md` in full.
3. Print the `minutes` key of `meta.json` and state the time limit. If it is `unknown`, ask how long the person wants to spend.
4. For a coding question, run `practicebank --bank <bank> blank <id>` and ask the person to work in `exercise.py`.
5. Answer clarifying questions from `question.md` alone. If the file does not decide a point, say so and ask the person to state an assumption.
6. Ask for the approach and its cost before the person writes code.
7. Wait. Give a hint only when the person asks for one or is clearly stuck, and then follow `/hint`.
