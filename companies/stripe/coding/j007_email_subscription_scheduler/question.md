# j007: Email subscription scheduler with plan changes and renewals

**Kind:** coding. **Topic:** heaps, top-k, intervals and sweep line. **Roles:** SWE. **Level:** untagged, with one intern session. **Round:** onsite coding, 60 minutes (one intern session had 45). **Reported month:** Sep 2026. **Mentions:** 8. **Difficulty:** medium.

**Source:** This is a reported Stripe interview (Sep 2026). The full task text was available, but the input behind its example was not printed.

**Round context:** Many candidates finish two of the three tasks in 60 minutes, and reaching Task 3 counts as a strong sign. The long prompt uses up much of the coding time. The round has no test runner, so practice writing a small harness that compares your lines with the expected ones.

## Problem

A subscription service sends emails to its users at set points in each subscription. Write a function that prints every email in the order it goes out. Days are plain integers.

```python
def send_emails(user_accounts: list[dict], send_schedule: dict, changes: list[dict] = []) -> None
```

**Users:** Each entry of `user_accounts` has `name`, `plan`, `account_date` and `duration`. The subscription ends on day `account_date + duration`.

**Schedule:** `send_schedule` maps a key to an email title, such as `Welcome`, `Upcoming expiration` or `Expired`. The key decides the day:

- `"start"` means the account date.
- `"end"` means the end date.
- A negative integer means the end date plus that number. For example, `-15` means 15 days before the end.

The schedule is data. The code must work for any offsets and any titles.

**Changes:** Each entry of `changes` has `name` and `change_date`. It also has either `new_plan` (a plan change) or `extension` (a renewal). One user can have several changes.

**Output:** Print one line per email, from the lowest day to the highest, and print nothing for a day without emails. Each line has this form, and it shows the plan that the user holds when the email goes out:

```
<day>: [<EmailTitle>] Subscription for <Name> (<Plan>)
```

**Task 1:** Use only the users and the schedule, and print all the emails.

**Task 2:** Support plan changes. A plan change sends an extra `Changed` email on the change date, and that user's later emails show the new plan. The end date stays the same, and other users are not affected. Plan changes are assumed to happen while the subscription is active.

**Task 3:** Support renewals. A renewal sends a `Renewed` email on the change date and adds `extension` to the user's current end date. The user's future emails then follow the new end date. A user can therefore get `Upcoming expiration` twice, once for each end date.

**Same-day rule:** Changes and renewals on a day take effect before the scheduled emails of that day.

**Names in this bank entry:** `email_timeline` returns the emails as `Email(day, title, name, plan)` records, `format_timeline` turns records into lines, and `send_emails` prints the lines. The interview asks only for `send_emails`.

## Examples

**Shared input for examples 1 to 3:** The source did not print this input. The bank inferred it from the printed output.

```python
users = [
    {"name": "John",  "plan": "Silver", "account_date": 0, "duration": 30},
    {"name": "Alice", "plan": "Gold",   "account_date": 1, "duration": 15},
]
schedule = {"start": "Welcome", -15: "Upcoming expiration", "end": "Expired"}
```

**Example 1 (Task 3, output from the source):** John moves to Gold on day 5, and Alice renews for 15 days on day 3.

```python
changes = [
    {"name": "John",  "change_date": 5, "new_plan": "Gold"},
    {"name": "Alice", "change_date": 3, "extension": 15},
]
```

```
0:  [Welcome] Subscription for John (Silver)
1:  [Welcome] Subscription for Alice (Gold)
1:  [Upcoming expiration] Subscription for Alice (Gold)
3:  [Renewed] Subscription for Alice (Gold)
5:  [Changed] Subscription for John (Gold)
15: [Upcoming expiration] Subscription for John (Gold)
16: [Upcoming expiration] Subscription for Alice (Gold)
30: [Expired] Subscription for John (Gold)
31: [Expired] Subscription for Alice (Gold)
```

**Example 2 (Task 1, written for this bank):** There are no changes.

```
0: [Welcome] Subscription for John (Silver)
1: [Welcome] Subscription for Alice (Gold)
1: [Upcoming expiration] Subscription for Alice (Gold)
15: [Upcoming expiration] Subscription for John (Silver)
16: [Expired] Subscription for Alice (Gold)
30: [Expired] Subscription for John (Silver)
```

**Example 3 (Task 2, written for this bank):** Only John's plan change on day 5 is given.

```
0: [Welcome] Subscription for John (Silver)
1: [Welcome] Subscription for Alice (Gold)
1: [Upcoming expiration] Subscription for Alice (Gold)
5: [Changed] Subscription for John (Gold)
15: [Upcoming expiration] Subscription for John (Gold)
16: [Expired] Subscription for Alice (Gold)
30: [Expired] Subscription for John (Gold)
```

## Constraints

- The source gives no size limits. Let $U$ be the number of users, $S$ the number of schedule entries, $C$ the number of changes and $R$ the number of renewals.
- `changes` can arrive in any order.

## Variants

1. **Early emails moved to the start (from the source):** A short plan can place an offset email before the account date. For example, a user who joins on day 0 with a 10-day plan and an offset of `-15` gets day -5. One rule skips that email, and another rule sends it on the account date. Support both through `early="skip"` and `early="clamp"`.
2. **Aligned columns (from the example):** The example pads the day label so that the titles line up. Support this through `format_timeline(emails, aligned=True)`.
3. **Shorter session (from the source):** One intern session in Dec 2025 gave 45 minutes. The candidate finished two of the three tasks and got an offer.

## Follow-ups

1. How would you test this? Cover several changes on one day, a plan change after expiry, and an extension that moves the expiry past another event.
2. Which questions would you ask before coding? Consider the allowed schedule keys, a date before the user joined, and the order of emails on one day.
3. Why did you choose your data structures? Compare a `defaultdict` of days with a sorted list.
4. How do you keep emails on the same day in a stable order?
5. What does a long chain of renewals cost, and can you lower it? (The source discusses this cost.)
6. How would you run this as a live service that receives changes over time? (This one was added by the bank.)

## Assumptions

1. **Input behind example 1:** John starts on day 0 with 30 days, Alice starts on day 1 with 15 days, and the only offset is -15. This input reproduces every printed line.
2. **Spacing:** `send_emails` prints one space after the colon, as the stated format shows. The padded form is Variant 2.
3. **Early emails:** The default skips an email whose computed day is before the account date. An email exactly on the account date is sent, and example 1 shows this for Alice on day 1.
4. **Order within a day:** All `Changed` emails come first, then all `Renewed` emails, then scheduled emails. Changes of one kind keep their order in `changes`. Scheduled emails follow the order of `user_accounts` and then the order of `send_schedule`.
5. **Two plan changes on one day:** Both send a `Changed` email, each with its own plan, and the last one in `changes` wins.
6. **Renewal day:** After a renewal on day $d$, end-based emails are sent only on days strictly after $d$. Therefore no end-based email goes out on day $d$ itself, whether it came from the old end date or the new one. A renewal on the end date cancels that day's `Expired` email. A `"start"` email does not depend on the end date, so a renewal never cancels it.
7. **Active period:** A subscription is active from the account date through the current end date, and both days count. A change outside that period is skipped. It sends no email and has no effect. The current end date includes earlier renewals, and it includes renewals listed earlier on the same day.
8. **Same-day plan change and renewal:** The plan change is applied first, so the `Renewed` email shows the new plan.
9. **Schedule keys:** Any integer offset works. Zero means the end date and a positive number means days after it. Any other key raises `ValueError`, including the string `"-15"` and booleans.
10. **Bad input:** These cases raise `ValueError`: a missing field, a negative or non-integer date or duration, an extension below 1, a repeated user name, a change for an unknown user, and a change that has both or neither of `new_plan` and `extension`.
11. **Zero duration:** A duration of 0 is allowed. The start and end emails then share one day.
12. **Inputs stay unchanged:** The function does not modify its arguments.
