# j037: Matching contacts by email domain and preference

**Metadata:** kind coding | topic arrays, hashing and prefix sums | difficulty untagged | roles SWE | level untagged | round phone screen | reported month untagged | mentions 1 (a single report)

**Source:** a reported Stripe interview. Only a two-sentence summary was available. It says to match contacts to people by email domain, and then to filter and rank the matches by the preferences that each person states. It also says that the prompt is long and that reading speed is the main constraint. The row formats, the signatures, the exact rules, the examples, the variants and the follow-ups below are mine.

## Problem

A company wants to suggest contacts to its users. You get two lists of strings, `people` and `contacts`.

- A person row is `person_id,email,preferences`.
- A contact row is `contact_id,email,attributes`.

Attributes are `field=value` items joined by semicolons, such as `role=engineer;city=paris`. Each field holds one value.

Preferences are `field=value|value|...` items joined by semicolons, such as `role=engineer|manager;city=paris|oslo`. The person accepts only the listed values of that field. The items run from the most important field to the least important one. The values inside one item run from the most wanted to the least wanted. The third column of either row may be empty.

The work arrives in three parts, and each part builds on the one before it. Every part returns a dictionary that maps each person id to a list of contact ids. The keys follow the order of `people`, and a person with no result gets an empty list.

- **Part 1, match:** A contact fits a person when both emails have the same domain. Domains ignore letter case. A contact with the person's own email address does not count. List the contacts in input order.
- **Part 2, filter:** Keep a matching contact only when it satisfies every preference item of that person. A contact that lacks a preferred field fails that item.
- **Part 3, rank:** Order the contacts that are left. Compare two contacts on the person's first item, and the one whose value is listed earlier comes first. If they are level, compare them on the second item, and so on. Contacts that are level on every item stay in input order.

Write these functions:

```python
def email_domain(email: str) -> str: ...
def match_by_domain(people: list[str], contacts: list[str]) -> dict[str, list[str]]: ...        # Part 1
def filter_by_preferences(people: list[str], contacts: list[str]) -> dict[str, list[str]]: ...  # Part 2
def rank_matches(people: list[str], contacts: list[str]) -> dict[str, list[str]]: ...           # Part 3
```

`email_domain` returns the lowercase text after the `@`. Malformed input raises `ValueError`.

## Examples

The source shows no examples. All of these are mine.

**People:**

```text
ana,ana@acme.test,role=engineer|manager;city=paris|oslo
ben,ben@acme.test,
cho,cho@birch.test,city=lima
dev,dev@cedar.test,role=engineer
```

**Contacts:**

```text
c1,eli@acme.test,role=manager;city=paris
c2,fay@ACME.test,role=engineer;city=oslo
c3,gil@birch.test,role=engineer;city=rome
c4,hal@acme.test,role=designer;city=paris
c5,ana@acme.test,role=engineer;city=paris
c6,ivy@acme.test,role=engineer;city=paris
c7,jon@eu.acme.test,role=engineer;city=paris
c8,kim@birch.test,role=manager
```

| Person | Part 1 | Part 2 | Part 3 |
|---|---|---|---|
| ana | c1, c2, c4, c6 | c1, c2, c6 | c6, c2, c1 |
| ben | c1, c2, c4, c5, c6 | c1, c2, c4, c5, c6 | c1, c2, c4, c5, c6 |
| cho | c3, c8 | none | none |
| dev | none | none | none |

- Contact c5 is ana's own address, so ana does not see it, but ben does.
- Contact c4 fails ana's role item.
- Contact c8 has no city, so it fails cho's city item.
- For ana, c6 and c2 are both engineers. The first one lives in paris, which ana lists before oslo.

## Constraints

- The source gives no limits. I assume up to $10^5$ people and $10^5$ contacts, and a total output that fits in memory.
- A row has exactly three comma-separated columns. Ids, fields and values hold none of the characters `,` `;` `|` `=` `~`.
- Person ids are distinct, and contact ids are distinct.

## Variants

These variants are mine. The source shows none.

- **Variant A, short list:** `top_matches(people, contacts, limit)` returns only the first `limit` contacts of each Part 3 list.
- **Variant B, shared mail providers:** `match_company_contacts(people, contacts, public_domains)` works like Part 1, but a domain in `public_domains` matches nobody. Two people on the same free mail service are not colleagues.
- **Variant C, subdomains:** `match_with_subdomains(people, contacts)` works like Part 1, but a person also matches contacts on any subdomain of the person's domain. A person at `acme.test` matches `jon@eu.acme.test`. A person at `eu.acme.test` does not match a contact at `acme.test`.
- **Variant D, optional items:** `rank_with_optional(people, contacts)` works like Part 3, but an item may also be written `field~value|value`. Such an item never removes a contact. A contact without a listed value ranks after every contact that has one, at that item. With the preferences `role=engineer|manager;city~oslo`, ana gets c2, c6, c1.

## Follow-ups

These follow-ups are mine. The source shows none.

1. One domain has 50,000 people and 50,000 contacts. What happens to your running time, and what would you change?
2. Contacts are added and removed all day, and a person's page must load quickly. How would you serve it?
3. The two files do not fit in memory. How would you run the job?
4. A product manager wants one score per contact, with weights for the fields. How does that differ from your ranking?
5. The prompt is long and time is short. How do you read it, and what do you test first?

## Assumptions

1. **Fitting domain:** the two domains are equal after lowercasing. Variant C is the only place where a subdomain counts.
2. **Own address:** a contact whose whole email equals the person's email, ignoring case, is left out for that person only.
3. **Preference form:** one ordered list both filters and ranks. The field order comes first, and the value order comes second.
4. **Full ties:** contacts that are level on every item keep the order of the contact list. Ids are never compared.
5. **Empty preferences:** the person accepts every matching contact, in input order.
6. **Case and spaces:** fields and values ignore case, and spaces around any part are trimmed. Ids keep their case.
7. **Repeated value in one item:** the earliest position counts.
8. **Repeated field:** a field that appears twice in one row raises `ValueError`.
9. **Bad email:** an email needs exactly one `@`, a non-empty name, no spaces inside, and a domain with at least two non-empty labels. Anything else raises `ValueError`.
10. **Bad rows:** a wrong column count, an empty or repeated id, or a malformed item raises `ValueError`. This also covers an empty item, as in a trailing semicolon. Outside Variant D, an item with `~` is malformed.
11. **Two contacts with one email:** they stay separate, because their ids differ.
12. **Limit:** `limit` is an integer of at least 0, and 0 gives empty lists. A negative or non-integer limit raises `ValueError`.
