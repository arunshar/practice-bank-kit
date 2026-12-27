# t024: Buy a book at the lowest price from many outside sellers

**Metadata:** kind system-design | topic ML system design | roles SWE | level untagged, and an L6 phone screen can use it | round phone screen and onsite system design, 60 minutes | last reported Oct 2026 | difficulty medium | mentions 13 in the listing, and the May to Oct 2026 guide counts 12 of them, up from 1 in the period before | frequency high

**Source:** a reported Databricks interview (Oct 2026).

## Problem

Design a web service that buys books for its customers as cheaply as possible. The service holds no books. It works as a broker in front of many outside sellers, and each seller has its own API.

The service must do the following work:

1. **Take a request:** A customer submits a book id (for example an ISBN), the most they will pay, and credit card details.
2. **Collect prices:** The service asks between 50 and 200 sellers what they charge for that book.
3. **Choose:** It picks the lowest price it found.
4. **Buy or suggest:** If the lowest price is less than or equal to the customer's limit, the service buys the book and the customer is charged. If the lowest price is above the limit, the service buys nothing and tells the customer that lowest price as a suggestion.

Your answer should cover the APIs, the schema, the request path, and what happens when any step of that path fails halfway.

## Examples

The reports gave no worked examples. The cases below were made up for this bank to pin down the rule.

| Customer limit | Seller answers | Expected result |
|---|---|---|
| $20.00 | A $18.50, B $17.25, C $21.00 | The service buys from B at $17.25. |
| $17.25 | A $18.50, B $17.25 | The service buys from B, because a price equal to the limit is allowed. |
| $15.00 | A $18.50, B $17.25 | The service buys nothing and suggests $17.25. |
| $20.00 | A $18.50, B $17.25 and then sold out at purchase, C timed out | The service buys from A at $18.50. |
| $20.00 | No seller answers in time | The service buys nothing and reports that it found no price. |

## Constraints

- There are 1 to 2 million distinct books.
- There are 50 to 200 seller APIs.
- The whole process must finish within 10 to 20 seconds.
- Requests are asynchronous, so the first response does not need to hold the result.
- The service must not overload the seller APIs.
- The report gives no request rate. Ask for it, or state your own.
- The phone version is drawn in CoderPad Draw Mode, so practice the full diagram in about 10 minutes.

## Variants

- **Marketplace storefront:** The service is now the online bookstore. It must support browsing, search, inventory, order placement, payment and order management. First ask whether the platform holds the stock or still has to query outside sellers, because the data model and the purchase flow depend on that answer.
- **Second round on the same prompt:** The phone screen and the onsite architecture round can use the same question. The onsite interviewer may keep it even after you say that you have discussed it. Say so honestly, then go deeper on failures.

## Follow-ups

1. How do you get prices from 200 sellers without a long wait?
2. How do you avoid sending one seller too many orders at the same time?
3. The best quote is within the limit, but that seller has no copy left once the order arrives. What happens next?
4. Some sellers are offline, return 500 errors, or answer too slowly. How do you cope?
5. When is the customer's money taken, and what happens if the seller cancels after that?
6. What changes when there are 10,000 sellers?
7. What happens if the price changes between the check and the purchase?
8. The database holds the new request, but the message never reaches the queue. Describe the state that this leaves behind, and explain how your design avoids it.
9. The queue delivers at least once. How do you avoid acting twice on the same message?

## Assumptions

- **Request rate:** The report gives none. This entry assumes 1 million requests per day with a peak of 60 per second.
- **Seller limit:** The report gives none. This entry assumes 20 calls per second for each seller, shared by price checks and orders.
- **Who charges the card:** Reports disagree here. One view is that the broker holds the money first and captures it after the purchase. A candidate's comment says that the seller is the merchant of record (the business that legally sells to the customer), so the broker should only pass a payment token. This entry lets the seller authorize and charge. The answer also shows the other model, because the interviewer may choose it.
- **Card data:** The browser sends the card straight to a payment provider, and the service stores only a token.
- **Meaning of price:** The price is the landed total in one currency, with shipping and tax. It is stored in integer cents. All offers are for a new copy.
- **Meaning of lowest:** It is the lowest price among the sellers that answered before the deadline. The result says how many sellers were asked and how many answered.
- **Quantity:** Each request buys one copy of one book.
- **Consent:** One request permits at most one purchase at or below the limit. The service may move to the next cheapest seller without asking again.
- **Meaning of finished:** Within 20 seconds the customer sees bought, not bought, or "still confirming with the seller". The third state is rare, and it exists because a guess could buy the book twice.
- **Seller abilities:** A seller must accept our order reference as an idempotency key and support lookup and cancel by that key before we place automatic orders there. Other sellers are used for price suggestions only.
- **Collapsed content:** The model solution and the follow-up answers were not visible in the source, so every answer in this entry is our own work.
