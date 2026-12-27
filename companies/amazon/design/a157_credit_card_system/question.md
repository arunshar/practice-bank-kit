# a157: Object-oriented credit card system

- **Kind:** system-design, with an object-oriented design focus
- **Topic:** ML system design
- **Roles:** Software Engineer
- **Level:** The source does not state a level.
- **Round:** The listing gives a length of 45 minutes and does not name the stage.
- **Reported month:** untagged
- **Mentions:** 1 (a single report with one related discussion)
- **Difficulty:** medium
- **Tags:** object-oriented design, payment
- **Source:** a reported Amazon interview (month not given)
- **Detail level:** Only a short listing summary was available. This entry does not guess what else the interviewer said.

## Problem

Design the classes for a small credit card system. The design should stay light, and it needs only a few business rules.

The system must cover four operations:

1. It issues a card to a customer.
2. It authorizes a transaction when the customer swipes the card.
3. It accepts a repayment from the customer.
4. It generates a statement.

You decide which business rules are needed, and you should confirm them with the interviewer.

## Examples

The source shows no worked examples. The answer file has a worked example with made-up numbers.

## Constraints

- The design is meant to be lightweight, with a minimal set of business rules.
- The source does not list the business rules.
- The source gives no traffic numbers, latency targets, data sizes or required interface.

## Variants

No variants were reported.

## Follow-ups

No follow-ups were reported. The answer file lists practice follow-ups, and it labels them as such.

## Assumptions

Every item below is a choice made for this bank. None of them comes from the source.

- **Our role:** We are the card issuer. The merchant, its bank and the card network are outside the system.
- **Ownership:** One customer can own several accounts. One account can have several cards, and all of its cards share one credit limit.
- **Credit approval:** An outside check has already approved the customer and set the credit limit.
- **Money:** Each account uses one currency. Amounts are whole cents stored as integers.
- **Two-step purchase:** An authorization places a hold. A later capture turns the hold into a charge.
- **Capture rule:** Each authorization has at most one capture, and the capture cannot exceed the held amount. The capture releases any unused part of the hold.
- **Hold expiry:** A hold that is not captured expires after 7 days.
- **Available credit:** It equals the credit limit minus the posted balance minus the open holds.
- **Authorization rules:** The amount is positive, the card is active and not expired, the account is open, and the available credit covers the amount.
- **Repayment:** A repayment counts when the bank confirms it. A customer may overpay, and the extra amount becomes a credit balance.
- **Statement:** Each account has one statement per month. It lists posted entries only, and it never changes after it is issued.
- **Due date:** Payment is due 25 days after the statement closes.
- **Minimum payment:** It is the larger of 25.00 and 2% of the balance, plus any unpaid earlier minimum. It never exceeds the balance.
- **Interest:** The rate is 24% per year. Interest applies only if the previous statement was not paid in full by its due date, and it uses the average daily balance.
- **Late fee:** A flat 30.00 applies once per statement when the minimum is missed. The fee does not earn interest in this simple version.
- **Legal limits:** The fee, rate and minimum above are illustrative. A real issuer sets them with its legal team.
- **Scale:** The numbers in the answer assume 1 million accounts and 30 purchases per account each month.
- **Out of scope:** Fraud models, rewards, disputes, cash advances and foreign currency are left out of the first version.
