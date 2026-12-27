# x039: Billing system

**Metadata:** kind system-design | topic ML system design | roles Software Engineer | level not stated | round onsite design, paired with data modeling | reported Dec 2025 and Apr 2026 (trend guide) | difficulty untagged | mentions 1 in the trend guide, and one report says that many candidates bring it up

**Source:** a reported Netflix interview (Dec 2025) and a reported Netflix interview (Apr 2026).

**What the reports confirm:** They confirm only the title and the pairing with data modeling. The task below is the standard form of the problem, written for this bank. Expect the interviewer to give a short prompt and wait for your questions.

## Problem

Design the billing system of a subscription service such as a video streaming product. Customers pay in advance for each billing period. An outside payment service provider (PSP) moves the money, and your system decides what to charge and when.

The system must do this work:

1. **Store the records:** It keeps customers, plans, subscriptions, invoices, payments and refunds.
2. **Renew:** It charges each subscription once per billing period. A repeated job, request or provider callback must not cause a second charge.
3. **Recover failed payments:** It retries a failed charge on a schedule, tells the customer, and later limits access if no payment arrives.
4. **Change plans:** A customer can move to another plan in the middle of a period, and the price is adjusted fairly.
5. **Cancel and refund:** A customer can cancel, and an agent can return all or part of a payment.
6. **Audit and reconcile:** Every money change leaves a permanent record, and the records are compared with the provider's reports.

Give the data model in the same depth as the services. Show the tables, the keys, the constraints that protect money, and the main queries.

## Examples

The reports show no examples. These four cases were made for this bank, so use them to test your design aloud. Amounts are in cents.

| Case | Input | Expected result |
| --- | --- | --- |
| Repeated job | The renewal job runs twice for subscription S1 and the period 1 Apr to 1 May. The price is 1000 and the tax rate is 8%. | One invoice exists for 1080, and one charge of 1080 succeeds. |
| Lost answer | The PSP takes 1080, but the reply times out. The worker tries again. | The customer pays 1080 once, and the invoice becomes PAID. |
| Upgrade | The plan moves from 1000 to 2000 on 11 Apr. The period has 30 days, and 20 days remain. | The credit is 667, the new charge is 1333, the net is 666, the tax is 53, and the customer pays 719 now. |
| Month end | A monthly subscription starts on 31 Jan 2026. | It renews on 28 Feb, 31 Mar and 30 Apr. |

## Constraints

The reports give no numbers. State these as your planning inputs, and let the interviewer change them.

- There are 300 million paying subscriptions, and each one is billed monthly.
- A billing day has 20 working hours for charges, which leaves 4 hours to recover.
- About 10% of first charges fail, and each failure gets at most 4 more tries.
- Money records are kept for 7 years.
- A second charge for the same period is worse than a charge that is a few hours late.
- A billing outage must not stop a paid customer from watching.

## Variants

The reports describe no variants. These practice variants come from this bank, because the title does not name the product.

- **Ads billing:** Advertisers pay after delivery for the impressions or clicks that they bought. The hard part moves to counting usage, late events, budgets and credit limits.
- **Data modeling only:** The interviewer skips the services and asks for tables, constraints, and SQL for common reports.
- **Partner billing:** An app store or a mobile carrier charges the customer and reports the result to you.

## Follow-ups

The reports list no follow-ups. These are likely ones, and `answer.md` answers each of them.

1. How do you prove that a customer is charged at most once per period?
2. What happens when the PSP takes the money and your worker crashes before it saves the result?
3. How do you raise the price of a plan for existing customers?
4. A customer cancels at the same moment as the renewal job runs. What happens?
5. How do you add a second PSP, and when may you switch between them?
6. How do you handle the 31st of the month, time zones and a leap year?
7. How do you find and repair a mismatch with the provider?
8. How do you fix a wrong invoice that is already final?
9. How does the design change for ads billing?
10. How do you move 300 million subscriptions from an old billing system?

## Assumptions

- **Product:** The prompt means a consumer subscription product. Ask first, because Netflix also sells ads.
- **Payment time:** Customers pay at the start of each period.
- **Card data:** The PSP stores the cards. This system keeps only a token, the card brand and the last four digits.
- **Upgrade:** An upgrade starts when its extra charge succeeds. The renewal date does not move.
- **Downgrade:** A downgrade starts at the next renewal, so no money moves today.
- **Proration:** Proration counts whole days, and the day of the change belongs to the new plan. Each invoice line is rounded half up to a cent, and the total is the sum of the lines.
- **Cancellation:** Access continues until the end of the paid period. A refund is a separate decision.
- **Failed payment:** The customer keeps access for a 7-day grace period. After that, the subscription goes on hold.
- **Tax:** A separate tax service gives the amount. The examples use 8% on top of the price.
- **Currency:** Each account has one currency. Amounts are integers in the smallest unit of that currency.
- **Scope:** Fraud scoring, the general ledger of the company and the design of the PSP are outside the system.
