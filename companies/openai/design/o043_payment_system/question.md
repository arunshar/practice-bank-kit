# o043: Payment system or coffee-shop ordering

**Metadata:** kind system-design | topic ML system design | roles SWE | level untagged, with one L5 report | round phone screen and onsite system design, 60 minutes | reported Aug to Oct 2026 | difficulty medium | mentions 34 linked discussions, and 8 reports in the August to October 2026 trend period (23 in the period before) | frequency very high

**Source:** a reported OpenAI interview (Oct 2026).

## Problem

Design a system that lets merchants take card payments from their customers. An outside payment service provider (PSP), or the bank behind it, approves or declines each payment. Your system does not move money by itself.

**Read the prompt first:** The round is known as "Payment", but the interviewer often names one business. A coffee shop that takes orders and an online store checkout are the reported examples. Repeat the scope back before you draw anything, because a generic payment design loses credit when the prompt is narrower.

The core system must do the following work:

1. **Hold:** A merchant asks to hold an amount. The system sends the request to the PSP and returns an approval or a decline. An approval reserves the customer's funds.
2. **Charge:** The merchant later finalizes an approved hold.
3. **Daily batch:** The system groups the finalized payments and sends them out once a day for final processing.
4. **Status:** A merchant can read the state of a payment.
5. **Provider callbacks:** The PSP can report a result minutes later, and it can send the same callback more than once.
6. **Books:** The system keeps a merchant ledger and compares it with the reports from the provider.

Your answer should explain these parts:

- It should give the external API, the payment state machine and the main tables.
- It should walk through the full path from hold to final settlement.
- It should show why a payment and a batch can never be submitted twice with a double effect.
- It should cover provider timeouts, retries, repeated callbacks, partial failures and failed batches.
- It should cover throughput, reliable messages, recovery, audit, monitoring, reconciliation and alerts.

## Examples

The source gives one ledger example. The other cases were written for this bank to make the rules concrete.

| Case | Input | Required result |
|---|---|---|
| Ledger entry (from the source) | A payment of 5.00 | `debit user_funds 5.00 / credit merchant_payable 5.00` |
| Tip added | `hold(account, 5.00)`, then `charge(hold_id, 6.00)` | One payment finishes at 6.00, if the merchant's tip rule allows it. |
| Repeated hold | The same hold request arrives twice with key `k_77`. | One hold exists, and both calls return the same payment. |
| Hold never used | `hold(account, 5.00)` and no charge | The hold expires, and the funds are released. |
| Lost answer | The PSP does not answer before the deadline. | The system reports `pending`, learns the true result later, and never holds the funds twice. |

## Constraints

- **Peak load:** The system handles about 10,000 transactions per second (TPS).
- **Durability:** The system loses no transaction record.
- **Status reads:** A status read takes less than one second.
- **Consistency:** Money records need strong consistency.
- **Scope of the phone screen:** The current version covers only the path from the merchant to the PSP. It leaves out broader modeling of user behavior.
- **Time:** The round lasts 60 minutes, and the diagram is drawn live on an online board.

## Variants

1. **Coffee-shop hold and nightly batch:** The shop calls `hold(account, amount)`, and the PSP locks the funds for a short time. The shop later calls `charge(hold_id, final_amount)`. The final amount can differ because of a tip or a partly filled order. A hold without a charge expires and is released. A batch at 10pm settles the charged payments, with one file per PSP.
2. **Tap-to-pay card processor:** The approval path has a strict latency limit. Decide which steps must stay synchronous and which steps can move to a queue.
3. **Hold, charge and batch files per network (Oct 2026):** The hold goes upstream to the payment network and returns an approval or a decline. The charge is a separate request. The system collects charges per payment network and sends the files on a schedule.
4. **Daily batch at 10,000 TPS (L5 onsite, Aug 2026):** An outside service approves or denies each transaction. The approved amount is held, and all transactions are processed in a daily batch.
5. **Order placement for a shop or an online store:** The scope also includes placing an order, prices, inventory and later fulfillment.

## Follow-ups

1. Traffic grows 10 times. How do you shard, and what do you gain and lose with `merchant_id` or `transaction_id` as the key? How do you handle database connections, idempotency lookups and PSP rate limits?
2. The product launches worldwide. How do you handle several regions, GDPR, PCI-DSS, approval latency across regions and settlement per region?
3. The PSP or the bank becomes unreachable in the middle of a payment. What do you do?
4. Suppose the hold request goes onto a queue and you acknowledge it at once. What result does the merchant actually have?
5. Where does deduplication live?
6. How does the batch stage scale?
7. Can the system approve part of an amount?
8. How long does a hold last?
9. Which party produces each settlement report, and which key identifies a row in it?

## Assumptions

1. **Scope:** The main answer covers hold, charge, batch and reconciliation. A separate section adds coffee-shop orders, so it can be skipped in the phone-screen version.
2. **Role of the system:** We are the platform between merchants and PSPs. PSPs talk to the card networks and banks.
3. **Meaning of a transaction:** One transaction is one payment, with one hold and one charge. The peak is 10,000 holds and 10,000 charges in the same second.
4. **Average load:** The average is 3,000 payments per second. The source gives only the peak.
5. **Hold length:** Our hold lasts 24 hours by default, and it is a setting per merchant type. It always ends well before the PSP's own approval ends.
6. **Partial approval:** It is off by default. A merchant can turn it on, and the response then shows `approved_amount`.
7. **Final amount:** A charge can be lower than the hold. It can be higher only within a limit that the PSP and network allow for that merchant type. The example limit is 20%.
8. **Number of charges:** One hold allows one charge. The e-commerce variant needs several, and the answer shows that change.
9. **Automatic charge:** When the prompt has no separate charge step, the system charges the held amount as soon as the hold is approved. This choice covers variant 4.
10. **Meaning of settled:** An acknowledgment of the file only proves that the PSP received it. A payment becomes `settled` when the PSP accepts that item.
11. **Batch time:** The cutoff is 10pm in the settlement time zone of the merchant.
12. **Money type:** Amounts are integers in the minor unit, so 5.00 USD is 500. One payment has one currency.
13. **Out of scope:** Fraud scoring, disputes, tax and merchant onboarding are named and not designed.
