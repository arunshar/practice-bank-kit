# b109: Currency exchange rate and conversion service

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, full time | **Level:** not stated | **Round:** onsite system design | **Reported month:** Oct 2026 (interview Apr to Jun 2026) | **Mentions:** 1 (one mention in the Q4 2026 trend count) | **Difficulty:** not stated

**Source:** a reported ByteDance interview (Oct 2026). The report confirms only the name of the system. The features, the scale and the service targets below come from an expanded version of the question, so treat them as a practice brief.

## Problem

Design a service that gathers exchange rates from outside providers and uses them to convert amounts of money between currencies.

The service has these requirements:

- **Rate intake:** Several providers send rates all the time. For each rate, the service stores the currency pair, the provider, the time the rate took effect and the time it arrived.
- **Current rate:** A user asks for the rate of a pair as it stands now.
- **Conversion:** A user sends an amount and two currencies, and gets the converted amount.
- **Indirect pairs:** Some pairs have no direct rate. The service can then go through other currencies, but only under business rules that are written down.
- **Past rates:** A user asks which rate was in effect at a time in the past.
- **Traceability:** A user can find out which version of the data a past conversion used.
- **Honest responses:** Each response names the source, the timestamps and how fresh the rate is. A failed request gets a clear reason.

The rates are indicative, which means that nobody is promised a trade at that price. The service does not execute trades, move money or settle payments.

Your design should cover the API, the data model, the main components, the data flow, caching and storage. It should also cover the rules for indirect pairs, number precision, consistency, past queries, abnormal rates and the loss of a provider.

## Examples

The sources give no examples. These cases were written for this bank, and all rates in them are made up. A rate means units of the quote currency for one unit of the base currency.

| Case | Input | Expected result |
|---|---|---|
| Indirect pair | EUR/USD is 1.0850 and USD/JPY is 150.20. There is no direct EUR/JPY rate. Convert 100.00 EUR to JPY. | The rate is 1.0850 x 150.20 = 162.967. The result is 16,297 JPY through USD, because JPY has no minor unit. |
| Rounding once | The rates are the same. Convert 0.30 EUR to JPY. | 0.30 x 162.967 = 48.8901, so the result is 49 JPY. Rounding the USD step to 0.33 first would give 50 JPY, which is wrong. |
| Same currency | Convert 5.00 CHF to CHF. | The rate is 1 and the result is 5.00 CHF. |
| Late correction | A provider sends 1.0850 for 10:00:00. At 10:05 it corrects that value to 1.0860. A user asks for the rate at 10:00:30. | The corrected answer is 1.0860. The answer as it was known at 10:01 is 1.0850. A conversion made at 10:00:30 still points to the version that used 1.0850. |
| Stale leg | EUR/USD is 1 second old. The last USD/JPY rate is 90 seconds old, and the limit for an old rate is 60 seconds. | The request fails with a reason that names the USD/JPY leg and its age. |

## Constraints

- There are about 200 currencies and several providers.
- The peak query load is 100,000 queries per second.
- Providers send 10,000 rate updates per second in total.
- The P99 latency for current-rate queries, measured at the server, is under 100 ms in normal operation.
- Rates are at most 5 seconds old in normal operation.
- The report does not confirm these numbers, so state them aloud and ask the interviewer to agree.

## Variants

The sources show no variant with its own rules. The same topic also appears in a trend listing, which adds a hint.

1. **Full service:** You design the whole service, as described above.
2. **Trend listing (Oct 2026):** The title asks only for a system that calculates exchange rates, and its keywords are graph and exchange rate. No rules are given. A reasonable reading is that the interviewer may ask how to search a graph of currencies for an indirect rate.

## Follow-ups

The sources report no follow-ups. The questions below were written for this bank as likely probes.

1. Treat currencies as a graph. How do you find an indirect rate, and why not pick the path with the largest product?
2. Can you use 1/r as the rate for the opposite direction? What changes when each pair has a bid and an ask price?
3. A user looks up a rate and then converts an amount one second later. The two answers disagree. What do you offer?
4. A provider sends a rate that is 100 times too large. How do you stop it, and how do you still accept a real market crash?
5. The main provider stops sending data. What do users see after 2 seconds, 10 seconds and 5 minutes?
6. A correction for yesterday arrives today. What changes, and what must never change?
7. How do you prove, two years later, which rates a conversion used?
8. The snapshot builder pauses, a standby takes over, and then the old builder wakes up. What prevents bad data?
9. Traffic grows to 1 million queries per second, or the freshness target drops to 500 ms. What do you change first?
10. The business now wants quotes that it must honor. What else do you need?

## Assumptions

| Open point | Choice |
|---|---|
| Meaning of a rate | It is the number of quote units for one base unit. A rate from a currency to itself is 1. |
| Price type | There is one mid price for each pair. Bid and ask prices are a follow-up. |
| Providers and direct pairs | There are 3 providers. Each one sends about 400 direct pairs, and every currency has a direct pair with USD. Every pair therefore has a route of at most two legs through USD, unless the policy forbids it. |
| Meaning of "5 seconds old" | Age runs from the last time a provider confirmed the rate, by an update or a heartbeat, to the time of the response. The response also shows the effective time. |
| Provider heartbeats | Each provider confirms its unchanged rates at least once per second, by sending them again or by a heartbeat that covers them. |
| Old rates | A rate older than 5 seconds is still served for up to 60 seconds with a `STALE` label. After that, the request fails. Each class of pair can have its own limits. |
| Closed markets | The last closing rate is served with a `MARKET_CLOSED` label under a separate limit. |
| Choice of provider | Each pair has a fixed order of providers. The first healthy one wins, and rates from different providers are not averaged. |
| Indirect pairs | A path has at most two legs. The pivots are USD, EUR, GBP, JPY and CNY, in that order. |
| Opposite direction | 1/r is allowed because the rates are indicative. |
| Rounding | The service rounds once, at the end, to the minor unit of the target currency. The default rule is half-even. |
| Past queries | Times have a resolution of one second. The default answer includes later corrections, and an optional cutoff shows what was known at an earlier time. |
| Traffic mix | 95% of queries ask for current rates and 5% ask about the past. |
| Consistency | Replicas can differ by about one version for a short time. One request always uses a single version. |
| Retention | Served versions and raw rates are kept for 7 years. The query store holds 90 days of raw rates. |
| Availability target | It is 99.99% for current-rate queries. |
| Out of scope | The design leaves out trading, payments, settlement, fees and rate forecasts. |
