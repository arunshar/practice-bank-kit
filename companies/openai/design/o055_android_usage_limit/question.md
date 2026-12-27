# o055: Android screen: usage-limit design and a Compose rating dialog

**Metadata:** kind system-design | topic ML system design | roles SWE (Android) | level untagged | round mobile screen with two rounds, length not shown | reported month not shown | difficulty untagged | mentions 2 | frequency low

**Tags shown:** Android, API design, quotas, i18n, and 1 hidden tag

**Source:** a reported OpenAI interview (month not shown). Only a short summary was visible, and its last line was cut off. The bank therefore labels every detail that it added.

## Problem

The screen has two rounds. Both are about the Android client of a chat app such as ChatGPT.

### Round 1: usage limit

A user can send only a limited amount of work to the assistant in a period of time. Design what happens when the user reaches that limit.

1. **API response:** Define the response that tells the app that the limit was reached.
2. **SnackBar:** Show a SnackBar with a link to upgrade to Plus and the time after which the user can try again.
3. **Languages:** Make the feature work for users in different languages and regions (i18n).

The interviewer asks further about two client details. The first is how several SnackBars queue. The second is how a Compose screen triggers one.

### Round 2: rating dialog

Build a dialog in Jetpack Compose with these parts:

1. It has a row for a rating from 1 to 5 stars.
2. It has a text field for a review.
3. It has a Submit button that is enabled only when a condition holds.

The visible summary ends before it states the condition for Submit. Ask the interviewer for it.

## Examples

The source gives no examples. The cases below were written for this bank, and every number in them is a practice value.

**Usage limit:** The server time is 14:00:00 UTC on 10 December 2026, and the limit resets at 15:30:00 UTC.

| Case | Input | Expected behavior |
|---|---|---|
| Limit reached | A free user sends one message too many. | The API denies it with a reset time of 15:30 UTC and a wait of 5,400 seconds. The draft stays in the text box. |
| US English, Chicago | The denial above | The SnackBar shows the local time 9:30 AM and an Upgrade action. |
| German, Berlin | The denial above | The SnackBar shows the local time 16:30 in German text. |
| Already on Plus | A Plus user reaches the Plus limit. | The SnackBar shows the reset time and no Upgrade action. |
| Two taps | Two sends are denied within one second. | One SnackBar appears. |
| Rotation | The phone rotates while the SnackBar is visible. | The message is not lost. |

**Rating dialog:** These rows use the Submit condition from the Assumptions section.

| Stars | Review | Request in flight | Submit |
|---|---|---|---|
| 0 | empty | no | disabled |
| 0 | "Nice" | no | disabled |
| 4 | empty | no | enabled |
| 4 | "Nice" | yes | disabled |
| 5 | 501 characters | no | disabled, with a length error |

## Constraints

- The app must use the server's answer as the truth. A modified client or a wrong phone clock must not raise the limit.
- The user must not lose the message that was denied.
- The SnackBar text must work with long translations, right-to-left languages and the local time format.
- The dialog must keep its content when the phone rotates.
- The report gives no traffic figures, status code, field names or limit values. Ask for them, or state your own.

## Variants

The source reports no variants.

## Follow-ups

**Reported by the source as probes:**

1. What happens when several SnackBars are requested at the same time?
2. How does the Compose UI trigger the SnackBar?

**Written for this bank as likely next questions:**

3. How does the app tell a usage limit apart from a short burst limit or an overloaded server?
4. What if the limit is reached after a streamed answer has started?
5. The phone clock is two hours wrong. What does the user see?
6. The user buys Plus. How does the app unlock, and what happens to the denied message?
7. The user reaches the limit on the phone while a tablet is open. What does the tablet show?
8. An old app version receives a new kind of limit. What does it do?
9. A SnackBar disappears after a few seconds. Is it the right component by itself?
10. How do you make the star row work with a screen reader?
11. How do you prevent two submissions from two quick taps on Submit?
12. How do you test both rounds?

## Assumptions

- **Submit condition:** Submit is enabled when 1 to 5 stars are selected, the review has at most 500 characters, and no request is in flight. The review text is optional. The source text was cut off, so this is our choice.
- **Status code:** The API uses HTTP 429 with a `Retry-After` header and a typed JSON body. The source names no code.
- **Limit rule:** A plan allows a fixed number of messages in a 3-hour window that starts with the first message. Free allows 40 and Plus allows 200. These are practice numbers and not real product limits.
- **What counts:** A message counts once its answer starts. A failure before the first token does not count.
- **Main focus:** Round 1 is mostly about the client and the API contract. The server counter gets a short design, because an interviewer may ask how the number is enforced.
- **Upgrade path:** The Upgrade action opens a screen inside the app, and the purchase goes through Google Play Billing.
- **Traffic:** There are 100 million daily Android users who send 10 messages each. These are practice figures.
- **Rating target:** The rating is private product feedback that goes to our own backend. It is not a Google Play store review.
- **One rating per user and target:** A second submission replaces the first.
- **UI toolkit:** The app uses Kotlin, Compose and Material 3.
