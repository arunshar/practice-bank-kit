# o055: Android screen: usage-limit design and a Compose rating dialog

**Metadata:** kind system-design | topic ML system design | roles SWE (Android) | level untagged | round phone screen with two Android rounds, length not shown | reported month last asked Nov 2026, with a second linked report from Jun 2026 | difficulty untagged | mentions 2 | frequency low

**Tags shown:** Android, API design, quotas, i18n, frontend

**Source:** a reported OpenAI interview (Nov 2026). The source gives the two tasks, the rules, three warnings and three practice tasks. It gives no examples, numbers, field names or status codes. The bank labels every detail that it added.

## Problem

An Android candidate gets two rounds, and both are about Android. They use the client of a chat app such as ChatGPT.

### Round 1: usage limit

A user can send only a limited amount of work to the assistant in a period of time. Design what happens when the user reaches that limit.

1. **API response:** The user sends a message. How does the response to that message show that the limit was reached? Which fields does it carry, and which of them does the client show as they are or format itself? The source says that the round is mostly about this contract.
2. **SnackBar:** Tell the user about the limit with a SnackBar that has three parts. It says that the model hit its usage limit, it has a link to upgrade to Plus, and it says "retry after X hours".
3. **Languages:** The client must support several languages.

The discussion can widen to other parts of mobile design in Kotlin and Compose. The source names HTTP API design, MVVM, concurrency, navigation and the ViewModel lifecycle.

### Round 2: rating dialog

Build a dialog in Jetpack Compose with these parts:

1. It has 1 to 5 stars that the user can select.
2. It has a text field for a review.
3. It has a Submit button. The button stays disabled until the user has picked a star rating and has also typed a review.
4. After the submission, the dialog switches to a confirmation view that says that the review was submitted.

The interviewer may make the UI harder during the round. The source warns that a candidate who is not fluent in Compose will run out of time. It suggests 25 minutes as the practice time for this dialog, with the state in a ViewModel.

## Examples

The source gives no examples. The cases below were written for this bank, and every number in them is a practice value.

**Usage limit:** The server time is 14:00:00 UTC on 10 December 2026, and the limit resets at 15:30:00 UTC.

| Case | Input | Expected behavior |
|---|---|---|
| Limit reached | A free user sends one message too many. | The API denies it with a reset time of 15:30 UTC and a wait of 5,400 seconds. The draft stays in the text box. |
| US English, Chicago | The denial above | The SnackBar says that the model hit its limit and to retry after 2 hours, and it has an upgrade link. The lasting banner shows 9:30 AM. |
| German, Berlin | The denial above | The same SnackBar appears in German. The banner shows 16:30. |
| Already on Plus | A Plus user reaches the Plus limit. | The SnackBar shows the message and the wait, and it has no upgrade link. |
| Two denials | Two sends are denied within one second. | One SnackBar appears. |
| Rotation | The phone rotates while the SnackBar is visible. | The message is not lost. |

**Rating dialog:** The first four rows follow from the reported rule. The others use the Assumptions section.

| Stars | Review | Request in flight | Submit |
|---|---|---|---|
| 0 | empty | no | disabled |
| 0 | "Nice" | no | disabled |
| 4 | empty | no | disabled |
| 4 | "Nice" | no | enabled |
| 4 | three spaces | no | disabled |
| 4 | "Nice" | yes | disabled |
| 5 | 501 characters | no | disabled, with a length error |

When the request for 4 stars and "Nice" succeeds, the form disappears and the confirmation view takes its place in the same dialog.

## Constraints

- The app must use the server's answer as the truth. A modified client or a wrong phone clock must not raise the limit.
- The user must not lose the message that was denied.
- The SnackBar text must work with long translations, right-to-left languages and the local time format.
- The dialog must keep its content when the phone rotates.
- The report gives no traffic figures, status code, field names or limit values. Ask for them, or state your own.

The first four constraints are the bank's own.

## Variants

The source says only that the interviewer may raise the difficulty of the dialog. The changes below are the bank's guesses for practice.

1. Add a character counter and a length limit.
2. Show progress while the request runs, and show an error with a retry when it fails.
3. Ask for a reason when the rating is 1 or 2 stars.
4. Let the user change the rating after the submission.

## Follow-ups

**Reported by the source as probes:**

1. Two SnackBar messages are triggered almost at the same moment. What does the user see?
2. How does Compose state trigger a SnackBar?
3. Which fields of the error does the client show as they are, and which does it format?

**Written for this bank as likely next questions:**

4. How does the app tell a usage limit apart from a short burst limit or an overloaded server?
5. What if the limit is reached after a streamed answer has started?
6. The phone clock is two hours wrong. What does the user see?
7. The user buys Plus. How does the app unlock, and what happens to the denied message?
8. The user reaches the limit on the phone while a tablet is open. What does the tablet show?
9. An old app version receives a new kind of limit. What does it do?
10. A SnackBar disappears after a few seconds. Is it the right component by itself?
11. How do you make the star row work with a screen reader?
12. How do you prevent two submissions from two quick taps on Submit?
13. What happens to a send in progress when the user rotates the phone, leaves the screen or loses the process?
14. How do you test both rounds?

## Assumptions

- **Submit condition:** The reported rule needs a star rating and review text. The bank adds three details. A review of spaces only counts as empty, a review has at most 500 characters, and Submit is disabled while a request is in flight.
- **Rounding of the wait:** The SnackBar rounds the wait up to whole hours, so 5,400 seconds becomes 2 hours. A wait of less than one hour is shown in minutes, also rounded up.
- **Status code:** The API uses HTTP 429 with a `Retry-After` header and a typed JSON body. The source names no code.
- **Limit rule:** A plan allows a fixed number of messages in a 3-hour window that starts with the first message. Free allows 40 and Plus allows 200. These are practice numbers and not real product limits.
- **What counts:** A message counts once its answer starts. A failure before the first token does not count.
- **Main focus:** Round 1 is mostly about the API contract and the client. The server counter gets a short design, because an interviewer may ask how the number is enforced.
- **Upgrade path:** The upgrade link opens a screen inside the app, and the purchase goes through Google Play Billing.
- **Traffic:** There are 100 million daily Android users who send 10 messages each. These are practice figures.
- **Rating target:** The rating is private product feedback that goes to our own backend. It is not a Google Play store review.
- **One rating per user and target:** A second submission replaces the first.
- **UI toolkit:** The app uses Kotlin, Compose and Material 3.
