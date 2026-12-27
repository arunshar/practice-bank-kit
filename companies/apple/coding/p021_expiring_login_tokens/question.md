# p021: Authentication manager with expiring tokens (LC 1797 style)

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** untagged | **Level:** untagged | **Round:** coding round, stage untagged | **Difficulty:** untagged | **Reported:** Sep 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Sep 2026). Only a title and two keywords were available. The title names LC 1797 "style", and the keywords are hashmap and TTL, which means time to live. The statement below is the standard public problem in my own words. The real interview may have changed some details.

## Problem

A login service gives each user session a token that stops working after a fixed number of seconds. Write a class `AuthenticationManager(timeToLive)` that tracks these tokens. Every method receives the current time in whole seconds.

- `generate(tokenId, currentTime)` creates a token. It expires at `currentTime + timeToLive`.
- `renew(tokenId, currentTime)` gives an unexpired token a new expiry time of `currentTime + timeToLive`. It does nothing when the token has expired or never existed.
- `countUnexpiredTokens(currentTime)` returns the number of tokens that are still valid at `currentTime`.

A token that expires at second t is already invalid for any call made at second t.

## Examples

The source shows no example. Example 1 is the usual example of the standard problem. Examples 2 to 4 are mine.

**Example 1:** `timeToLive = 5`

| Call | Result | Reason |
|---|---|---|
| renew("aaa", 1) | none | No such token exists, so nothing happens. |
| generate("aaa", 2) | none | The token expires at 7. |
| countUnexpiredTokens(6) | 1 | "aaa" is still valid. |
| generate("bbb", 7) | none | The token expires at 12, and "aaa" has just expired. |
| renew("aaa", 8) | none | "aaa" expired at 7, so nothing happens. |
| renew("bbb", 10) | none | The expiry moves from 12 to 15. |
| countUnexpiredTokens(15) | 0 | "bbb" expires exactly at 15. |

**Example 2:** With `timeToLive = 5`, after generate("a", 1), the call renew("a", 5) succeeds and moves the expiry to 10. Then countUnexpiredTokens(9) returns 1 and countUnexpiredTokens(10) returns 0.

**Example 3:** With `timeToLive = 5`, after generate("a", 1), the call renew("a", 6) comes too late. Then countUnexpiredTokens(7) returns 0.

**Example 4:** With `timeToLive = 10`, after generate("a", 1), generate("b", 2) and renew("a", 3), the count at 12 is 1, because "b" expires at 12 and "a" expires at 13.

## Constraints

The report gives no limits. These are the limits of the standard problem as I remember them.

- 1 <= timeToLive <= 10^8 and 1 <= currentTime <= 10^8.
- Token ids are short lowercase strings, and each `generate` call uses a new id.
- The current time strictly increases from one call to the next, across all three methods.
- There are at most 2000 calls in total.

I add one practice goal. Aim for 10^5 calls or more, and do not let memory grow with expired tokens when nobody asks for a count.

## Variants

The report names no variant. I added both of these for practice.

- **Second build:** Write `AuthenticationManagerSimple` with the same methods and results. Aim for the shortest correct code under the limit of 2000 calls. The practice goal above does not apply to it.
- **Lifetime per call:** Some tokens should live longer than others. Write `FlexibleAuthenticationManager()` with `generate(tokenId, currentTime, timeToLive)`, `renew(tokenId, currentTime, timeToLive)` and `countUnexpiredTokens(currentTime)`. A renewal never moves an expiry time earlier. For example, after generate("a", 1, 100) and generate("b", 2, 3), the count at 4 is 2 and the count at 5 is 1.

## Follow-ups

The report names no follow-up. An interviewer could reasonably ask these, and I wrote them.

1. What happens to memory if nobody ever calls `countUnexpiredTokens`?
2. What breaks when each token can have its own lifetime?
3. How do you make the class safe for many threads that read a real clock?
4. How would you run this across many servers?
5. How would you add `revoke(tokenId, currentTime)` for a logout?

## Assumptions

- **Expiry edge:** A token made at second s with lifetime L is valid at seconds s to s + L - 1. It is invalid at s + L, for a count and for a renewal.
- **Renewal length:** The new expiry is `currentTime + timeToLive`. The time that was left on the token is not added.
- **Renewing an expired token:** It does nothing, and the token does not come back.
- **Time order:** Each call must have a later time than the call before it, across all methods. An equal or earlier time raises `ValueError`. A renewal that does nothing still counts as a call.
- **Repeated id:** `generate` with the id of a valid token raises `ValueError`. An id whose token has expired may be used again.
- **Bad input:** A time or lifetime that is not an integer of at least 1 raises `ValueError`, and a boolean is not accepted. A token id that is not a nonempty string raises `ValueError`. Any characters are allowed in an id.
- **Rejected calls:** A call that raises changes nothing, so its time does not count as the latest time.
- **Upper limits:** The code does not reject values above 10^8 or more than 2000 calls.
- **Lifetime per call:** A renewal sets the expiry to the later of the old expiry and `currentTime + timeToLive`.
