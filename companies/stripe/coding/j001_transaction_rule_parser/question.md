# j001: Transaction rule parser (AI-assisted coding round)

**Metadata:** kind coding | topic stacks, queues and monotonic structures | roles SWE, FDE | level untagged, with notes from staff, senior, SDE-2 and new grad sessions | round onsite coding and tech screen, 60 minutes, with a built-in AI assistant | reported Nov 2026 (last asked 13 Nov 2026) | mentions 20

**Source:** a reported Stripe interview (Nov 2026). A second report from Sep 2026 describes the record-filter variant in a short summary only. The approach panel of the main page was closed, so its content is not here. The mention count covers every task used in this round, and most of them are this parser.

## Problem

You work in HackerRank with a built-in AI chat assistant, and the task comes with a detailed README. You are expected to reach the solution mainly by directing the assistant. The interviewer grades how you prompt it, check its output and reason about it.

You receive a list of rules and a list of transactions. Each rule is a string. It names an action, `accept` or `block`, and then an `if` clause with a condition on the fields of a transaction:

```text
<accept or block> if <condition>
```

All rules of every part live in one processor and run in the order they were added. The first rule whose condition holds gives the decision for that transaction, and the later rules are not evaluated.

- **Part 1:** A condition is one flag field. It holds when the flag is true.
- **Part 2:** A condition can also compare a field with a number, and terms can be joined with `AND` and `OR`. The two words have equal rank here, so a condition reads from left to right.
- **Part 3:** Parentheses can group conditions, and groups can be nested.

Write these names:

```python
class RuleProcessor:
    def __init__(self, default="accept", and_first=False): ...
    def add_rule(self, text): ...            # ValueError for a malformed rule
    def decide(self, transaction): ...       # "accept" or "block"
    def matching_rule(self, transaction): ... # text of the deciding rule, or None

def apply_rules(rules, transactions, default="accept", and_first=False): ...
```

`apply_rules` returns one decision per transaction, in input order. A transaction is a dict from field name to value. The source gives no signatures, so these names are mine.

## Examples

The source gives only these three fragments. It shows no transaction, no output and no full Part 2 rule:

```text
BLOCK if fraud_flag
ACCEPT if trusted_partner
amount > 10000
```

All of the examples below are mine.

**Part 1:** The rules are `BLOCK if fraud_flag` and then `ACCEPT if trusted_partner`.

| transaction | decision |
|---|---|
| `{"fraud_flag": True, "trusted_partner": False}` | `block` |
| `{"fraud_flag": False, "trusted_partner": True}` | `accept` |
| `{"fraud_flag": True, "trusted_partner": True}` | `block` |
| `{"fraud_flag": False, "trusted_partner": False}` | `accept` (default) |

**Part 2:** The rule is `BLOCK if amount > 10000`.

| transaction | decision |
|---|---|
| `{"amount": 10001}` | `block` |
| `{"amount": 10000}` | `accept` |

With `a` true, `b` false and `c` false, the condition `a OR b AND c` is false, because it reads as `(a OR b) AND c`.

**Part 3:** The rule is `BLOCK if (amount > 10000 OR fraud_flag) AND country != "US"`.

| transaction | decision |
|---|---|
| `{"amount": 20000, "fraud_flag": False, "country": "US"}` | `accept` |
| `{"amount": 20000, "fraud_flag": False, "country": "FR"}` | `block` |
| `{"amount": 50, "fraud_flag": True, "country": "FR"}` | `block` |
| `{"amount": 50, "fraud_flag": False, "country": "FR"}` | `accept` |

## Constraints

The source states no limits. These are my choices:

- There are up to $10^4$ rules and up to $10^4$ transactions, and one rule has up to $10^4$ characters.
- Parentheses nest at most 100 levels deep (`MAX_NESTING`). A deeper rule raises `ValueError`.
- About 30 of the 60 minutes may be real coding time in the standard version.

## Variants

1. **String equality:** Part 1 tests whether a field equals a text value, and the field and the value may stand on either side of `=`. The first matching rule wins, a transaction that matches nothing is accepted, and the input is promised to be well formed. Part 2 adds boolean fields with `AND` and `OR`. Part 3 mixes parentheses, equality and both joining words. My example rules are `BLOCK if merchant = "Acme"`, `ACCEPT if "US" = country` and `BLOCK if country != "US"`.
2. **Ordinary precedence (mine):** Only the staff session said that `AND` and `OR` have no precedence. Support the usual reading too, where `AND` binds tighter, through `and_first=True`. Then `a OR b AND c` is true when only `a` is true.
3. **Filter text records (Sep 2026, senior onsite with Codex):** The first input is a set of string rules, such as the card name or the merchant name must not equal some value. The second input is an array of strings that hold transaction records. The candidate directs a Codex agent until every test passes and also writes tests. The grammar, the fields and the output were not given. Write `parse_record(text)`, which returns a dict of text values, and `filter_records(conditions, records)`, which returns the records that satisfy every condition. My example has the conditions `card_name != "Amex"` and `merchant_name != "Land and Sea"`:

   | record | kept |
   |---|---|
   | `id=t1, card_name=Visa, merchant_name=Acme` | yes |
   | `id=t2, card_name=Amex, merchant_name=Bolt` | no |
   | `id=t3, card_name=Visa, merchant_name=Land and Sea` | no |
   | `id=t4, card_name=Visa, merchant_name=Bolt` | yes |

4. **Session with an Opus model:** The candidate and the interviewer talked the whole time while the code was generated. The interviewer then ended the coding and asked for nothing more. The task is the same, and only the style of the round differs.
5. **Forward deployed engineer loop:** The same grading style can apply to a 90 minute React and API extension. You plan, split the work, delegate bounded tasks, review the changes and check caching and UI behavior by hand. This variant has no parser to code.

## Follow-ups

These come from the source:

1. All three parts pass. How would you improve the structure of the Part 3 code that the assistant wrote?
2. The interviewer interrupts and asks about code that you did not type. Why did you accept or reject this suggestion?
3. What happens when a merchant name contains `and` or `or`?
4. Which tests would you write, and why those?
5. The interviewer says that more parts follow than anyone finishes. How does your design take the next grammar change?

These are mine:

6. How would you serve ten thousand rules at high request rates?
7. How would you explain a decision to a merchant or an auditor?
8. How would you change a rule safely in production?

## Assumptions

- **Letter case:** Action words, `if`, `AND`, `OR`, `true` and `false` match in any case, because the source shows both `BLOCK` and `accept`. These words are reserved and cannot be field names. Field names and text values are case sensitive. Decisions are returned in lower case.
- **Default action:** An unmatched transaction is accepted. One version states this, and the main version is silent, so `default` can change it.
- **Precedence:** `AND` and `OR` have equal rank and read from left to right, as in the staff session. Other versions do not state a rule, so confirm it.
- **Skipped terms:** A term that cannot change the result is not evaluated, and neither is any rule after the match. Bad data that only those would read raises no error.
- **Text values:** A text value in a rule sits in single or double quotes and has no escape character. Words such as `and` inside the quotes are part of the value. An unquoted word next to a comparison raises `ValueError`.
- **Comparisons:** The operators are `>`, `>=`, `<`, `<=`, `=`, `==` and `!=`, and `==` means `=`. The source names only `>`, `=` and the idea of not equal. Exactly one side is a field and the other side is a literal. The field may be on either side, so `10000 < amount` means `amount > 10000`. Chains such as `1 < amount < 5` are malformed.
- **Ties:** `amount > 10000` is false at exactly 10000, and `amount >= 10000` is true there.
- **Numbers:** A number has an optional minus sign, ASCII digits and an optional decimal part. Comparison is exact in decimal, so the float `10.1` equals `10.10`. Thousands separators and exponents are malformed.
- **Order operators:** `>`, `>=`, `<` and `<=` need a number. Text and boolean literals work only with `=` and `!=`.
- **Missing fields:** A field that is absent or `None` makes a flag false. It differs from every literal, so `!=` is true and every other comparison is false.
- **Wrong types:** A flag must hold a real boolean. A comparison between different types raises `ValueError`, and so does an infinite or NaN amount. This stops the text `"false"` from counting as true.
- **Malformed rules:** `add_rule` raises `ValueError` and keeps the earlier rules. One version promises valid input, and the check costs little.
- **Empty inputs:** An empty rule list gives the default for each transaction, and an empty transaction list gives an empty list.
- **Records:** A record is a list of `field=value` pairs with commas between them. A value may sit in double quotes, and then it may hold commas. Spaces around names and unquoted values are dropped. Every value stays text, so an order comparison on a record raises `ValueError`. A repeated field, a bad name or an empty record raises `ValueError`.
- **Record rules:** A record rule is a bare condition with no action. A record must satisfy all of them, and repeated records stay repeated.
