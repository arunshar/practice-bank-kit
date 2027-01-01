# u139: Validation and retry for a multi-step LLM extraction pipeline

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE on an AI and LLM engineering team | **Level:** senior | **Round:** onsite, in the slot for coding or system architecture | **Reported month:** Nov 2026 | **Mentions:** 1 (reported frequency: single report) | **Difficulty:** not stated

**Source:** a reported Uber interview (Nov 2026). The source says that the full prompt and the grading rules are thin. Its section about the approach was not available, so this bank did not read it.

## Problem

A pipeline uses a language model several times to pull structured data out of documents. The steps form a chain. Each step returns JSON, and the next step uses that JSON as its input.

Most of the time the JSON has the agreed structure. Sometimes a step returns JSON that is slightly off, and the next step then fails.

Design the part of the system that finds the bad output and recovers from it. Your design has to meet these goals:

1. It detects output that does not match the agreed structure.
2. It recovers by a retry or a correction, and the pipeline continues to the end.
3. It wastes as few tokens as possible on recovery.
4. It keeps the processing time low.
5. It stays inside strict time limits for each request.

This is a discussion about architecture. The report says that it is not an algorithm problem.

## Examples

The source gives no example. This one was written for this bank. The pipeline reads a receipt, and step 2 returns this text:

```json
{"vendor": "Lakeside Diner", "currency": "usd", "total": "42.50",
 "line_items": [{"desc": "Lunch", "amount": 30.0, "category": "meal"},
                {"desc": "Parking", "amount": 12.5}]}
```

Step 3 expects this structure:

| Field | Rule |
|---|---|
| `vendor` | Text that is not empty |
| `currency` | `USD` or `EUR` |
| `total` | A number, equal to the sum of the line amounts |
| `line_items[].description` | Text |
| `line_items[].amount` | A number |
| `line_items[].category` | `meals`, `transport`, `lodging` or `other` |

The output has six deviations. The currency is in lower case, and the total is text. Both lines use `desc` as the name for `description`. The first category is not on the list, and the second category is missing.

**Question to settle:** What should the system do with each deviation, and what does each choice cost?

## Constraints

The source gives no numbers. It names three points that you should settle before you commit to a design:

- How much retrying is allowed.
- Whether the time limit covers one step or the whole chain.
- Whether a partial result is acceptable.

## Variants

The source shows no variants. These are practice variants that this bank adds:

1. Two of the steps do not depend on each other, so they can run at the same time.
2. The pipeline runs as an overnight batch with no time limit for one request.
3. The model provider can force the output to follow a JSON schema.

## Follow-ups

The source lists no follow-up questions. These are likely ones, written for this bank:

1. A corrected payload passes validation. How do you know that the corrected value is true?
2. The provider updates the model, and the share of bad outputs jumps from 5% to 40%. What happens?
3. The client gives up and sends the same request again. Do you pay for every step twice?
4. The document does not contain a required value. How do you stop the model from making one up?
5. How do you change the schema of step 2 without breaking step 3?
6. How do you compare a correction with a full re-run, in tokens and in seconds?
7. Which failures should never get a correction call?

## Assumptions

These choices are mine, because the source leaves them open. Say them aloud and let the interviewer change them.

- **Chain:** The pipeline has four steps that run one after another.
- **Time limit:** The whole request has a hard limit of 20 seconds. No step has its own fixed limit.
- **Partial results:** A caller can accept a partial result, and each missing field is then named in the response.
- **Step size:** One step reads 3,000 tokens and writes 300 tokens.
- **Model speed:** The first token arrives after 0.5 seconds, and the model then writes 100 tokens per second. A step takes 3.5 seconds in a typical case and 4.2 seconds at the 95th percentile.
- **Price:** One output token costs as much as five input tokens.
- **Failure rate:** 5% of step outputs break the agreed structure, and failures are independent.
- **Traffic:** The system gets 200,000 requests per day, and the peak is five times the average.
- **Privacy:** The documents can hold personal data, so stored payloads need an owner and an expiry date.
