# t005: Ordered IP and CIDR firewall rules

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE, Infra Eng | **Level:** untagged | **Round:** phone screen and onsite coding, 55 minutes | **Reported:** Aug 2026 | **Mentions:** 11 | **Difficulty:** medium | **Frequency:** high

**Source:** a reported Databricks interview (Aug 2026). The full question page was available.

## Problem

A firewall holds an ordered list of rules. Each rule has two parts:

- **Action:** The text `"ALLOW"` or `"DENY"`.
- **Target:** One IPv4 address such as `"10.0.0.1"`, or a CIDR block such as `"192.168.1.0/24"`.

A CIDR block is written `address/prefix`. The prefix counts the leading bits, out of 32, that every address in the block shares. The other bits can take any value, so a `/24` block holds 256 addresses.

For one address, try the rules in list order. The first rule whose target contains the address decides the answer, and later rules cannot override it. When no rule contains the address, the answer is `"DENY"`.

Write this function:

```python
def check_firewall(rules: list[dict[str, str]], ip: str) -> str: ...
```

Each rule is a dict with the keys `"action"` and `"cidr"`. The function returns `"ALLOW"` or `"DENY"`.

The tests also call two small helpers from the source. The section "Helper names" at the end describes them. Plan your answer before you read it, because the helpers hint at one approach.

## Examples

These three examples come from the source.

| # | Rules, in order | `ip` | Result | Reason |
|---|---|---|---|---|
| 1 | DENY `255.0.0.8/29`, ALLOW `117.145.102.64/30` | `255.0.0.10` | `"DENY"` | The first rule covers `255.0.0.8` to `255.0.0.15`. |
| 2 | DENY `255.0.0.8/29`, ALLOW `117.145.102.64/30`, ALLOW `192.168.0.0/16` | `192.168.1.100` | `"ALLOW"` | Only the third rule covers the address. |
| 3 | ALLOW `10.0.0.0/8` | `192.168.1.1` | `"DENY"` | No rule covers the address. |

The source also gives these block sizes:

| Prefix | `/32` | `/31` | `/30` | `/29` | `/24` |
|---|---|---|---|---|---|
| Addresses | 1 | 2 | 4 | 8 | 256 |

I wrote the last two examples.

| # | Rules, in order | `ip` | Result | Reason |
|---|---|---|---|---|
| 4 | DENY `10.1.0.0/16`, ALLOW `10.0.0.0/8` | `10.1.2.3` | `"DENY"` | Both rules cover the address, and the DENY rule comes first. |
| 5 | ALLOW `10.0.0.0/8`, DENY `10.1.0.0/16` | `10.1.2.3` | `"ALLOW"` | The order is reversed, so the ALLOW rule decides. |

## Constraints

- An address has four decimal numbers from 0 to 255, separated by dots.
- A prefix is a whole number from 0 to 32.
- The rule list may be empty.
- The source gives no limit on the number of rules. Expect a small list first and a very large one in a follow-up.

## Variants

1. **Class form (from the source):** Write `IpFirewall(rules)`, where each rule is an `[action, cidr]` pair. Its method `allowAccess(ip)` returns `True` when the first matching rule allows the address. This form promises that every queried address matches a rule. The source warns that a few versions need the default DENY, so ask.
2. **Which rule matched (from the one-line summary in the source):** Return the first matching rule and not only its action. The source gives no signature. I chose `first_matching_rule(rules, ip)`, which returns the zero-based position of the rule, or `None`.

## Follow-ups

The first two come from the source, and the rest are mine.

1. **A whole block:** The query is now a CIDR block. Write `check_firewall_cidr(rules, query_cidr)`. It returns `"ALLOW"` only when every address in the block is allowed by its own first matching rule. One denied address, or one address that no rule covers, makes the answer `"DENY"`.

   | Rules, in order | Query | Result |
   |---|---|---|
   | ALLOW `192.168.0.0/16` | `192.168.1.0/24` | `"ALLOW"` |
   | DENY `192.168.1.0/25`, ALLOW `192.168.0.0/16` | `192.168.1.0/24` | `"DENY"` |
   | One rule allows the first part and another allows the last part. The middle has no rule. | the whole block | `"DENY"` |

   The source describes the third case only in words. My concrete version uses ALLOW `192.168.1.0/26`, ALLOW `192.168.1.192/26` and the query `192.168.1.0/24`.
2. **A very large number of rules:** How do you answer quickly? I chose the interface `PreparedFirewall(rules)` with the methods `check(ip)` and `check_cidr(query_cidr)`.
3. Rules are added and removed while the firewall serves traffic. What changes?
4. The firewall must also support IPv6. What changes?
5. How would you find rules that can never decide anything?
6. How would you test this?

## Assumptions

1. **No match:** The answer is `"DENY"`, and `allowAccess` returns `False`. This also covers the class form, where the source promises a match.
2. **Block ends:** Both the first and the last address of a block belong to it. A `/32` block and an address without a slash each hold exactly one address, and `/0` holds every address.
3. **Extra low bits:** A target such as `192.168.1.77/24` is valid and means `192.168.1.0/24`. The source never shows this case. The same rule applies to a query block.
4. **Touching blocks:** Two allowed blocks with no address between them can cover a query together. For example, ALLOW `10.0.0.0/25` and ALLOW `10.0.0.128/25` allow the query `10.0.0.0/24`.
5. **Same block twice:** The earlier rule decides.
6. **Hidden DENY:** A DENY rule does not affect a block query when earlier ALLOW rules already decide all of its addresses.
7. **Bad text:** Raise `ValueError` for a wrong number of parts, a number out of range, a sign, a space, a leading zero such as `01`, or a digit outside `0` to `9`. The source does not specify this.
8. **Bad rules:** Raise `ValueError` for any other action text, including lower case, and for a missing part. Every rule is checked, even when an earlier rule already matches.
9. **Query type:** `check_firewall`, `allowAccess` and `check` take one address, so a slash there raises `ValueError`. The block methods accept a block or a single address.
10. **Fixed rules:** The rule list does not change after a class object is built.

## Helper names

These names match the source, and the tests use them.

- `ip_to_int(ip)` returns the address as a number from 0 to $2^{32} - 1$. For example, `"0.0.1.2"` gives 258.
- `cidr_to_range(cidr)` returns the first and last address of a target as two such numbers. For example, `"0.0.0.8/29"` gives `(8, 15)`.
