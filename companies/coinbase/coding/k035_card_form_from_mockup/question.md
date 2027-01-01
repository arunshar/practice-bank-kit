# k035: Card with an input and validation, built to a mockup

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Difficulty:** medium | **Roles:** SWE (frontend) | **Level:** a mid-level bar is mentioned | **Round:** onsite Frontend Domain coding round, 60 minutes | **Reported:** Feb 2026 | **Mentions:** 1

**Source:** a reported Coinbase interview (Feb 2026). It gave a summary of the round. It gave no mockup, no validation rules, no test names and no examples. The card, the rules, the signatures and the examples below are this bank's own practice version.

## Problem

You receive a mockup, as a Figma file or a static image, and you rebuild it as a React component. The mockup is usually a card with an input, a button and a validation message. A test suite runs against the component, with 1 or 2 hidden tests for each visible feature. After the main build, the interviewer announces two extension features.

**Practice version:** The card sends money. It has one input labelled "Amount", one button labelled "Send" and one line for a message. The user holds a balance.

This entry practices the behavior of the card in Python, so that tests can check it. Then you write the real React component.

**Part 1, the validation rule:** `validate_amount(text, balance)` returns `None` for a valid amount, or the message for the first rule that fails. Spaces at both ends of `text` are ignored.

| Order | The text fails when | Message constant | Message |
|---|---|---|---|
| 1 | it is empty | `REQUIRED` | `Enter an amount.` |
| 2 | it is not ASCII digits with at most one decimal point and at least one digit | `BAD_FORMAT` | `Use digits and at most one decimal point.` |
| 3 | it has more than 2 digits after the point | `TOO_PRECISE` | `Use at most 2 decimal places.` |
| 4 | its value is zero | `NOT_POSITIVE` | `Amount must be more than 0.` |
| 5 | its value is larger than the balance | `OVER_BALANCE` | `Amount is more than your balance.` |

**Part 2, the card:** `AmountCard(balance, disabled=False)` holds the state. It has the attributes `value` (the text in the input), `disabled` and `status`. The status is `"idle"`, `"submitting"`, `"success"` or `"error"`.

- `type_text(text)` replaces the text in the input, as one keystroke or a paste does. It returns whether the card took the text.
- `blur()` records that the user left the input. It returns nothing.
- `submit()` starts a send. It returns a request id (1, 2, 3 and so on), or `None` when no send starts.
- `succeed(request_id)` and `fail(request_id, message)` deliver the answer of the server. Each returns whether it changed the card.
- `set_disabled(flag)` changes the `disabled` property.
- `view()` returns what the screen shows, as a dictionary with exactly the keys below.

| Key | Value |
|---|---|
| `value` | the text in the input |
| `input_disabled` | `True` when the card is disabled or a send is running |
| `button_disabled` | `True` when the card is disabled, a send is running, or the text is not valid |
| `button_label` | `"Sending..."` while a send is running, else `"Send"` |
| `spinner` | `True` while a send is running |
| `message` | the line of text under the input, or `None` |
| `message_role` | `"alert"` for a problem, `"status"` for the success line, or `None` with no message |
| `aria_invalid` | `True` when a validation message from Part 1 is showing |
| `aria_describedby` | `"amount-message"` when a message is showing, else `None` |
| `aria_busy` | `True` while a send is running |

**Which message shows:**

1. No message shows while a send is running.
2. After a failed send, the message of the server shows.
3. After a successful send, `Sent.` shows.
4. Otherwise the validation message shows, but only after the user has typed, left the input or pressed submit. It stays hidden while the card is disabled.

**What each event does:**

- A keystroke is validated at once. After a success or a failure, it also returns the status to `"idle"`.
- `submit()` with text that is not valid starts nothing, and the validation message shows from then on.
- `type_text`, `blur` and `submit` do nothing while the card is disabled or a send is running.
- A success clears the input. `Sent.` stays until the next keystroke that the card takes, even after `blur()` or `submit()`.
- A failure keeps the text, so that the user can send again.

**Part 3, the trading panel variant:** `PriceTicker()` models the price line of the panel.

- `apply(seq, price, at_ms)` receives one price update. It returns `True` when the update is shown, and `False` when it is older than or equal to the last shown update.
- `view(now_ms)` returns a dictionary with the keys `price` (the text of the last shown update, or `None`), `direction` (`"up"`, `"down"`, `"flat"` or `None`) and `flashing`.
- The direction compares the last two shown prices. The line flashes for `FLASH_MS = 500` milliseconds after an up or down move.

## Examples

The source shows no examples. All of these were written for this bank.

**Example 1:** the validation rule with a balance of `"100.00"`

```text
""       -> "Enter an amount."
"12."    -> None
".5"     -> None
"1,000"  -> "Use digits and at most one decimal point."
"1.500"  -> "Use at most 2 decimal places."
"0.00"   -> "Amount must be more than 0."
"100"    -> None
"100.01" -> "Amount is more than your balance."
```

**Example 2:** one send that fails and then succeeds

```text
card = AmountCard("100.00")
card.view()                 -> no message, button disabled
card.type_text("25")        -> True, button enabled
card.submit()               -> 1, spinner on, input disabled
card.submit()               -> None
card.fail(1, "Network error.") -> True, "Network error." shows, "25" is still there
card.submit()               -> 2
card.succeed(2)             -> True, input is empty, "Sent." shows
```

**Example 3:** the price line

```text
ticker.apply(1, "64000.00", 0)     -> True,  view(0):   no direction, no flash
ticker.apply(2, "64010.50", 1000)  -> True,  view(1000): "up", flashing
view(1500)                         -> "up", not flashing
ticker.apply(2, "63000.00", 1600)  -> False, nothing changes
ticker.apply(3, "64010.5", 2000)   -> True,  view(2000): "flat", no flash
```

## Constraints

The source gives no limits. This bank uses these limits:

- The text of the input holds 0 to 1,000 characters.
- `balance` is text in the accepted form, with at most 2 decimals and no spaces. Zero is allowed. Anything else raises `ValueError`.
- A failure message is a text that is not empty.
- A request id that was never handed out raises `ValueError`. That includes zero, negative numbers and values that are not plain integers.
- A price is ASCII digits with at most one decimal point, and it is larger than zero. It may have any number of decimals.
- `seq` is a positive integer. `at_ms` and `now_ms` are integers of 0 or more, on the same clock.
- The clock does not go backwards. An `at_ms` or `now_ms` earlier than the last shown update raises `ValueError`. There is one exception. When `seq` is not larger than the last shown one, `apply` returns `False` even if `at_ms` is earlier.

## Variants

- **Crypto trading panel (from the source, reported Feb 2026):** You rebuild a small trading panel from an animated GIF, including how the price ticker behaves. You have to read the behavior from the animation. Part 3 is our practice version. See also k023, which covers the design of a trading frontend.

## Follow-ups

The source names these typical extensions. Two of them are announced after the main build.

1. Add an error state to the input.
2. Make the submit asynchronous, with a loading spinner.
3. Add accessibility labels.
4. Support a `disabled` prop.

The source also advises that code which matches the spec can still fail. These are likely discussion points.

5. Which props did you expose so that others can reuse the component?
6. What did you leave out, and what would you add before production?
7. How do error boundaries fit into this component? (The source lists error boundaries in its preparation advice.)
8. Before you code the animated variant, how do you describe what you see? (From the source advice.)

## Assumptions

1. **Mockup and field:** The source shows no mockup. We chose an amount field, because it fits a trading company and gives clear rules.
2. **Rule order:** Only the first failing rule shows. `"0.000"` fails rule 3 before rule 4.
3. **Accepted forms:** `"12."` and `".5"` are valid, because users pass through them while they type. `"."`, `"-1"`, `"+1"`, `"1e3"` and `"1,000"` are not valid. Non-ASCII digits are not valid.
4. **Spaces:** Only the space character is trimmed from the ends. A tab or a newline is a format error.
5. **Exact money:** Amounts compare exactly as decimals. An amount equal to the balance is valid.
6. **First view:** An untouched empty input shows no message, but the button is disabled.
7. **Server error:** It does not set `aria_invalid`, because the text itself passed the rules.
8. **Disabled during a send:** The answer of the server still applies. The card stays disabled until `set_disabled(False)`.
9. **Stale answers:** An answer for a request that is not the running one returns `False` and changes nothing.
10. **Ticker order:** Updates carry a sequence number. A number that is not larger than the last shown one is dropped. Gaps are fine.
11. **Ticker flash:** The line flashes while `now_ms - at_ms < 500`, so it is off at exactly 500. A flat move and the first price do not flash. A flat move also ends a flash that was running.
12. **Ticker equality:** Prices compare as numbers, so `"100"` and `"100.00"` are equal.
