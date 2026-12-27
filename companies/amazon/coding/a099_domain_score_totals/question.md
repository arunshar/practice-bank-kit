# a099: Domain score accumulation

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** not given | **Round:** coding round | **Reported month:** not given | **Difficulty:** not given | **Mentions:** 1

**Source:** a reported Amazon interview (month not given). Only a title and a short, cut-off summary were available. The rule for a score and one formula come from it. The interface, the numbers, the limits, the variants and the follow-ups are mine.

## Problem

Internet names are written as labels joined by dots, such as `mail.domain.com`. The parent of a name is what remains after you drop its first label, so `domain.com` is the parent of `mail.domain.com`, and `com` is the parent of `domain.com`.

You get a table that gives an integer score to names at any level. The total of a name is its own score plus the scores of its parent, its parent's parent and so on, up to the last label.

A listed name is a **leaf** when no other listed name sits below it. Write `leaf_scores(scores)`, which takes a mapping from name to score and returns a dictionary from each leaf to its total.

## Examples

This formula is the only example in the source, and it has no numbers.

```text
total(mail.domain.com) = score(mail.domain.com) + score(domain.com) + score(com)
```

These examples are mine.

| Table | Result |
|---|---|
| `com: 1, domain.com: 10, mail.domain.com: 100` | `mail.domain.com: 111` |
| `com: 1, domain.com: 10, mail.domain.com: 100, web.domain.com: 200, org: 5` | `mail.domain.com: 111, web.domain.com: 211, org: 5` |
| `com: 1, a.b.com: 7` | `a.b.com: 8` (`b.com` is not listed and adds 0) |
| `domain.com: 10, mydomain.com: 3` | `domain.com: 10, mydomain.com: 3` (neither name is below the other) |

## Constraints

The source gives no limits. Use these limits of mine as the target.

- The table has up to $10^5$ names, and all names together have up to $5 \times 10^6$ characters.
- A name may have thousands of labels in a stress test, although real host names have at most 127.
- Scores are integers and may be zero or negative.

## Variants

All of these are mine, because the source shows none.

1. **Any host:** Write `total_score(scores, hostname)`, which returns the total of one name. The name may be a leaf, a middle name, or a name that is not in the table.
2. **Table that changes:** Write a class `DomainScores(scores=None)` with `set_score(domain, score)`, `remove(domain)`, `total(hostname)` and `leaf_totals()`. Adding a name below a leaf, or removing one, can change which names are leaves.
3. **Best leaf:** Write `best_leaf(scores)`, which returns the pair `(name, total)` for the leaf with the largest total.

## Follow-ups

All of these are mine.

1. Reads are far more common than score changes. Would you store the totals, and what would a change then cost?
2. The interviewer flips the direction: each name should report the sum of its own score and all scores below it. What changes?
3. The table may hold wildcard rules such as `*.domain.com`. How do you support them?
4. The table no longer fits on one machine. How do you split it?

## Assumptions

- **Input format:** The table is a mapping from string to int. The source does not give a format.
- **Missing parent:** A name that is not listed adds 0. This is the point that the source leaves open.
- **Leaf:** Only listed names can be leaves. A listed name with score 0 still counts as listed.
- **Unknown host:** `total_score` and `total` add the listed parents of an unlisted host. The answer is 0 when none is listed.
- **Whole labels:** Names match label by label, so `domain.com` is not a parent of `mydomain.com`.
- **Letter case:** Names are compared and returned in lower case. Two table entries that become equal in lower case raise `ValueError`.
- **Bad names:** A name that is not a string, contains whitespace, or has an empty label raises `ValueError`. This covers the empty string, a leading dot, a double dot and a trailing dot.
- **Bad scores:** A score that is not an int raises `ValueError`. A bool is also rejected.
- **Empty table:** `leaf_scores` returns an empty dictionary, and `best_leaf` returns `None`.
- **Ties:** `best_leaf` returns the name that comes first in string order when totals are equal.
- **Repeated set and missing remove:** `set_score` replaces an existing score. `remove` raises `KeyError` when the name is not listed, and it does not remove the names below it.
- **Output order:** The result dictionaries may be in any order.
