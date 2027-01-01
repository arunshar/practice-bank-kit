# j035: Six degrees of collusion: fraud ring size and block decision

**Metadata:** kind: coding | topic: graph traversal, topological order and union-find | roles: SWE | level: not tagged | round: online assessment on HackerRank, 60 minutes | reported month: Jun 2026 (last asked 24 Jun 2026) | mentions: 1 (a single report) | difficulty: medium

**Source:** a reported Stripe interview (Jun 2026). The three tasks, the signatures, the row formats, the rules for the average and for a missing target, and Examples 1 to 3 come from the source. Example 4, the limits, the variants, the follow-ups and the validation rules are ours.

## Problem

A payments platform wants to find groups of user accounts that work together to commit fraud. You get a transaction log as a list of strings. Accounts are connected when they share an identifier, such as a device or a credit card. The problem comes as three tasks, and each task adds one field to the strings.

A user can appear in many strings with different identifiers. One user who uses two devices connects those two devices.

**Task 1, direct links:** Each string is `user_id,device_id`. Return the users who have used at least one device that the target user has used. Count one step only, and do not follow chains. Sort the result in ascending text order, and leave out the target user.

```python
def find_direct_links(transactions: list[str], target_user: str) -> list[str]
```

**Task 2, fraud ring size:** Each string is `user_id,device_id,credit_card`. A fraud ring holds every user who can be reached through any chain of shared devices and shared cards. Suppose A shares a device with B, and B shares a card with C. Then all three are in one ring. Return the number of different users in the target's ring, and count the target. Return 0 when the target is not in the log.

```python
def fraud_ring_size(transactions: list[str], target_user: str) -> int
```

**Task 3, risk scoring:** Each string is `user_id,device_id,credit_card,risk_score`. The score is a whole number from 0 to 100, and it is the same in every string of one user. Return the text `"true"` when the target's ring must be blocked, and `"false"` otherwise.

- Block the ring when the average score of its users is strictly greater than 75. Each user counts once, however many strings the user has.
- A user with a score of 0 is trusted. Trusted users still connect the other users of the ring. They are left out of both the sum and the count of the average.
- Return `"false"` when every user of the ring is trusted, and when the target is not in the log.

```python
def should_block_ring(transactions: list[str], target_user: str) -> str
```

## Examples

**Example 1 (Task 1, from the source):** The strings are `Alice,D1`, `Bob,D1`, `Charlie,D2`, `David,D3` and `Eve,D1`. For target `Alice` the result is `["Bob", "Eve"]`, because both used `D1`.

**Example 2 (Task 2, from the source):** The strings are `Alice,D1,CC1`, `Bob,D1,CC2`, `Charlie,D2,CC2`, `David,D3,CC3` and `Eve,D3,CC4`. For target `Alice` the result is `3`. Alice and Bob share `D1`, and Bob and Charlie share `CC2`. David and Eve form another ring.

**Example 3 (Task 3, from the source):** The strings are `Alice,D1,CC1,90`, `Bob,D1,CC2,0` and `Charlie,D2,CC2,80`. For target `Alice` the result is `"true"`. Bob connects the other two but does not count, so the average is (90 + 80) / 2 = 85.

**Example 4 (ours):**

```text
ana,dev1,card1,90
ben,dev1,card2,0
cam,dev3,card2,60
dee,dev4,card4,95
ana,dev5,card5,90
eli,dev5,card6,78
fay,card4,dev4,20
```

- **Ring of ana:** It holds ana, ben, cam and eli, so its size is 4. The counted scores are 90, 60 and 78. Their average is 76, so the result is `"true"`.
- **Exact tie:** With a score of 57 for cam, the average is exactly 75 and the result is `"false"`.
- **Dee and fay:** Fay's device has the same text as dee's card, and fay's card has the same text as dee's device. Different kinds of identifier do not match, so both rings have size 1.
- **Direct links:** With only the first two fields, the direct links of ana are `["ben", "eli"]`, and the direct links of ben are `["ana"]`.

## Constraints

The source states no limits. We plan for these:

- There can be up to about $10^5$ strings.
- One chain of links can pass through every user.
- Many users can share one identifier.
- The input must not be changed.

## Variants

The source shows no variants. All of these are ours. They use the Task 3 strings unless the text says otherwise, and the results refer to Example 4.

1. **Trusted users do not connect others:** `ring_size_without_trusted(transactions, target_user)` ignores every string of a trusted user before it finds the ring. A trusted target gives 1, and an unknown target gives 0. For ana the result is `2`, because only ana and eli stay together.
2. **Scores that differ between rows:** One user may now have a different score in each string. `should_block_by_rows(transactions, target_user)` averages over the strings of the ring that have a score above 0, and the limit stays at 75. For ana the average is (90 + 60 + 90 + 78) / 4 = 79.5, so the result is `"true"`.
3. **Limited degrees:** `ring_size_within(transactions, target_user, max_degrees)` takes the Task 2 strings. It counts only users who are at most `max_degrees` direct links away from the target, where a shared device or a shared card is one link. For target cam, the limits 0, 1, 2 and 3 give the sizes 1, 2, 3 and 4.
4. **Every ring to block:** `rings_to_block(transactions)` applies the Task 3 rule to every ring. It returns the sorted member list of each blocked ring, and the rings are ordered by their first member. The example gives `[["ana", "ben", "cam", "eli"], ["dee"]]`.
5. **Strings arrive over time:** `RingTracker()` has `add(transaction)`, `ring_size(user)` and `should_block(user)`. The answers cover the strings added so far.
6. **A rule from the caller:** This is an earlier version from this bank. `should_block_custom(transactions, target_user, risk_scores, trusted, threshold)` takes the Task 2 strings, a dictionary of scores and a separate collection of trusted users. It returns `True` when the untrusted users of the ring average at least `threshold`, so a tie blocks here. With ben as the only trusted user, threshold 76 gives `True` and threshold 77 gives `False`.

## Follow-ups

The source shows no follow-ups. These are likely ones that we added.

1. The platform adds a third kind of identifier, such as an IP address. What changes in your code?
2. A public device, such as a library computer, links thousands of honest users. What do you do?
3. Should a trusted user be able to connect two groups of untrusted users?
4. Is the average a good rule for this decision? How could a ring game it?
5. What changes when a link expires or a transaction is deleted?
6. The log does not fit on one machine. How do you find the rings?
7. An analyst asks why a user was blocked. What do you show?
8. How would you test this code during the assessment?

## Assumptions

The source leaves these points open, and each answer is our choice.

1. **Fields:** Quotes have no special meaning, so a field cannot contain a comma. Spaces around a field are removed. After that, text is compared character by character, so `D1` and `d1` differ.
2. **Empty identifiers:** An empty device or card matches nothing, including another empty one. The string still puts its user in the log.
3. **Kinds of identifier:** A device matches only a device, and a card matches only a card.
4. **Bad strings:** A wrong number of fields, an empty user id or a value that is not a string raises `ValueError`. So does one bare string in place of the list.
5. **Score text:** A score has one to three ASCII digits and a value from 0 to 100. Any other text raises `ValueError`.
6. **Conflicting scores:** The source promises one score per user. Two different scores for one user raise `ValueError`, even when the user is in another ring. Variant 2 is the exception.
7. **Unknown target in Task 1:** The source gives the answer for Tasks 2 and 3 only. Task 1 returns an empty list.
8. **Repeated strings:** The same string may appear twice. It changes nothing in the three tasks, and it counts twice in Variant 2.
9. **Ring of one:** A user with no links is a ring of size 1, and the same rule decides whether to block it.
10. **Degrees:** `max_degrees` is a whole number of at least 0, and any other value raises `ValueError`.
11. **Tracker:** A rejected string changes nothing. An unknown user has ring size 0 and the answer `"false"`.
12. **Variant 6:** Scores and the threshold are integers from 0 to 100. An untrusted member of the judged ring with no score raises `ValueError`, and so does one bare string as `trusted`. An unknown target and a ring of trusted users both give `False`.
