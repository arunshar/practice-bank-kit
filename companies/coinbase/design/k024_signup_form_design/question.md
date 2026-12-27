# k024: Frontend signup form with an experiment

**Metadata:** kind system-design | topic ML system design | roles Frontend | level untagged | round frontend system design (virtual onsite) | reported May 2026 | mentions 1 | difficulty untagged

**Source:** a reported Coinbase interview (May 2026). The source gives a title and two keywords, which are tradeoffs and A/B testing. It gives no full statement, so the parts below that go further are marked as practice material.

## Problem

Design a signup form for a website. Present it as a frontend system design. You are expected to argue the tradeoffs of your choices, and to explain how you would run an A/B test on the form.

The report stops there. For practice, this bank splits the task into six parts:

- **Form structure:** Choose the fields and decide whether they sit on one page or in several steps.
- **Component design:** Show the reusable parts, the form state and the way a new field or step is added.
- **Validation and errors:** Say what the browser checks, what the server checks, and when each message appears.
- **Server contract:** Define the calls that the form makes, including retries and repeated clicks.
- **Quality:** Cover security, privacy, accessibility, page speed and translation.
- **Experiment:** State a hypothesis, assign visitors to variants, log exposures, choose metrics, size the test and decide.

## Examples

The source shows no examples. This bank wrote the following data for practice.

**Two variants of the form:**

| Variant | Steps |
|---|---|
| A (control) | One page with email, country, password and terms |
| B (treatment) | Step 1 has email, step 2 has country, and step 3 has password and terms |

**One visit in variant B:**

| Time | Visitor or system action | Expected result |
|---|---|---|
| 0 s | The page opens. | The first screen is already variant B, and one exposure is logged. |
| 5 s | The visitor types `sam@` and leaves the field. | A message under the field explains the problem. |
| 9 s | The visitor corrects it to `sam@example.com`. | The message disappears while typing. |
| 10 s | The visitor clicks the button twice. | The form sends one request. |
| 40 s | The visitor submits the last step, and the reply is lost. | A retry gives the same result and creates no second signup. |
| 70 s | The visitor enters the emailed code. | One account exists, and one conversion is recorded for variant B. |

**One experiment result:** Variant A has 700,000 exposed devices and 210,000 verified accounts. Variant B has 700,000 exposed devices and 212,100 verified accounts. Decide whether to ship B.

## Constraints

The source shows no numeric limits. The answer uses these practice numbers:

- 200,000 devices open the form each day, and peak traffic is 10 times the average.
- 30% of the devices that see the form end with a verified account.
- The largest visible element appears within 2.5 seconds for 75% of visits.
- The form works with a keyboard, a screen reader and a slow phone.

## Variants

The source reports no variants. The guide says that Coinbase frontend design rounds focus heavily on A/B testing, so the experiment may take a large part of the round. It also lists reusable components as a theme of these rounds.

## Follow-ups

The source reports no follow-ups. These are practice questions written for this bank:

1. The email already has an account. What does the form show?
2. The visitor starts on a phone and finishes on a laptop. Which variant gets the credit?
3. The result shows 700,000 devices in A and 693,000 in B. What do you do?
4. The product manager wants to stop on day 3 because B is ahead. What do you say?
5. Variant B gives more accounts, but fewer of them add money. Do you ship it?
6. The visitor refuses analytics cookies. What happens to the experiment?
7. How would another team reuse your form for a different flow?
8. The signup service is down for ten minutes during a market rally. What does the visitor see?

## Assumptions

- **Fields:** The form collects email, country, password and acceptance of the terms. The source does not list the fields.
- **Steps:** The number of steps is the thing under test. Variant A has one step and variant B has three.
- **Platform:** The target is a responsive web page. Native apps are out of scope.
- **Account creation:** An account exists only after the visitor proves control of the email address with a code.
- **Identity checks:** Document checks and other regulatory steps happen in a later flow. The signup form checks only whether the country is supported.
- **Social login and passkeys:** They are out of scope for the first version. The design leaves room for them as another credential type.
- **Success metric:** The primary metric is the share of exposed devices with a verified account within 24 hours. The source does not name one.
- **Unit of assignment:** The unit is the device, because the visitor has no account yet.
- **Experiment platform:** A shared configuration service and an event pipeline exist. The answer explains how the form uses them.
- **Scale:** All traffic numbers are invented for practice and are not Coinbase figures.
