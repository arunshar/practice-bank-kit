# k035: Solution

## Clarifying questions:

1. Can I see every state in the mockup, such as empty, typing, invalid, sending, failed and sent?
2. What are the exact validation rules and message texts, and which ones do the tests read?
3. How do the tests find elements? They may use roles, label text or test ids.
4. Does validation run on each keystroke, on blur or on submit?
5. Who sends the request: the card, or a callback that the parent passes in?
6. Which extension features come next, so that I leave room for them?
7. For the GIF variant: what triggers each change, how long does a highlight last, and can updates arrive out of order?

## Brute force:

The first version keeps a separate state variable for each thing on the screen: `error`, `isInvalid`, `buttonDisabled`, `showSpinner` and `message`. Every event handler updates all of them.

Each event costs $O(L)$ time for a text of length $L$, so speed is not the problem. The problem is that the flags can disagree. For example, one handler clears `showSpinner` and forgets `buttonDisabled`.

## Optimal approach:

Store only what cannot be computed again:

- the text,
- whether the user has interacted,
- the request status (`idle`, `submitting`, `success`, `error`),
- the message of the server.

Compute everything else while rendering. The validation problem is a pure function of the text and the balance. The button is disabled when the card is disabled, or a send is running, or that function returns a message. The spinner is `status == "submitting"`.

**Key insight:** A value that you compute during rendering cannot fall out of step with the state it comes from.

**Money:** The check works on the text and compares exact decimals. JavaScript and Python floating point numbers cannot hold every large or fractional amount.

**Async safety:** Each send gets an id, and only the answer for the running send may change the card. The submit handler also validates again and refuses a second send.

## Why it is optimal:

Validation must read the whole text in the worst case. A single bad character at the end changes the answer, so a check that skips it can be wrong. That gives a lower bound of $\Omega(L)$, and the regular expression used here has no nested ambiguity, so it matches in $O(L)$.

On the state side, each of the four stored facts changes the screen in some case. For example, an untouched empty input shows no message, while a touched one shows `Enter an amount.` You cannot read that difference from the text alone.

## Complexity:

- One keystroke or one render costs $O(L)$ time and $O(L)$ space.
- One ticker update costs $O(P)$ time for a price of $P$ characters, and the ticker stores only the last price.

## The React component

**Not run:** I did not run this component, because this entry has no React test setup. The Python model in `solution.py` is what the tests check.

```tsx
import { FormEvent, useId, useRef, useState } from "react";

const SHAPE = /^(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)$/;

function toCents(text: string): bigint {
  const [whole, fraction = ""] = text.split(".");
  return BigInt(whole || "0") * 100n + BigInt(fraction.padEnd(2, "0"));
}

export function validateAmount(raw: string, balance: string): string | null {
  const text = raw.replace(/^ +| +$/g, "");
  if (!text) return "Enter an amount.";
  if (!SHAPE.test(text)) return "Use digits and at most one decimal point.";
  if ((text.split(".")[1] ?? "").length > 2) return "Use at most 2 decimal places.";
  const cents = toCents(text);
  if (cents === 0n) return "Amount must be more than 0.";
  if (cents > toCents(balance)) return "Amount is more than your balance.";
  return null;
}

type Status = "idle" | "submitting" | "success" | "error";

type Props = {
  balance: string; // for example "100.00", already checked by the caller
  onSubmit: (amount: string) => Promise<void>;
  disabled?: boolean;
};

export function AmountCard({ balance, onSubmit, disabled = false }: Props) {
  const [value, setValue] = useState("");
  const [touched, setTouched] = useState(false);
  const [status, setStatus] = useState<Status>("idle");
  const [serverError, setServerError] = useState("");
  const inFlight = useRef(false); // blocks a double submit before the next render
  const id = useId();
  const inputId = `${id}-amount`;
  const messageId = `${id}-message`;

  const problem = validateAmount(value, balance);
  const busy = status === "submitting";
  const locked = disabled || busy;
  const fieldError = status === "idle" && touched && !disabled ? problem : null;
  const alertText = status === "error" ? serverError : fieldError;
  const message = status === "success" ? "Sent." : alertText;

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (disabled || inFlight.current) return;
    setTouched(true);
    if (problem !== null) return;
    inFlight.current = true;
    setStatus("submitting");
    try {
      await onSubmit(value.replace(/^ +| +$/g, ""));
      setValue("");
      setStatus("success");
    } catch (error) {
      setServerError((error instanceof Error && error.message) || "Something went wrong.");
      setStatus("error");
    } finally {
      inFlight.current = false;
    }
  }

  return (
    <form className="card" onSubmit={handleSubmit} noValidate aria-busy={busy}>
      <label htmlFor={inputId}>Amount</label>
      <input
        id={inputId}
        inputMode="decimal"
        autoComplete="off"
        value={value}
        disabled={locked}
        aria-invalid={fieldError !== null}
        aria-describedby={message ? messageId : undefined}
        onChange={(event) => {
          setValue(event.target.value);
          setTouched(true);
          setStatus("idle");
        }}
        onBlur={() => setTouched(true)}
      />
      {message && (
        <p id={messageId} role={status === "success" ? "status" : "alert"}>
          {message}
        </p>
      )}
      <button type="submit" disabled={locked || problem !== null}>
        {busy && <span className="spinner" aria-hidden="true" />}
        {busy ? "Sending..." : "Send"}
      </button>
    </form>
  );
}
```

```css
.card { display: flex; flex-direction: column; gap: 8px; max-width: 320px;
        padding: 16px; border: 1px solid #ddd; border-radius: 8px; }
.spinner { display: inline-block; width: 12px; height: 12px; margin-right: 6px;
           border: 2px solid currentColor; border-right-color: transparent;
           border-radius: 50%; animation: spin 0.8s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
```

## Variants:

**Trading panel from a GIF:** Watch it twice, then say the state changes aloud before you code. For our version you would say: "A new price replaces the old one. It flashes by direction for a short time. A late update must not move the price back." Store the last sequence number, price, direction and arrival time. The flash is computed from the arrival time.

In React, the flash needs a render when it ends. This sketch is also not run.

```tsx
const [flashing, setFlashing] = useState(false);
useEffect(() => {
  if (direction !== "up" && direction !== "down") {
    setFlashing(false);
    return;
  }
  setFlashing(true);
  const timer = setTimeout(() => setFlashing(false), 500);
  return () => clearTimeout(timer); // a newer update restarts the timer
}, [seq, direction]);
```

Do not let color carry the direction alone. Add an arrow or a sign as well.

## Follow-ups:

1. **Error state:** Compute the message from the text, and show it after the first interaction. Set `aria-invalid`, link the message with `aria-describedby`, and give the input a visible error style that does not rely on color alone.
2. **Async submit with a spinner:** Use one status value, not several booleans. Disable the input and button, show the spinner, keep the text on failure, and block a second send with a ref. If the card can be reused for another account while a send runs, compare a request id before you apply the answer.
3. **Accessibility labels:** Use a real `label` with `htmlFor`, a real `form` and a submit button, so that Enter works. Use `useId`, so that two cards on one page do not share ids. The spinner is hidden from screen readers, and the button text says `Sending...`. A live region that already exists on the page is announced more reliably than one that appears with its text, so in production I would keep the message element mounted.
4. **`disabled` prop:** It disables the input and the button, hides the field error and also guards the submit handler. An answer that arrives later is still applied.
5. **Reusable props:** I expose `balance`, `onSubmit` and `disabled`. Likely next ones are `label`, `submitLabel`, a `validate` function and `className`. I would add them when a second caller needs them.
6. **What I left out:** Internationalization, decimal commas, currency formatting, a request timeout and cancel, analytics and full keyboard polish. In production the server validates again, and the request carries an idempotency key, so that a retry cannot send money twice.
7. **Error boundaries:** A boundary catches errors thrown while React renders its children. It does not catch errors from event handlers or from rejected promises. So the submit failure needs the `try` block, and the boundary around the card covers rendering bugs.
8. **Describing the animation:** Name each state, what triggers each change, how long it lasts and what stays fixed. Ask about everything the GIF cannot show, such as hover, focus, errors and late data.

## Pitfalls:

- `parseFloat("1abc")` returns `1`, so it does not validate anything.
- `<input type="number">` reports an empty value for some bad text, and it accepts forms such as `1e3`. A text input with `inputMode="decimal"` keeps control.
- Disabling the button is not a guard by itself. The handler still has to check.
- An error that appears before the user types looks like a bug.
- Clearing the text after a failure makes the user type it again.
- Using array indexes or fixed strings as ids breaks when two cards share a page.
- Matching the mockup and stopping there was reported to fail. Say what else production needs.

## How to say it in the interview:

1. "I will read the mockup and list the states first: empty, invalid, ready, sending, failed and sent."
2. "I will build the markup, then the styles, then the state, so that you see the card early."
3. "I store only the text, whether it was touched, and the request status. I compute the rest during render."
4. "Validation runs on each keystroke, and the button is disabled while the input is invalid."
5. "For the extensions I add the status union, the spinner, the labels and the `disabled` prop."
6. "For production I would add server validation, an idempotency key, an error boundary and translated text. I am skipping them to stay in time."

## Preparation drill

The source advises two timed builds from a mockup, at 45 minutes each. Build a styled card and a multi-step input form. Work in the same order each time: markup, styles, then state. The source also suggests naming what you skip. An example is `aria-describedby` on the validation message and the react-aria library for keyboard handling, if time does not allow them.

## A 60 second production talk

"Validation runs on every keystroke, and the server validates again. Loading disables the controls and blocks a second send. Errors keep the text and offer a retry. The `disabled` prop also guards the handler. For accessibility I use a label, `aria-invalid`, `aria-describedby` and a live message. An error boundary covers rendering bugs, while the submit path handles its own failures."
