# b022 AI review card

**Task:** The code receives a string `s` and an integer `k`. It works with substrings that use a limited number of different characters. The base function, `lengthOfLongestSubstringKDistinct`, returns the length of the longest substring with at most `k` of them. The file also covers the five variants:

- `longest_at_most_two` returns the length when the limit is fixed at two characters.
- `longest_at_most_k_text` returns the text of the leftmost longest substring.
- `longest_exactly_k` returns the longest length with exactly `k` different characters, or 0.
- `count_at_most_k` and `count_exactly_k` count the non-empty substrings by position.
- `KDistinctStream` receives one character per `push` call and reports the best length so far.

Read [question.md](question.md) for the full statement. Its **Constraints** and **Assumptions** sections are part of the contract, so check the code against each rule there.

**Where the code came from:** An AI assistant wrote [ai_candidate.py](ai_candidate.py) from that prompt. Nobody has reviewed it yet. You are the reviewer, and you decide whether it can be merged.

**Your job in 30 minutes:**

1. Read the code before you run anything, and write down what you suspect.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives, and the expected output.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write them.

Speak your reasoning aloud, as you would in the interview. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until the time is up.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test b022 --target candidate
```

Restore the original candidate after your attempt. This works once the card is committed:

```bash
git checkout -- coding/b022_k_distinct_window/ai_candidate.py
```
