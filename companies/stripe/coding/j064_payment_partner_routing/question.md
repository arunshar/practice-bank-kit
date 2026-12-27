# j064: Payment partner routing (balanced and percentage-based)

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** untagged. **Level:** untagged. **Round:** AI-enabled round. **Reported month:** Nov 2026. **Mentions:** 1. **Difficulty:** untagged.

**Source:** a reported Stripe interview (Nov 2026). The full problem statement was available. The hint and solution panels were closed.

## Problem

You build a router for a payment system. Payment requests arrive in order, and you choose a partner bank for each one before you see the next.

You are given these values:

- `partners` maps a country to a currency to an ordered list of bank names.
- `availability` maps a bank name to `true` or `false`. A bank that is not in this map is available.
- `requests` is a list of `[country, currency]` pairs.

A group is one (country, currency) pair. The router keeps a separate history for each group. If a group has no available bank, the answer for that request is `NONE`.

**Part 1, mode `round_robin`:** You choose only among the available banks of the group. You pick the bank that has received the fewest requests of this group so far. The bank that comes earlier in the list wins a tie.

**Part 2, mode `percentage`:** A `weights` map is added. Its keys have the form `"country:currency"`, and each value maps a bank to a weight. For example, `{"US:USD": {"chase": 70, "bank_of_america": 30}}` asks for a 70 to 30 split. The router must be deterministic and stay close to the split. Only the available banks count, and their weights are rescaled among themselves. For the n-th request of a group, you pick the available bank with the largest value of

`weight * n - assigned_count * total_available_weight`

Here `assigned_count` is the number of requests of this group that the bank already has. The earlier bank wins a tie. If the total available weight is 0, you use the rule of Part 1.

**Program form:** The input is one JSON object on standard input with the keys `partners`, `availability`, `mode`, `weights` and `requests`. The output is one line with the chosen banks, separated by single spaces.

**Functions to write (my naming):**

- `route_requests(partners, availability, requests, mode="round_robin", weights=None)` returns a list with one bank name or `NONE` per request.
- `run(text)` takes the JSON text and returns the output line.

## Examples

**Example 1 (from the source):**

```json
{"partners":{"US":{"USD":["chase","bank_of_america"],"EUR":["wells","bank_of_america"]},"UK":{"USD":["symphony","tello"],"EUR":["bakn2","bank9"]}},
 "availability":{},"mode":"round_robin","weights":{},
 "requests":[["US","USD"],["US","USD"],["US","USD"],["US","USD"]]}
```

Output: `chase bank_of_america chase bank_of_america`

The source shows no other example. The examples below are mine.

**Example 2 (percentage):** The group `US:USD` has the banks `["a", "b"]` with the weights 70 and 30. Ten requests give `a b a a a b a a b a`.

**Example 3 (unavailable bank):** The banks are `["a", "b", "c"]` with the weights 50, 25 and 25, and `a` is unavailable. Four requests give `b c b c`.

**Example 4 (no bank):** `chase` and `bank_of_america` are both unavailable. A request for `["US","USD"]` gives `NONE`. A request for a group that does not exist also gives `NONE`.

## Constraints

- There are at most 100,000 requests.
- There are at most 1,000 banks in total.

## Variants

The source has two rounds, which are Parts 1 and 2 above. The variants below are mine.

1. **Banks go down and come back:** `PartnerRouter(partners, availability=None, mode="round_robin", weights=None)` has `route(country, currency)` and `set_available(bank, available)`. It applies the same rules to one request at a time, and the history is never cleared.
2. **A clean start after a change:** `ResetOnChangeRouter` has the same interface. When a bank's availability really changes, every group that lists the bank forgets its history.
3. **Turns in list order:** `RotatingRouter(partners, availability=None)` has the same two methods and no weights. Each group gives the next request to the first available bank after the one it chose last, wrapping around the list.

## Follow-ups

The source shows no follow-ups. These are mine.

1. The mode is called round-robin. Is the rule the same as taking turns in list order?
2. A bank is down for an hour and then returns. What happens to it under your rule?
3. How far can a bank's actual share drift from its weight?
4. Can you make this faster when there are many banks per group?
5. Many server processes route at the same time. How do you keep the split?
6. The weights change while the service runs. What do you do?
7. A chosen bank rejects the payment or times out. What happens next?

## Assumptions

1. **Missing group:** A group that is not in `partners`, or has an empty list, gives `NONE`.
2. **Missing weights:** A bank or group that is not in `weights` has weight 0. Weights for banks outside the group are ignored.
3. **Weight values:** Weights are integers of 0 or more. They do not need to add up to 100.
4. **Ties:** The earlier position in the group's list wins every tie.
5. **Zero total:** When the available weights add up to 0, the pick follows the fewest-requests rule with the same history.
6. **Meaning of n:** n is one more than the number of requests of the group that already received a bank. A `NONE` answer adds nothing to the history.
7. **Availability:** It is fixed during one call of `route_requests`. Its values must be real booleans.
8. **Names:** A bank name is a non-empty string without white space, is not `NONE`, and appears once per group. Country and currency codes are non-empty and contain no colon.
9. **Bank limit:** I read the limit of 1,000 as the total length of all bank lists. The code does not enforce either limit.
10. **Bad input:** It raises `ValueError`.
