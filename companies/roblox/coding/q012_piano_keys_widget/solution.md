# q012 solution: Six piano keys in plain HTML, CSS and JavaScript

**Clarifying questions:**

- Does the key stay active when the pointer leaves it while the button is still down? I assume yes, until the release.
- If the mouse and the keyboard hold the same note, must both let go? I assume yes.
- Should capital letters count, for example with Caps Lock on? I assume yes.
- Do you want touch input or sound? I assume that neither is part of the base task.
- Is the `.key.active` rule already in the page, and may I create the keys from JavaScript?

**Brute force:** Save every event. After each new event, look back through the history for each of the $k$ notes, and find the last press, release or blur that decides its state. This costs $O(nk)$ per event and $O(n^2 k)$ for $n$ events. It also needs $O(n)$ memory. The randomized test uses this method as its check.

**Optimal approach:** The key insight is that a note has two possible holders, the keyboard and the mouse. Store them separately, and compute the visible state from both.

1. Keep a set `keyboardHeld` and a set `mouseHeld`.
2. A press adds the note to the set of its own input. A release removes it from that same set.
3. In the browser, also remember which physical key started each note. The release looks the note up by `event.code`, because Shift or Option can change `event.key` during a hold.
4. After a change, call one function, `renderKey(note)`. It turns the `active` class on when either set contains the note.
5. Listen for `mouseup` on `window`, because the release may happen away from the key.
6. Clear both sets on `blur`, because the page may not receive later releases.

Adding a note to a set twice has no further effect. Repeated `keydown` events therefore need no special case.

**Why it is optimal:** Any method must read every event, so $n$ events need $\Omega(n)$ work. Listing the active notes after each event also needs time for the output. The state update here takes $O(1)$ time per event because the mouse holds at most one note.

One stored flag per note is not enough. Suppose the keyboard holds D in one case, and both inputs hold D in another. The screen looks the same in both cases. A `keyup` must clear D in the first case and keep it in the second. The program must therefore store which inputs hold the note.

**Complexity:** Let $k$ be the number of piano keys.

- The Python `handle` takes $O(1)$ expected time to update the state and $O(k)$ time to build the returned list. A `blur` takes $O(k)$ time.
- All $n$ events take $O(nk)$ time, and $k$ is 6 here. The state needs $O(k)$ space.
- In the browser, a letter press or release updates one element. A mouse press, a mouse release or a `blur` redraws all six keys, which keeps the code short.

**Browser code:** This is the full page, and it is also saved as `piano.html`. I ran its script in Node against a small stand-in for the DOM with `node test_piano.mjs`, and the eight cases passed. I have not run it in a real browser, so open it once and try the four checks from the source by hand.

```html
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Piano keys</title>
<style>
  .piano { display: flex; gap: 4px; }
  .key {
    width: 60px; height: 200px;
    display: flex; align-items: flex-end; justify-content: center;
    padding-bottom: 12px; box-sizing: border-box;
    border: 1px solid #333; border-radius: 0 0 6px 6px;
    background: #fff; color: #222; font: 18px sans-serif;
    cursor: pointer;
    user-select: none; -webkit-user-select: none;
  }
  /* The interviewer provides this rule. This one is a stand-in. */
  .key.active { background: #4a90d9; color: #fff; }
</style>
</head>
<body>
<div class="piano" id="piano"></div>
<script>
  const NOTES = ["C", "D", "E", "F", "G", "A"];
  const piano = document.getElementById("piano");
  const elements = new Map();       // note -> element
  const keyboardHeld = new Set();   // notes held by the keyboard
  const mouseHeld = new Set();      // notes held by the mouse
  const startedBy = new Map();      // physical key (event.code) -> note it started

  for (const note of NOTES) {
    const element = document.createElement("div");
    element.className = "key";
    element.textContent = note;
    element.addEventListener("mousedown", (event) => {
      if (event.button !== 0) return;
      releaseMouse();               // covers a release that the page never saw
      mouseHeld.add(note);
      renderKey(note);
    });
    piano.appendChild(element);
    elements.set(note, element);
  }

  // This is the only function that touches the active class.
  function renderKey(note) {
    const active = keyboardHeld.has(note) || mouseHeld.has(note);
    elements.get(note).classList.toggle("active", active);
  }

  function noteFor(event) {
    const note = event.key.toUpperCase();
    return elements.has(note) ? note : null;
  }

  function releaseMouse() {
    mouseHeld.clear();
    NOTES.forEach(renderKey);
  }

  function releaseKeyboard() {
    keyboardHeld.clear();
    startedBy.clear();
    NOTES.forEach(renderKey);
  }

  window.addEventListener("keydown", (event) => {
    if (event.ctrlKey || event.metaKey || event.altKey) return;  // Ctrl+C is a shortcut
    const note = noteFor(event);
    if (note === null) return;
    keyboardHeld.add(note);         // a repeated keydown changes nothing
    startedBy.set(event.code, note);
    renderKey(note);
  });

  window.addEventListener("keyup", (event) => {
    // macOS browsers can skip a letter's keyup while Command is down.
    if (event.key === "Meta") { releaseKeyboard(); return; }
    // Shift or Option can change event.key during a hold, but not event.code.
    const note = startedBy.get(event.code);
    if (note === undefined) return;
    startedBy.delete(event.code);
    keyboardHeld.delete(note);
    renderKey(note);
  });

  // The listener is on window, so a release away from the key still counts.
  window.addEventListener("mouseup", (event) => {
    if (event.button === 0) releaseMouse();
  });

  window.addEventListener("blur", () => {
    releaseMouse();
    releaseKeyboard();
  });
</script>
</body>
</html>
```

**Variants:**

- **Variant 1:** Remember that the left button went down on a key. While that is true, each `mousemove` replaces the mouse-held note with the note under the pointer. In the browser, handle `mouseover` on the piano, and use `event.target.closest(".key")` to find the note. The result is `null` in a gap between two keys, and then the mouse holds nothing. Also handle `mouseleave` on the piano and clear the mouse-held note there, because a move to a place outside the piano sends no `mouseover` to the piano. Keep the record that the button is down, so that the slide continues when the pointer comes back. The keyboard set does not change, so a slide over a letter-held key leaves it active.
- **Variant 2:** Compare the active notes before and after each event. Notes that disappeared must stop, and notes that appeared must start. A repeated `keydown` or a second holder gives no change, so the sound does not restart.

**Follow-ups:**

1. **Focus loss:** The user may press `c`, switch to another window and release it there. The page then gets no `keyup`, and C would stay active. The `blur` handler clears both sets. If the letter is still down when focus returns, a repeated `keydown` can make the key active again. For this reason I do not discard events with `event.repeat` set.
2. **Shift, Caps Lock, Ctrl and Command:** With Shift, a press can arrive as `c` and its release as `C`. With Option on macOS, the release of the same key can arrive as `ç`. So I normalize the case of a press, and I match a release by its physical key, `event.code`. I ignore a `keydown` that comes with Ctrl, Alt or Command, because Ctrl+C is a shortcut. I still handle every `keyup`, since a hold may have begun before the modifier. Browsers on macOS can skip a letter's `keyup` while Command is down, so I clear the keyboard set when Command is released.
3. **Several fingers:** I would use pointer events and a map from `pointerId` to note. `pointerdown` adds an entry, and `pointerup` or `pointercancel` removes it. A note is active when the keyboard set has it or when any entry in the map points to it. Two fingers on one key then work correctly. The keys also need `touch-action: none`, so that the browser does not scroll.
4. **Sound:** I would use the Web Audio API. A `start` change creates an oscillator with a gain node, and a `stop` change lowers the gain over a few milliseconds to avoid a click. Browsers usually block audio until the user acts, so I would create or resume the `AudioContext` inside the first press.
5. **Accessibility:** I would add a group label and a visible hint that names the letters. Real `button` elements give focus and a role. The prompt says that Enter must do nothing, so I would ask before I let Enter or Space play a focused key. The active style should not depend on color alone.
6. **Testing:** I would separate the held state from the DOM and test it with event lists, as the Python model does. A few browser tests would then cover the wiring. They would check a chord, both inputs on one note, a release outside the key, and focus loss.
7. **88 keys or an editable map:** The set of notes and the map from key name to note become data. One `mousedown` listener on the parent replaces a listener on each key. If the map changes during a hold, `startedBy` still releases the note that the key started. `event.code` identifies the physical key and suits a layout based on position. `event.key` suits this task, because the prompt names letters.

**Pitfalls:**

- One global "active key" variable breaks chords.
- One shared set breaks the case where both inputs hold the same note.
- A `mouseup` listener on the key itself misses a release that happens elsewhere.
- A `click` listener fires only after the release, so it cannot show a hold.
- A test on `event.button` is needed, because a right press also fires `mousedown`.
- `event.key.toUpperCase()` turns `Enter` into `ENTER`. Compare the whole string with the six notes, and never only its first letter. `ArrowUp` begins with A and `End` begins with E.
- A `keyup` handler that trusts `event.key` leaves C stuck when the user holds `c`, presses Option on macOS and then lets go of `c`.
- Text selection can start a native drag that hides the `mouseup`. The rule `user-select: none` prevents the selection.
- An online editor often shows the page in a frame. Click inside the frame first, or its script receives no keyboard events.

**How to say it in the interview:**

1. "I will confirm two rules first. A mouse hold ends on release anywhere, and a note stays active while either input holds it."
2. "I will keep two sets, one for the keyboard and one for the mouse. A single flag cannot tell me who still holds the key."
3. "I will build the six keys from an array, and one `renderKey` function will be the only code that touches the active class."
4. "Now I add the handlers. The press is on the key, and the release is on the window so that no key gets stuck."
5. "I will test an unrelated key, a chord, both inputs on one note, and a release outside the key."
6. "Last, I will cover focus loss and capital letters. With more time I would add touch through pointer events."
