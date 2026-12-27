# u029: Last-click attribution tracker

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** SWE | **Level:** untagged | **Round:** phone screen, design coding, 60 minutes | **Difficulty:** medium | **Reported:** May 2026 | **Mentions:** 1

**Source:** a reported Uber interview (May 2026). The page gives the rules, the four method signatures and the boundary cases to test. It gives no worked input and output.

## Problem

An advertising team wants to know which campaign earned each conversion, for example a signup or an order. Build an in-memory tracker that receives two kinds of events:

- A click says that a user clicked an ad of a campaign at a given second.
- A conversion says that a user converted at a given second.

Each conversion gets at most one campaign. The winner is the campaign of the latest click that meets all of these rules:

1. The click belongs to the same user as the conversion.
2. The click time is at or before the conversion time.
3. The click time is at or after the conversion time minus the window. The window is 300 seconds, so a conversion at `t` looks at clicks in `[t - 300, t]`.

A conversion with no such click is unattributed.

Implement this API:

- `recordClick(userId, campaignId, timestamp)` stores a click.
- `recordConversion(userId, timestamp)` stores a conversion and decides its campaign.
- `getCampaignConversions(campaignId)` returns the conversions that the campaign earned.
- `getUserAttribution(userId)` returns the attribution results of the user.

In this bank the class is `AttributionTracker(window_seconds=300)`, and the return shapes are:

- `recordConversion` returns the winning campaign id, or `None` when the conversion is unattributed.
- `getCampaignConversions` returns a list of `(userId, timestamp)` pairs.
- `getUserAttribution` returns a list of `(timestamp, campaignId)` pairs, with `None` as the campaign of an unattributed conversion.

You must also write and run your own tests in the round.

## Examples

The source names the four boundary cases in Example 1. The concrete numbers there, and all of Examples 2 and 3, are mine.

**Example 1:** Each row starts with an empty tracker, and the conversion is at `t = 1000`.

| Click by the same user | recordConversion("u1", 1000) |
|---|---|
| campaign "A" at 700, which is t - 300 | "A" |
| campaign "A" at 1000, which is t | "A" |
| campaign "A" at 699, which is t - 301 | None |
| no click | None |

**Example 2:** The calls run in this order on one tracker.

| Call | Result |
|---|---|
| recordClick("u1", "A", 100) | none |
| recordClick("u1", "B", 200) | none |
| recordClick("u2", "A", 250) | none |
| recordConversion("u1", 300) | "B" |
| recordConversion("u2", 300) | "A" |
| recordConversion("u1", 500) | "B" |
| recordConversion("u1", 501) | None |
| getCampaignConversions("A") | [("u2", 300)] |
| getCampaignConversions("B") | [("u1", 300), ("u1", 500)] |
| getUserAttribution("u1") | [(300, "B"), (500, "B"), (501, None)] |
| getUserAttribution("nobody") | [] |

**Example 3:** Two clicks share a second.

| Call | Result |
|---|---|
| recordClick("u1", "A", 50) | none |
| recordClick("u1", "B", 50) | none |
| recordConversion("u1", 60) | "B" |

## Constraints

- The source gives no size limits. Plan for a million events and for frequent campaign queries.
- Timestamps are whole seconds, and they are zero or larger.
- The source leaves the arrival order open and advises asking about it before coding. The base version receives events in non-decreasing timestamp order, over all users.
- Ids are non-empty strings.

## Variants

The source raises the first variant as the question to settle before coding. The second variant is my extension of it.

1. **Events in any order, fixed decisions:** Events may arrive in any timestamp order. A conversion is decided when it is recorded, from the clicks recorded so far. A click that arrives later never changes it. The class is `OutOfOrderAttributionTracker`.
2. **Events in any order, corrected decisions:** Events may arrive in any timestamp order, and a late click must correct earlier decisions. After every call, each stored conversion must have the campaign that it would get from all clicks recorded so far. The class is `CorrectingAttributionTracker`.

   Example (mine): recordClick("u1", "A", 100), recordConversion("u1", 200), then recordClick("u1", "B", 150). Variant 1 keeps "A" for the conversion. Variant 2 moves it to "B".

## Follow-ups

The source lists no separate follow-up questions beyond the arrival order. These follow-ups are mine.

1. How much memory does the tracker need, and which clicks can it forget?
2. How do you make the tracker safe when many threads call it?
3. How do you scale it to many machines and billions of events?
4. An upstream queue may deliver the same event twice. How do you avoid counting a conversion twice?
5. How would the design change if each campaign had its own window?
6. How would you support first-click attribution, or credit that is shared among all clicks in the window?

## Assumptions

- **Arrival order:** The base class takes events in non-decreasing timestamp order over all users. An earlier timestamp raises `ValueError` and changes nothing. Equal timestamps are fine.
- **Window edges:** Both ends count. A click at `t - window` wins, a click at `t` wins, and a click at `t - window - 1` does not.
- **Zero window:** `window_seconds = 0` is legal, and then only a click in the same second counts. A negative window raises `ValueError`.
- **Two clicks in the same second:** The click that was recorded later wins.
- **Click and conversion in the same second:** The base class and Variant 1 use a click only if it was recorded before the conversion. Variant 2 uses it in either order.
- **Reuse of a click:** One click can earn several conversions. A conversion does not consume it.
- **Repeated conversions:** Two conversions of one user in the same second are two separate conversions.
- **A click outside the window:** The latest click decides alone. If it is too old, every earlier click is too old as well.
- **Result order:** Both queries list conversions by timestamp, and equal timestamps keep the order in which they were recorded.
- **Unknown ids:** Both queries return an empty list for an id that was never seen.
- **Returned lists:** Each query returns a new list, so a caller can change it without harming the tracker.
- **Bad input:** A timestamp or window that is not a whole number, or is negative, raises `ValueError`. An id that is empty or not a string raises `ValueError`, in the two queries as well. A rejected call changes nothing.
- **Names:** The methods keep the camel-case names of the source.
