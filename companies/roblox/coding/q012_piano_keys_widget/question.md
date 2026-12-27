# q012: Six piano keys in plain HTML, CSS and JavaScript

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Difficulty:** medium | **Roles:** SWE, frontend or full stack | **Level:** untagged (the trend guide speaks of senior frontend screens) | **Round:** phone screen (the trend guide also links this style of task to full-stack onsites) | **Reported:** Aug 2026 | **Mentions:** 1

**Source:** a reported Roblox interview (Aug 2026). The full page was available. It asks only for the browser widget. The Python event model, its signatures and the variants are mine, so that you can practice the logic with tests.

## Problem

Build a small piano on a web page. Use only HTML, CSS and JavaScript. Frameworks and third-party libraries are not allowed.

- The page shows six keys with the labels C, D, E, F, G and A.
- The interviewer gives you a CSS rule for `.key.active`. A key must have this style while the left mouse button holds it down, and it must lose the style as soon as the button is released.
- The keys `c`, `d`, `e`, `f`, `g` and `a` on the computer keyboard control the matching piano keys. A piano key is active while its letter is held, and it stops being active when that letter is released.
- Several piano keys can be active together. Each one stays active until its own input is released.
- Any other keyboard input has no effect.
- A click must not work as an on and off switch. A key is active only while something holds it.

**Python practice model:** The browser is replaced by a list of events. Each `Event(kind, value="", button=0)` is one of these:

| kind | value | button |
|---|---|---|
| `keydown`, `keyup` | the key name, such as `"c"` or `"Enter"` | not used |
| `mousedown`, `mouseup` | the note under the pointer, or `""` when there is none | 0 is left, 1 is middle, 2 is right |
| `mousemove` | the note now under the pointer, or `""` | not used |
| `blur` | not used | not used |

The `blur` event means that the page lost focus. Write these parts:

- `PianoKeys(slide=False)` holds the state of one piano. The `slide` option belongs to Variant 1.
- `PianoKeys.handle(event) -> list[str]` applies one event and returns the active notes from left to right.
- `PianoKeys.active() -> list[str]` returns the active notes from left to right.
- `active_after_each(events, slide=False) -> list[list[str]]` returns the active notes after each event, on a new piano.
- `sound_changes(events, slide=False) -> list[list[tuple[str, str]]]` belongs to Variant 2.

## Examples

Examples 1 and 2 restate the two examples in the source as events. Example 3 and Example 4 are mine, and they cover two situations that the source asks you to check.

**Example 1:** two letters are held together

```text
keydown c   -> [C]
keydown e   -> [C, E]
keyup c     -> [E]
keyup e     -> []
```

**Example 2:** other keys have no effect

```text
keydown k          -> []
keydown Enter      -> []
keydown ArrowLeft  -> []
```

**Example 3:** both inputs hold the same note

```text
keydown d          -> [D]
mousedown D        -> [D]
mouseup D          -> [D]
keyup d            -> []
```

**Example 4:** the button is released away from the key

```text
mousedown F        -> [F]
mouseup (no key)   -> []
```

## Constraints

- The source gives no limits on time or size. The keyboard has six keys.
- A held letter can send many `keydown` events before its one `keyup`.
- The Python model raises `ValueError` for an unknown event kind, a value that is not text, a mouse value that is neither one of the six labels nor `""`, and a pressed or released button that is not a whole number of 0 or more. A rejected event changes nothing.

## Variants

The source reports no variants. These two are mine.

- **Variant 1:** With `slide=True`, the held mouse pointer plays the key that is under it. A move to another key releases the old one and activates the new one. Nothing is held by the mouse while the pointer is off the keys. The slide continues when the pointer comes back with the button still down. It must begin with a left press on a key.
- **Variant 2:** The piano also plays sound. For each event, return the notes that must stop, as `("stop", note)`, and then the notes that must start, as `("start", note)`. Each group goes from left to right. A note that is already active does not start again.

## Follow-ups

The source lists no interviewer follow-ups. It does advise you to test an unrelated key, two letters together, both inputs on one note, and a release outside the pressed key. These likely follow-ups are mine.

1. What happens when the window loses focus while a key is held?
2. What happens when Shift, Caps Lock, Ctrl or Command is involved?
3. How would you support several fingers on a touch screen?
4. How would you add sound?
5. How would you make the piano accessible?
6. How would you test the widget?
7. How would the code change for 88 keys or for a key map that the user can edit?

## Assumptions

- **Pointer leaves the key:** The source does not settle this case. In the base problem the pressed key stays active until the left button is released, wherever the pointer is. Variant 1 gives the other behavior.
- **Release place:** A left release at any place ends the mouse hold, even over a different key.
- **Two inputs on one note:** The note stays active until both inputs have let go.
- **Letter case:** `c` and `C` both mean the note C. A hold that starts as `c` can end as `C`, because Shift may change in between.
- **Repeated keydown:** It changes nothing while the letter is held, and one `keyup` ends the hold.
- **Lost release:** A new left press replaces the earlier mouse hold. A left press away from the keys ends it.
- **Other buttons:** Presses and releases of the middle or right button have no effect.
- **Focus loss:** `blur` ends every hold. A later repeated `keydown` makes the note active again.
- **Release without a press:** It has no effect.
- **Sound:** The source does not mention sound, so the base problem is only visual.
- **Shortcuts:** The Python model has no modifier state. The browser code ignores a `keydown` that arrives with Ctrl, Alt or Command. It still ends a hold when the letter is released with a modifier down.
