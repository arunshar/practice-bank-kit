# m095: Taxi requests that several drivers can accept

**Metadata:** kind system-design | topic ML system design | roles SWE | level E5 | round system design in a virtual onsite | reported May 2026 | mentions 1 | difficulty medium

**Source:** a reported Meta interview (May 2026). The report is a short prompt, and a trend table lists the same question with the keywords ride hailing, matching and concurrency.

## Problem

Design a ride request service that is close to Uber, with one change in how a rider and a driver are matched. The system does not assign a driver by itself.

The match has three steps:

1. A rider asks for a ride, and many drivers can accept that same request at the same time.
2. The rider looks at the drivers who accepted and picks one of them.
3. The picked driver must confirm the rider's choice before the ride is matched.

Explain how the service stays correct when many drivers, the rider and the picked driver all act at nearly the same moment.

## Examples

The source gives no examples. The cases below were made for this bank, and they follow the choices in the Assumptions section.

| Case | Events in order | Expected result |
|---|---|---|
| 1 | Rider R opens request Q1. Drivers A, B and C accept. R picks B. B confirms. | Q1 is matched to B. A and C learn that the request is closed. |
| 2 | A and B accept Q1 in the same millisecond. | Both offers are stored, and R sees both. |
| 3 | R picks B, and B declines. | Q1 is open again. R can pick A without starting over. |
| 4 | R picks B, and B does not answer before the deadline. | The hold on B ends, and Q1 is open again. |
| 5 | Driver B has offers on Q1 and Q2. Both riders pick B at the same moment. | One pick succeeds. The other rider is told at once that B is not available. |
| 6 | B taps confirm twice because the network is slow. | One trip exists, and both calls return the same trip. |
| 7 | B confirms at the same moment that R cancels. | One action wins, and both people see the same final state. |

## Constraints

The source states no traffic numbers, time limits or latency targets. It fixes only these rules:

- Many drivers can accept one request concurrently.
- The rider selects exactly one driver.
- The selected driver has to accept the rider's selection.

A design round usually lasts about 45 minutes.

## Variants

The source reports no variants. The variants below are practice material written for this bank.

- **First accept wins:** The first driver to accept gets the ride, and the rider has no choice.
- **System picks:** The service ranks the drivers who accepted and selects the best one for the rider.
- **Driver bids:** Each driver proposes a price with the offer, and the rider compares prices.
- **No second confirmation:** The rider's pick completes the match at once, because the driver already agreed when accepting.

## Follow-ups

The source reports no follow-ups. The questions below are practice material written for this bank.

1. Two riders pick the same driver at the same moment. How do you prevent a double booking?
2. The picked driver never answers. What happens, and who starts the next step?
3. The driver confirms while the rider cancels or while the deadline passes. Which action wins?
4. Can a driver hold offers on several requests at once? What happens to the other offers after a match?
5. A stadium event ends and thousands of requests appear in one area. What breaks first?
6. The driver is in one database shard and the request is in another. How does the match stay correct?
7. The real-time connection drops while the rider is choosing. How does the app recover?
8. How would you cut the time from request to match without removing the rider's choice?

## Assumptions

Each item settles a point that the source leaves open.

- **Meaning of the last step:** The wording could mean that the driver confirms, or that the driver is not allowed to refuse. This entry assumes that the driver can confirm or decline. The "No second confirmation" variant covers the other reading.
- **Scale:** The service gets 10 million requests per day, with a peak of five times the average. It has 1 million drivers online at peak.
- **Who sees a request:** The service invites up to 20 nearby drivers per wave and sends at most 3 waves.
- **Request lifetime:** A request stays open for 2 minutes. A failed pick guarantees at least 30 more seconds, up to a hard limit of 5 minutes.
- **Offer lifetime:** An offer is valid for 60 seconds, and the driver can renew or withdraw it.
- **Confirmation deadline:** The picked driver has 15 seconds to answer.
- **Decline or timeout:** The request opens again with the remaining offers. The same driver cannot offer on it again.
- **Offers per driver:** A driver can have offers on up to 3 requests, but only one rider can hold the driver at a time.
- **Change of mind:** A rider can cancel during the hold. The rider cannot switch to another driver until the hold ends.
- **Price:** The platform quotes one fare before the request is sent, so drivers do not bid.
- **Scope:** The design covers request, offer, pick, confirm and cancel. It leaves out payment, navigation, pooled rides, scheduled rides and driver onboarding.
