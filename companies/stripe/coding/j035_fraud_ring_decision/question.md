# j035: Six degrees of collusion: fraud ring size and block decision

**Metadata:** kind: coding | topic: graph traversal, topological order and union-find | roles: SWE | level: not tagged | round: online assessment, 60 minutes | reported month: not tagged | mentions: 1 (a single report)

**Source:** a reported Stripe interview (month not given). Only a two-line summary was available, and its last words were cut off. It names three steps: parse transaction strings to link users who share identifiers, find the size of the target user's fraud ring, and decide whether to block the ring from an average risk score that treats trusted users differently. The input format, the signatures, the three-part split, the limits and all example data are ours.

## Problem

A payments platform wants to find groups of users who work together to commit fraud. You get a list of transaction strings. Each string has five fields, separated by commas:

`transaction_id,user_id,email,device_id,card_id`

The last three fields are identifiers. Any of them may be empty. Two users are linked directly when they have used the same email, the same device or the same card. They may do so in any of their transactions. A user can appear in many transactions.

The fraud ring of a user holds that user and everyone who can be reached from that user through a chain of direct links.

**Part 1: direct links:** Write `direct_links(transactions, target)`. It returns the sorted list of users who are linked directly to the target. The target is not in the list.

**Part 2: ring size:** Write `ring_size(transactions, target)`. It returns the number of users in the target's ring, and it counts the target.

**Part 3: block decision:** Write `should_block(transactions, target, risk_scores, trusted, threshold)`. `risk_scores` maps a user to a whole number from 0 to 100. `trusted` is a collection of users that the platform trusts. Take the average risk score of the ring members who are not trusted. Return `True` when this average is at least `threshold`, and `False` otherwise. Return `False` when every member of the ring is trusted.

Trusted users still belong to the ring, and they still link other users. They are left out of the average only.

## Examples

The source shows no examples. All of these are ours.

```text
T1,ana,a@x.test,dev1,card1
T2,ben,b@x.test,dev1,card2
T3,cam,c@x.test,dev3,card2
T4,dee,d@x.test,dev4,card4
T5,ana,a2@x.test,dev5,card5
T6,eli,,dev5,card6
T7,fay,dev4,dev7,card7
```

The risk scores are ana 90, ben 80, cam 70, dee 95, eli 10 and fay 20.

**Example 1 (Part 1):** `direct_links(transactions, "ana")` is `["ben", "eli"]`. Ben shares `dev1` with ana, and eli shares `dev5`. Cam shares nothing with ana directly.

**Example 2 (Part 2):** `ring_size(transactions, "ana")` is `4`. The ring is ana, ben, cam and eli. Cam joins through ben, because both used `card2`.

**Example 3 (Part 2):** `ring_size(transactions, "dee")` is `1`. Fay has the text `dev4` in the email field, and dee has it in the device field. These are different kinds of identifier, so they do not match.

**Example 4 (Part 3):** The target is ana.

| trusted | threshold | scores in the average | average | result |
|---|---|---|---|---|
| eli | 80 | 90, 80, 70 | 80 | `True` |
| eli | 81 | 90, 80, 70 | 80 | `False` |
| nobody | 80 | 90, 80, 70, 10 | 62.5 | `False` |
| ana, ben, cam, eli | 0 | none | none | `False` |

## Constraints

The source states no limits. We plan for these:

- There can be up to about $10^5$ transactions.
- One chain of links can pass through every user.
- Many users can share one identifier.
- Risk scores and the threshold are whole numbers from 0 to 100.
- The input must not be changed.

## Variants

The source shows no variants. All of these are ours. The first one covers the other reading of the cut-off sentence, and the third one follows the words "six degrees" in the title.

1. **Trusted users do not link others:** `ring_size_without_trusted(transactions, target, trusted)` ignores every transaction of a trusted user before it finds the ring. It returns the size of what is left around the target. A trusted target gives 1. For target ana and trusted user ben, the example gives `2`, because only ana and eli stay together.
2. **Risk score on each transaction:** Each string has a sixth field, which is the risk score of that transaction. `should_block_by_transactions(scored_transactions, target, trusted, threshold)` averages over the transactions of the untrusted ring members. So a user with many transactions counts more. Add the scores 90, 80, 70, 95, 30, 10 and 20 to T1 through T7. With target ana and trusted user eli, the average is (90 + 80 + 70 + 30) / 4 = 67.5. The result is `True` for threshold 67 and `False` for threshold 68.
3. **Limited degrees:** `ring_size_within(transactions, target, max_degrees)` counts only users who are at most `max_degrees` direct links away from the target. For target cam, the limits 0, 1, 2 and 3 give the sizes 1, 2, 3 and 4.
4. **Every ring to block:** `rings_to_block(transactions, risk_scores, trusted, threshold)` applies the Part 3 rule to every ring. It returns the sorted member list of each blocked ring, and the rings are ordered by their first member. With trusted user eli and threshold 80, the example gives `[["ana", "ben", "cam", "eli"], ["dee"]]`.
5. **Transactions arrive over time:** `RingTracker(risk_scores, trusted, threshold)` has `add(transaction)`, `ring_size(user)` and `should_block(user)`. The answers cover the transactions added so far.

## Follow-ups

The source shows no follow-ups. These are likely ones that we added.

1. A public device, such as a library computer, links thousands of honest users. What do you do?
2. Should a trusted user be able to connect two groups of untrusted users?
3. Is the average a good rule for this decision? How could a ring game it?
4. What changes when a link expires or a transaction is deleted?
5. The transactions do not fit on one machine. How do you find the rings?
6. An analyst asks why a user was blocked. What do you show?
7. How would you test this code during the assessment?

## Assumptions

1. **String format:** The source does not give one. We use five comma-separated fields. Quotes have no special meaning, so a field cannot contain a comma.
2. **Spaces and case:** Spaces around a field are removed. After that, text is compared character by character, so `A@x.test` and `a@x.test` differ.
3. **Empty identifiers:** An empty identifier matches nothing, including another empty one. A transaction with three empty identifiers still puts its user in the data.
4. **Kinds of identifier:** An email matches only an email, a device only a device, and a card only a card.
5. **Bad strings:** A wrong number of fields, an empty transaction id, an empty user id, a repeated transaction id or a value that is not a string raises `ValueError`.
6. **Unknown target:** A target that appears in no transaction raises `ValueError`. This applies to `RingTracker` queries too.
7. **Where trust applies:** The summary was cut off after it said that trusted users are excluded. We exclude them from the average only. They count in the ring size and they link other users. Variant 1 covers the other reading.
8. **Average per user:** Each untrusted member counts once, no matter how many transactions the member has. Variant 2 averages per transaction.
9. **Threshold tie:** An average that equals the threshold blocks the ring. The comparison is exact, with no rounding.
10. **No untrusted member:** There is no average in this case, so the ring is not blocked, even when the threshold is 0.
11. **Ring of one:** A user with no links is a ring of size 1, and the same rule decides whether to block it.
12. **Scores:** Every score and the threshold must be an integer from 0 to 100. Booleans, floats and values outside the range raise `ValueError`. In Variant 2, the score text may hold only the ten ASCII digits.
13. **Missing scores:** An untrusted member of the ring being judged must have a score, or `ValueError` is raised. A trusted user needs no score. A user in another ring needs none in Part 3.
14. **Trusted collection:** It may name users who appear in no transaction. One bare string raises `ValueError`, because it is almost surely a mistake.
15. **Degrees:** `max_degrees` is a whole number of at least 0, and any other value raises `ValueError`.
16. **Tracker:** A rejected transaction changes nothing. `add` raises `ValueError` when it meets an untrusted user with no score.
17. **Block scope:** A `True` answer is a decision about the whole ring. What happens to trusted members after that is a policy question, which Follow-up 2 discusses.
