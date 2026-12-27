# g008 AI review card

**Task:** You get a map from variable names to string values and a template string. Each placeholder in the template must be replaced by its fully expanded value, and the values can hold placeholders of their own. The code must report an undefined name or a dependency cycle with an error. It also has a class version (`VariableStore`), a JSON wrapper (`solve_json`) and a follow-up that finds any cycle in the whole map (`find_cycle`). Read `question.md` for the full statement and the agreed rules.

**Setup:** An AI coding assistant was asked to solve this problem, and it produced `ai_candidate.py`. The file implements the same public API as the reference solution. It looks finished and confident, and you should not trust it.

**Your job (30 minutes):**

1. Read `ai_candidate.py` from top to bottom before you run anything.
2. Find every problem you can. Correctness bugs matter most, but also note violations of the stated rules and the stated complexity.
3. Prove each problem with a small failing input. Write down the input, the output the code gives, and the output it should give.
4. Fix each problem with the smallest change that makes it correct.
5. Say which tests were missing. For any problem that the current tests do not catch, write the unittest test method that would catch it.

Talk through your reasoning out loud, as you would with an interviewer. Reading the code carefully counts for more than running the tests.

**Commands:** Run these from the root of the bank.

- `practicebank test g008 --target candidate` runs `ai_candidate.py` against `test_solution.py`.
- `git checkout -- coding/g008_template_variable_expansion/ai_candidate.py` restores the original candidate after you edit it.

**Answer key:** `ai_review_answers.md` holds the answers. Open it only after you finish.
