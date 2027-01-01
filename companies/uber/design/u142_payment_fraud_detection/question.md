# u142: Fraud detection for a payments platform

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** MLE | **Level:** not stated | **Round:** onsite system design, length not stated | **Reported month:** May 2026 | **Mentions:** 1 (reported frequency: single report) | **Difficulty:** not stated

**Source:** a reported Uber interview (May 2026). The source gives the prompt, a list of topics and short notes. It gives no numbers.

## Problem

A payments platform handles many transactions, and some of them are fraudulent. Design a machine learning system that detects the fraudulent ones.

The round covers two halves, and you need both.

**The machine learning half:**

1. **Data:** How do you collect, clean and prepare the transaction data?
2. **Model:** Which models fit this problem? How do you deal with a data set in which fraud is rare?
3. **Evaluation:** Which metrics show that the model is good?
4. **Deployment:** How do you bring the model into production?
5. **After the launch:** What can go wrong later, and what do you do about it?

**The system design half:**

1. **Scale:** How does the system grow?
2. **Reliability:** How do you keep it working when parts fail?
3. **Throughput:** How does it handle a high number of transactions?
4. **Diagram:** Draw the whole system with its databases and servers, and show how they work together.

## Examples

The source gives no examples. These cases were made for this bank. Each one asks what the system should do.

| Case | Situation |
|---|---|
| Familiar customer | A customer of four years pays for a usual trip with the usual phone |
| New place | The same customer requests a trip in another country with a new phone |
| Many small tries | One device tries 30 different cards within two minutes |
| Repeat of a call | The payment server gets no answer in time and asks about the same transaction again |
| Missing data | The store with the history of each card does not answer |

## Constraints

The source states no traffic, delay or fraud rate. It expects you to settle two points first:

- Which decisions the system can make about a payment.
- How much time the score may take, because the customer is waiting.

## Variants

The source shows no variants. These are practice variants that this bank adds:

1. The platform serves many outside merchants, and each one accepts a different level of risk.
2. The fraud is a driver and a rider who work together on fake trips.
3. The fraud is a stolen customer account.

## Follow-ups

The topic lists in the Problem section are the reported questions. These are likely next questions, written for this bank:

1. How do you choose the score above which you act?
2. When do you learn that a payment was fraud, and how does that change training?
3. You never see what would have happened to a payment that you blocked. Why does that matter?
4. Your model has an accuracy of 99.87%. Is that good?
5. How do you make sure that training and serving use the same feature values?
6. The feature store is slow for ten minutes. What happens to payments?
7. Fraudsters change their behavior the day after the launch. What do you do?
8. Traffic grows by ten times. What changes?
9. How do you explain a block to a customer and to an auditor?

## Assumptions

These choices are mine, because the source leaves them open.

- **Platform:** It charges riders and eaters for trips and food orders, and it pays drivers and restaurants. The source says only "a payments platform".
- **Target:** The model predicts that the cardholder did not permit the payment. Fake trips and stolen accounts need their own models.
- **Decision point:** The system decides when the customer places the request, before the bank is asked and before a driver is sent.
- **Actions:** The system can approve, ask for an extra check, send to review or block.
- **Traffic:** There are 40 million payment attempts per day, and the peak is five times the average.
- **Delay:** The decision takes at most 100 ms at p99 on the server.
- **Fraud rate:** 0.1% of attempts are fraudulent.
- **Late labels:** I assume that 80% of the disputes of a payment arrive within 45 days, 95% within 75 days and 99% within 120 days. The real curve must be measured.
- **Availability:** The target is 99.99%, and payments continue under simple limits when the model is down.
- **Card data:** The system sees tokens and never a full card number.
- **Round length:** I plan for 60 minutes.
