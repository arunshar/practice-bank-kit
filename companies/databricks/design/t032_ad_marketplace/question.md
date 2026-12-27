# t032: Ad marketplace for publishers and ad providers

**Metadata:** kind system-design | topic ML system design | roles SWE | level untagged | round not shown | round length not shown | reported month not shown | difficulty medium | mentions 1 (single report, with 0 related discussions)

**Tags shown:** ads, scaling, system design

**Source:** a reported Databricks interview (month not shown). Only a one-sentence summary was visible. The details below follow the standard form of the problem, and they are marked as ours.

## Problem

Websites have empty ad spaces to sell. Ad providers have ads and money to spend. Design the marketplace that sits between them, and make it work at large scale.

The report names four areas that the design must cover:

1. **Bidding:** Ad providers offer a price for a chance to show an ad.
2. **Matching:** The system decides which providers and ads fit a given page, space and visitor.
3. **Serving:** The winning ad reaches the page quickly, and the page still works when no ad is found.
4. **Budget accounting:** The system tracks what each provider spends and keeps the spend inside the budget.

Present the API, the data model and the main components. Trace one ad request from the page to the final charge, and then go deep on the hard parts.

## Examples

The source gives no examples. The cases below were made for this bank, and they follow the choices in the Assumptions section. CPM means the price for 1,000 impressions, and an impression is one ad shown on a page.

**Auction case:** A page asks for one ad. The floor, which is the lowest price that the publisher accepts, is $1.50 CPM. Providers must answer within 100 ms.

| Provider | Bid (CPM) | Answer time | Outcome |
|---|---|---|---|
| A | $2.40 | 45 ms | It is the runner-up. |
| B | $3.10 | 60 ms | It wins and pays $3.10 CPM, which is $0.0031 for this impression. |
| C | $4.00 | 140 ms | It is ignored because it is late. |
| D | $1.20 | 30 ms | It is rejected because it is below the floor. |

With an 80% publisher share, the publisher earns $0.00248 and the marketplace keeps $0.00062.

**Budget and event cases:**

| Case | Event | Expected result |
|---|---|---|
| Last money | B has $0.0031 left and wins two auctions at the same moment. | One win reserves the money. The other auction goes to its runner-up. |
| Repeated event | The browser reports the same impression twice. | B is charged once, and the publisher is paid once. |
| Never shown | B wins, but the visitor closes the page before the ad appears. | The reserved money returns to B's budget after 10 minutes. |
| Late report | The impression report arrives 25 minutes after the win, and B's budget is now fully used. | B is not charged. The marketplace pays the publisher and records its own loss. |
| No bid | No valid bid reaches the floor. | The page receives a house ad or an empty response before the deadline. |

## Constraints

- **Reported scale:** The source gives no numbers. It only asks for a scalable design.
- **Reported limits:** The source does not state the auction type, the latency target, the request rate or the allowed overspend.
- **Practice targets:** The Assumptions section sets the numbers that the answer uses. State your own numbers aloud and confirm them.

## Variants

The source reports no variants.

## Follow-ups

The source reports no follow-up questions. The practice questions below were written for this bank from the four reported areas.

1. Would you run a first-price or a second-price auction, and why?
2. How do you stop many servers from spending the same last dollar?
3. What happens to a budget when a server, a zone or a region fails?
4. One provider wins 20% of all auctions. How do you keep its budget record from becoming a hot key?
5. A provider starts to answer slowly. How do you protect the page and the other providers?
6. How do you spread a daily budget across the day?
7. How do you charge exactly once when browsers and queues repeat events?
8. What changes when a provider pays for clicks and no longer for impressions?
9. How would you limit how often one visitor sees the same ad?
10. How do you find fake traffic, and what happens to money that was already charged?
11. How would you add a model that predicts clicks?
12. What would you build first if you had one quarter?

## Assumptions

1. **Ad provider:** The word can mean two kinds of buyer. A hosted provider stores campaigns and bids in our system. An external provider runs its own bidding server, and we call it for each auction. The design supports both.
2. **Publishers:** There are 100,000 publishers. They place a small script on their pages and set a floor price per ad space.
3. **Traffic:** There are 10 billion ad requests per day, and the peak is 3 times the average. Each request asks for one ad.
4. **Supply of ads:** There are 1 million active hosted campaigns and 50 external providers.
5. **Outcome rates:** 60% of auctions have a winner, and 80% of winning ads are shown. The average price is $2 CPM.
6. **Auction type:** The auction is sealed and first-price, with a floor. The winner pays its own bid. The auction rule is one replaceable module.
7. **Latency:** The p99 time is 200 ms, measured at our edge. External providers get 100 ms of it.
8. **Charge event:** A provider pays when the ad is shown. Paying per click is a follow-up.
9. **Budget:** Each hosted campaign has a daily budget. Each external provider has a daily spending limit with us and also keeps its own books.
10. **Overspend:** A provider is never billed above its budget. The marketplace pays for impressions that it cannot bill, and the target for that loss is below 0.1% of spend.
11. **Reservation time:** A win reserves money for 10 minutes. An impression report counts for up to 1 hour after the win.
12. **Share:** The publisher receives 80% of the price.
13. **Creatives:** The ad images and videos are reviewed before they can bid. The review process itself is out of scope.
14. **Privacy:** Visitor data goes to a provider only when the visitor has consented. Without consent, matching uses only the page, the coarse location and the device type.
15. **Regions:** The system serves from three regions. It must keep working when one region is lost.
16. **Out of scope:** Account signup, card payments and the training of ranking models are not covered.
