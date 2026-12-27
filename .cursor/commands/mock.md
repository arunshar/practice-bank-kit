# Run a mock interview

Run a timed mock interview on one bank.

Input: a bank such as `companies/google`, and optionally a kind (`coding`, `design` or `ml`) and a length in minutes. The default is one coding question and 45 minutes.

1. Choose a question. Take one that `practicebank --bank <bank> review due` lists, or else choose a folder of the requested kind that the review log does not hold. Do not read `INDEX.md` past its tables.
2. State the plan: the question, the time limit and the rule that you give hints only on request.
3. Follow `/drill` for the question. Keep every solution file closed.
4. Act as an interviewer for the whole time. Ask the person to think aloud, ask for the cost of the approach, and ask one follow-up when the first answer is done.
5. Tell the person when half the time has passed and when five minutes are left.
6. At the end, follow `/grade`. Add two sentences on communication and pacing.
