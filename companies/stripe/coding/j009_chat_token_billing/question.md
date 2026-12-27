# j009: Chat token billing with two plans

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** untagged, also used for the 2026 new grad assessment in the Americas | **Round:** online assessment on HackerRank, 60 minutes | **Reported month:** Nov 2026 | **Mentions:** 6

**Source:** a reported Stripe interview (Nov 2026). The full statement was available. The inputs of two examples were not shown, and the hidden test cases were not shown.

## Problem

An AI chat product charges its users for the tokens they use. You get every chat session of one month, and you must work out what each user owes.

Implement `calculate_monthly_billing(sessions: list[str]) -> list[str]`.

- Each session is one string with four fields joined by commas: `user_id,input_tokens,output_tokens,plan`.
- The plan is `payg` (pay as you go) or `fixed` (a monthly subscription). It belongs to the session, so one user can have sessions on both plans.
- A user can appear in many sessions.
- Return one string per user in the form `user_id: $xx.xx`, with two decimals. Sort the strings alphabetically by user id.

The task grows in three levels, and each level has its own group of hidden tests.

**Level 1, pay as you go (tests 0 to 4):** Input tokens cost $0.03 per 100, and output tokens cost $0.04 per 100. Only whole blocks of 100 are charged. A count from 0 to 99 is 0 blocks, 100 to 199 is 1 block, and 200 to 299 is 2 blocks. A user who never fills a block still appears, with `$0.00`.

**Level 2, fixed plan (tests 5 to 9):** The monthly fee is $15.00, and it covers the first 40,000 input tokens and the first 20,000 output tokens. Any tokens past those amounts are charged at the Level 1 block prices. A user may have sessions on both plans. The tokens of the two plans stay separate, and the included amount covers only tokens from fixed sessions.

**Level 3, both plans in one month (tests 10 to 13):** When a user has sessions on both plans, compute `ratio = fixed sessions / all sessions` for that user. Multiply the $15.00 fee, the included input tokens and the included output tokens by this ratio before you compute the usage above the included amount. Blocks are still counted and charged for each plan separately.

`calculate_monthly_billing` follows all three levels. In this bank, two more functions let you practice the earlier levels alone:

- `calculate_payg_billing(sessions)` applies Level 1 only. Every session must be `payg`.
- `calculate_unprorated_billing(sessions)` applies Levels 1 and 2. A user with any fixed session pays the full fee and gets the full included amount.

## Examples

The first example comes from the source with its full input. The source gives only the totals for the second and the third, so the sessions shown for them are mine.

| From | Sessions | Result |
|---|---|---|
| Source | `["userA,100,120,payg", "userB,150,100,payg", "userB,100,130,payg"]` | `["userA: $0.07", "userB: $0.14"]` |
| Source totals, my sessions | `["userC,25000,12000,fixed", "userC,20000,10000,fixed"]` | `["userC: $17.30"]` |
| Source totals, my sessions | `["userD,100,100,payg", "userD,100,100,payg", "userD,15000,10000,fixed", "userD,5100,100,fixed"]` | `["userD: $7.71"]` |
| Mine | `["zed,99,99,payg", "amy,0,0,fixed"]` | `["amy: $15.00", "zed: $0.00"]` |

- **Second example:** The fixed sessions total 45,000 input and 22,000 output tokens. The bill is $15.00, plus 50 input blocks ($1.50), plus 20 output blocks ($0.80).
- **Third example:** Two sessions are on each plan, so the ratio is 0.5. The fee becomes $7.50, and the included amounts become 20,000 input and 10,000 output tokens. The bill is $0.14 for pay as you go, plus $7.50, plus $0.07 above the included amount.

## Constraints

- Token counts are non-negative integers.
- All sessions belong to the same calendar month.
- The source gives no limits on the number of sessions, the number of users or the token counts.
- The assessment lasts 60 minutes. HackerRank shows your output for a failed hidden test, but it does not show the expected output. Print the inputs of a failed case to debug it.
- Reports say that readability is reviewed too, and one candidate reported a rejection after every test passed.

## Variants

1. **Level 1 alone:** Only `payg` sessions exist. This is `calculate_payg_billing`.
2. **Level 2 alone:** Both plans exist, and nothing is scaled. This is `calculate_unprorated_billing`.
3. **New grad version:** The 2026 assessment for the Americas told the same task as a subscription with extra usage charges. The report gives no different rules. It says that the statement is long and that the string parsing takes time.

## Follow-ups

The source shows no follow-up questions. These are mine, for practice. The first one comes from the source's advice to prepare a plan abstraction.

1. The company adds ten more plans with different fees, prices and included amounts. How does your code change?
2. The product team wants the ratio to use days on each plan and not session counts. What changes?
3. The invoice must show separate lines for the fee, the usage and the overage. How do you make the lines add up to the total?
4. The sessions arrive as a stream, and some are delivered twice. How do you keep the bill correct?
5. A month of sessions does not fit in memory. What do you do?
6. Is the session-count ratio fair to the user? Can a user game it?

## Assumptions

1. **Blocks are counted on monthly totals:** Add a user's tokens for one plan and one direction first, and then count whole blocks. Two `payg` sessions with 60 input tokens each make 120 tokens, so they are 1 block. The source's text does not say this outright, but its suggested solution does it. The first example gives the same answer either way.
2. **Input and output are separate:** 50 input tokens and 50 output tokens never combine into a block.
3. **Fractional included amounts stay exact:** A ratio of 1/3 gives $40000/3$ included input tokens. Do not round this number. Subtract it from the usage, treat a negative result as zero, and then count whole blocks.
4. **Touching rule:** Usage equal to the included amount has no overage. Overage of exactly 100 tokens is 1 block, and any overage below 100 is 0 blocks.
5. **Rounding:** The source gives no rule for a fraction of a cent. Round the total once to the nearest cent, and round an exact half cent up. A user with 3 fixed sessions out of 8 pays a fee of $5.625, which becomes $5.63.
6. **Fee without tokens:** A fixed session with zero tokens still counts as a session, so it brings the fee and it changes the ratio. A `payg` session with zero tokens also changes the ratio.
7. **Alphabetical order:** Sort by Python string order, so capital letters come before small letters and `user10` comes before `user2`. User ids are case sensitive.
8. **Spaces:** Ignore spaces around a field, because the source writes the format once with spaces and once without. A user id cannot contain a comma.
9. **Bad records:** Raise `ValueError` for a wrong number of fields, an empty user id, an unknown plan, or a token count that is not made only of the digits 0 to 9. `calculate_payg_billing` also raises `ValueError` for a `fixed` session.
10. **Empty input:** Return an empty list.
11. **Large amounts:** Dollars have no thousands separator, so 1,000 dollars prints as `$1000.00`.
