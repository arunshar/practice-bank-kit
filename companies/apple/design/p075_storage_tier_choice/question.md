# p075: Choose a storage tier for user files with ML

**Metadata:** kind ml-system-design | topic ML system design | role Senior Machine Learning Engineer on an iCloud team that works on time series and operations research | level senior | round first round, a hiring manager resume deep dive | difficulty not tagged | frequency not tagged | reported Sep 2026 | mentions 1

**Source:** a reported Apple interview (Sep 2026).

## Problem

A cloud drive holds files for its users. Each file can sit in hot storage or in archive storage. Hot storage costs more per month but is quick and cheap to read. Archive storage costs less per month, but each read costs more and may take longer.

Design the whole system that decides where each file should live. The system first predicts how likely a file is to be read in a coming period, or how many reads it will get. It then uses that prediction to pick a tier.

Your answer must cover six areas:

1. State what the model predicts and how you build one training example.
2. List the features, and explain how you keep future information out of them.
3. Show how the prediction meets storage price, read and retrieval price, the cost of moving a file, and latency or SLA limits.
4. Handle three hard cases: very few files are read, some files are brand new, and access habits change.
5. Measure the model and the policy offline, and then prove online that money is saved and users are not hurt.
6. Watch for drift, odd costs and SLA risk, and explain how you roll back.

## Examples

The report gives one example of tiers: AWS S3 Standard as the hot tier and AWS S3 Glacier as the archive tier. It gives no numeric example.

The data below was made for this bank so that a drill can use real arithmetic. The prices are round illustrative figures, so do not quote them as current vendor prices.

| Tier | Storage, $ per GB-month | Retrieval, $ per GB | Read request, $ per 1,000 | Move in, $ per 1,000 files | First byte | Minimum stay |
|---|---|---|---|---|---|---|
| Hot | 0.0230 | 0 | 0.0004 | not used | milliseconds | none |
| Instant archive | 0.0040 | 0.03 | 0.0100 | 0.02 | milliseconds | 90 days |
| Offline archive | 0.0036 | 0.01 | 0.0500 | 0.03 | hours | 90 days |

| File | Size | Expected reads in the next 90 days | Current tier |
|---|---|---|---|
| A | 3 MB | 0.1 | hot |
| B | 40 MB | 3 | hot |
| C | 100 KB | 0.01 | hot |
| D | 2 GB | 0.02 | hot |

Choose a tier for each file, and show the cost of each choice.

## Constraints

- Tiers differ in storage price, in read and retrieval price, and in access latency.
- Moving a file costs money, so the policy must count that cost.
- Latency or SLA limits can rule a tier out, even when it is the cheapest.
- Files that get read are a small minority, so the classes are severely imbalanced.
- The report gives no user count, file count, traffic figure, price or SLA. The candidate must propose them.

## Variants

- **Spoken version:** The hiring manager asked how to pick a tier for user files when the tiers have different costs. The candidate described it as a classification problem that predicts the chance of access.
- **Count version:** The written version also allows a prediction of the expected number of reads in the window.

## Follow-ups

The report records no follow-up question on this problem. The next round of the same loop asked about forecasting daily storage demand for data centers, which is a separate question in this bank.

These extra probes were written for this bank, and nobody reported them:

1. Why is a 0.5 cutoff on the access probability wrong here?
2. When does the expected number of reads matter more than the chance of at least one read?
3. You downsampled the unread files. How do you get true probabilities back?
4. A user sets up a new phone, and thousands of archived files are read in one hour. What happens?
5. Finance says that the bill went up in the first week of the rollout. Is the policy broken?
6. How would you extend the design from two tiers to five?
7. How long does a full rollback take, and what does it cost?

## Assumptions

- **Tiers:** The main answer uses hot and instant archive for files that a user can open. It treats offline archive as a tier that must pass a strict latency gate.
- **Two-tier reading:** If the interviewer insists on hot against an hours-long archive, the same formula holds, and the latency gate decides almost every case.
- **Prices:** The table above is illustrative. In a real system, a versioned price table supplies these values.
- **Horizon:** The report's notes suggest 30 days as an example. This answer decides on 90 days because the assumed minimum stay is 90 days, and it keeps a 30-day target for quick monitoring.
- **Target:** The model predicts both the chance of any read and the expected number of reads.
- **Read:** A read is any request that fetches the original bytes from the storage tier. Thumbnail views and cache hits do not count.
- **Cost formula:** The formula in the report's notes adds expected reads times a read cost to access probability times a retrieval cost. That may charge the same bytes twice. This answer charges each retrieval once.
- **Scale:** The answer assumes 1 billion accounts, 1,000 files per account and a mean size of 3 MB.
- **New files:** A new file stays hot for its first 30 days.
- **Default:** Hot is the safe tier whenever a prediction, a price or a feature is missing.
- **Privacy:** The model uses metadata and access logs that policy permits, and it never reads file content.
- **Durability:** All tiers are assumed to give the same durability, so tier choice affects cost and latency only.
