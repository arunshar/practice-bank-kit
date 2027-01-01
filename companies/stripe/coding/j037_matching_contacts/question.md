# j037: Matching contacts by email domain and preference

**Metadata:** kind coding | topic arrays, hashing and prefix sums | difficulty medium | roles SWE | level untagged | round phone screen | reported Jun 2026 (last asked 10 Jun 2026) | mentions 1, which the source labels as a single report

**Source:** a reported Stripe interview (Jun 2026). The source gives the three parts, and it says that the input arrives on standard input. It gives no row format, no output format and no example. The formats, the signatures, the tie rules, the examples, the variants and the follow-ups below are mine.

**Round context:** The task was new in the middle of 2026. The prompt is long, so fast reading decides how far you get. Most people who meet it for the first time run out of time, and one candidate stopped after Part 2. Not everybody is given Part 3, so plan your reading time. Practice the code that reads standard input before the interview.

## Problem

A company wants to suggest contacts to its users. Your program reads a list of people and a list of contacts from standard input, and it prints the contacts that suit each person.

**Input:** The first line holds the number of person rows, and the rows follow. The next line holds the number of contact rows, and those rows follow.

- A person row is `person_id,email,preferences`.
- A contact row is `contact_id,email,attributes`.

Attributes are `field=value` items joined by semicolons, such as `role=engineer;city=paris`. Each field holds one value.

Preferences are `field=value|value|...` items joined by semicolons, such as `role=engineer|manager;city=paris|oslo`. The person accepts only the listed values of that field. The items run from the most important field to the least important one. The values inside one item run from the most wanted to the least wanted. The third column of either row may be empty.

**Output:** Print one line per person, in input order. The line holds the person id and then the contact ids, joined by commas. A person with no result gets a line with the id alone.

- **Part 1, match:** A contact fits a person when both emails have the same domain. The domain is the text after the last `@`, and it ignores letter case. A contact with the person's own email address does not count. List the contacts in input order.
- **Part 2, filter and sort:** Keep a matching contact only when it satisfies every preference item of that person. A contact that lacks a preferred field fails that item. Then order the contacts that are left. Compare two contacts on the person's first item, and the one whose value is listed earlier comes first. If they are level, compare them on the second item, and so on. Contacts that are level on every item stay in input order.
- **Part 3, wildcards:** A preferred value may contain `*`, which stands for any run of characters, including none. So `eng*` accepts `engineer`, and `*` accepts any value. When several values of one item fit a contact, the one listed earliest decides the place.

Write these functions:

```python
def read_rows(text: str) -> tuple[list[str], list[str]]: ...    # person rows, contact rows
def email_domain(email: str) -> str: ...
def match_by_domain(people, contacts) -> dict[str, list[str]]: ...                  # Part 1
def rank_matches(people, contacts, wildcards=False) -> dict[str, list[str]]: ...    # Parts 2 and 3
def matches(rule: str, value: str, wildcards: bool = False) -> bool: ...
def solve(text: str, part: int) -> str: ...                     # whole input text to output text
def main(part: int = 3) -> None: ...                            # standard input to standard output
```

The dictionaries map each person id to a list of contact ids, in the order of the people. `matches` compares one preferred value with one contact value.

**Checkpoint (mine):** `filter_by_preferences(people, contacts)` returns the result of the filter in Part 2 before the sort. The tests call it, so that you can check half of Part 2 alone.

## Examples

The source shows no examples. All of these are mine.

**Input for Parts 1 and 2:**

```text
4
ana,ana@acme.test,role=engineer|manager;city=paris|oslo
ben,ben@acme.test,
cho,cho@birch.test,city=lima
dev,dev@cedar.test,role=engineer
8
c1,eli@acme.test,role=manager;city=paris
c2,fay@ACME.test,role=engineer;city=oslo
c3,gil@birch.test,role=engineer;city=rome
c4,hal@acme.test,role=designer;city=paris
c5,ana@acme.test,role=engineer;city=paris
c6,ivy@acme.test,role=engineer;city=paris
c7,jon@eu.acme.test,role=engineer;city=paris
c8,kim@birch.test,role=manager
```

| Output of Part 1 | After the filter only | Output of Part 2 |
|---|---|---|
| `ana,c1,c2,c4,c6` | `ana,c1,c2,c6` | `ana,c6,c2,c1` |
| `ben,c1,c2,c4,c5,c6` | `ben,c1,c2,c4,c5,c6` | `ben,c1,c2,c4,c5,c6` |
| `cho,c3,c8` | `cho` | `cho` |
| `dev` | `dev` | `dev` |

- Contact c5 is ana's own address, so ana does not see it, but ben does.
- Contact c4 fails ana's role item.
- Contact c8 has no city, so it fails cho's city item.
- For ana, c6 and c2 are both engineers. The first one lives in paris, which ana lists before oslo.

**Input for Part 3:** The contacts stay the same, and the people become these rows.

```text
4
ana,ana@acme.test,role=des*|*;city=paris|*
ben,ben@acme.test,role=*er;city=*s|*
cho,cho@birch.test,city=*
dev,dev@cedar.test,role=*
```

**Output of Part 3:**

```text
ana,c4,c1,c6,c2
ben,c1,c4,c5,c6,c2
cho,c3
dev
```

The designer comes first for ana. Contact c8 still fails for cho, because it has no city at all.

## Constraints

- The source gives no limits. I assume up to $10^5$ people and $10^5$ contacts, and a total output that fits in memory.
- A row has exactly three comma-separated columns. Ids, fields and values hold none of the characters `,` `;` `|` `=` `~`.
- Person ids are distinct, and contact ids are distinct.

## Variants

These variants are mine. The source shows none. They use exact values, as in Part 2.

- **Variant A, short list:** `top_matches(people, contacts, limit)` returns only the first `limit` contacts of each Part 2 list.
- **Variant B, shared mail providers:** `match_company_contacts(people, contacts, public_domains)` works like Part 1, but a domain in `public_domains` matches nobody. Two people on the same free mail service are not colleagues.
- **Variant C, subdomains:** `match_with_subdomains(people, contacts)` works like Part 1, but a person also matches contacts on any subdomain of the person's domain. A person at `acme.test` matches `jon@eu.acme.test`. A person at `eu.acme.test` does not match a contact at `acme.test`.
- **Variant D, optional items:** `rank_with_optional(people, contacts)` works like Part 2, but an item may also be written `field~value|value`. Such an item never removes a contact. A contact without a listed value ranks after every contact that has one, at that item. With the preferences `role=engineer|manager;city~oslo`, ana gets c2, c6, c1.

## Follow-ups

These follow-ups are mine. The source shows none.

1. One domain has 50,000 people and 50,000 contacts. What happens to your running time, and what would you change?
2. Contacts are added and removed all day, and a person's page must load quickly. How would you serve it?
3. The two files do not fit in memory. How would you run the job?
4. A product manager wants one score per contact, with weights for the fields. How does that differ from your ranking?
5. The prompt is long and time is short. How do you read it, and what do you test first?
6. A wildcard may now also stand in a person's domain, as in `*.acme.test`. What changes?

## Assumptions

1. **Fitting domain:** the two domains are equal after lowercasing. Variant C is the only place where a subdomain counts.
2. **Own address:** a contact whose whole email equals the person's email, ignoring case, is left out for that person only.
3. **Preference form:** one ordered list both filters and ranks. The field order comes first, and the value order comes second.
4. **Full ties:** contacts that are level on every item keep the order of the contact list. Ids are never compared.
5. **Empty preferences:** the person accepts every matching contact, in input order.
6. **Case and spaces:** fields and values ignore case, and spaces around any part are trimmed. Ids keep their case. `matches` itself compares letter case, because the rows are already lowercase when it runs.
7. **Repeated value in one item:** the earliest position counts.
8. **Repeated field:** a field that appears twice in one row raises `ValueError`.
9. **Where a star works:** only in a preferred value, and only in Part 3. In Part 2 and in a contact's attributes, `*` is an ordinary character. A question mark and square brackets are ordinary characters everywhere.
10. **Bad email:** an email needs an `@`, a non-empty name before the last `@`, no spaces inside, and a domain with at least two non-empty labels. Anything else raises `ValueError`.
11. **Bad rows:** a wrong column count, an empty or repeated id, or a malformed item raises `ValueError`. This also covers an empty item, as in a trailing semicolon. Outside Variant D, an item with `~` is malformed.
12. **Bad input text:** a count that is not made of the ten ASCII digits, missing rows, or text after the last row raises `ValueError`. Blank lines at the end are ignored.
13. **Two contacts with one email:** they stay separate, because their ids differ.
14. **Part and limit:** a `part` outside 1 to 3 raises `ValueError`. The `limit` is an integer of at least 0, and 0 gives empty lists. A negative or non-integer limit raises `ValueError`.
