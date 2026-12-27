# a047 solution: Three numbered buttons with data popovers

**Clarifying questions:**

1. May several panels stay open, or does opening one close the other? I assume one at a time.
2. What does the panel show while it loads, and what does it show when the request fails?
3. How can the user close a panel? I offer the close button, Escape, an outside click and the same numbered button.
4. What is the endpoint, and what does its JSON look like?
5. Should a second opening fetch again or reuse the first result?
6. Which parts of the picture matter most, and is the layout meant to work on a narrow screen?

**Brute force:** Each click handler sends a request, and its callback writes straight into the panel. This is short, but it is wrong when answers arrive out of order. The callback for button 1 can overwrite the panel after the user has moved to button 2. A correct slow version keeps the full history of $n$ events and rebuilds the visible state from it after each event. That costs $O(n)$ per event and $O(n^2)$ in total. The oracle in the tests works from a full log in this way.

**Optimal approach:** Keep a small state and draw the page from it. The state holds the open panel, its status, its data or error, and the id of the one request it is waiting for.

The key insight is that a panel number is not enough to recognize an answer. The user can click 1, close it and click 1 again. Two requests for panel 1 are then in flight, and only the second one matters. Every opening and every retry therefore gets a new request id. An answer changes the page only when its id is still live. Closing a panel removes its id, so a late answer finds nothing to change.

The Python model keeps two small maps, from panel to live request and from live request to panel. The browser code uses the same idea with less writing. It creates one `session` object per opening, and each callback checks `active !== session` before it touches the page.

**Why it is optimal:** Three facts support the design.

- **Correctness:** An open panel has a live id only while it is loading. An id is never issued twice, and it is removed on the first answer or when its panel closes. So an applied answer belongs to the latest request of a panel that is still open.
- **Time:** Each event changes at most two panels, so it takes constant expected time with hash maps. Any method must read each of the $n$ events, so $\Omega(n)$ total time is a lower bound and the model meets it.
- **Requests:** The base rule fetches on every opening, so one request per opening and one per retry is exactly what the rule asks for. With reused data, a panel with no saved result must send at least one request, and the model sends exactly one.

**Complexity:** Let $k$ be the number of open panels and $p$ the number of panels.

- `click`, `close`, `escape`, `retry`, `resolve`, `reject` and `view` take $O(1)$ expected time, averaged over the calls.
- `open_panels` takes $O(p)$ in the worst case, because a Python dict can keep empty slots for closed panels. `pending_requests` takes $O(p + k \log k)$ because it also sorts. Both are constant for three panels.
- The state takes $O(p)$ space however many requests were sent. `run_events` also stores its snapshots, which take $O(nk)$ space, and its time is $O(np)$ in the worst case.
- `place_panel` takes $O(1)$ time and space.

**Front-end code:** This page has not been opened in a real browser, so its look is unchecked. I ran its script in Node against a small stand-in for the DOM, and 19 checks passed. They cover loading, late answers, failures, malformed data, retry, closing, focus calls and the placement arithmetic. Open the page once and compare it with your own sketch before you rely on the styling.

```html
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Numbered popovers</title>
<style>
  * { box-sizing: border-box; }
  body { margin: 0; font: 16px/1.4 system-ui, sans-serif; color: #1a1a1a; }
  .buttons { display: flex; justify-content: center; gap: 24px; padding: 48px 16px; }
  .numbered {
    width: 48px; height: 48px; border: 1px solid #888; border-radius: 50%;
    background: #fff; font: inherit; font-weight: 600; cursor: pointer;
  }
  .numbered[aria-expanded="true"] { background: #1a5fb4; color: #fff; }
  .panel {
    position: fixed; width: 280px; max-width: 100vw; max-height: 100vh;
    overflow: auto; padding: 16px; background: #fff;
    border: 1px solid #bbb; border-radius: 8px;
    box-shadow: 0 4px 16px rgb(0 0 0 / 20%);
  }
  .panel[hidden] { display: none; }
  .panel header { display: flex; justify-content: space-between; align-items: center; }
  .panel h2 { margin: 0; font-size: 18px; }
  .error { color: #a40000; }
</style>
</head>
<body>
<main class="buttons">
  <button type="button" class="numbered" data-panel="1">1</button>
  <button type="button" class="numbered" data-panel="2">2</button>
  <button type="button" class="numbered" data-panel="3">3</button>
</main>

<section class="panel" id="panel" role="dialog" aria-labelledby="panel-title" hidden>
  <header>
    <h2 id="panel-title"></h2>
    <button type="button" id="close" aria-label="Close panel">&times;</button>
  </header>
  <div id="panel-body" aria-live="polite"></div>
</section>

<script>
const GAP = 8;
const buttons = [...document.querySelectorAll(".numbered")];
const panel = document.getElementById("panel");
const title = document.getElementById("panel-title");
const body = document.getElementById("panel-body");
const closeButton = document.getElementById("close");

// null, or the current opening:
// { id, button, controller, status, data, error }
let active = null;

async function fetchPanel(id, signal) {
  const response = await fetch(`/api/panels/${id}`, { signal });
  // fetch resolves on 404 and 500, so the status needs its own check.
  if (!response.ok) throw new Error(`Request failed (${response.status})`);
  const raw = await response.json();
  // A wrong shape throws here and becomes the error state.
  if (!raw || typeof raw.title !== "string" || !Array.isArray(raw.items)) {
    throw new Error("Unexpected response");
  }
  return { title: raw.title, items: raw.items.map(String) };
}

async function load(id, button) {
  if (active) active.controller.abort();
  const session = {
    id, button, controller: new AbortController(),
    status: "loading", data: null, error: null,
  };
  active = session;
  render();
  closeButton.focus();
  try {
    const data = await fetchPanel(id, session.controller.signal);
    if (active !== session) return;   // the user has moved on
    session.status = "loaded";
    session.data = data;
  } catch (error) {
    if (active !== session) return;   // this also covers our own abort
    session.status = "failed";
    session.error = error.message;
  }
  render();
}

function closePanel(returnFocus) {
  if (!active) return;
  const { button, controller } = active;
  active = null;                      // first, so late callbacks see it
  controller.abort();
  render();
  if (returnFocus) button.focus();
}

function element(tag, text, className) {
  const node = document.createElement(tag);
  node.textContent = text;            // text only, never HTML
  if (className) node.className = className;
  return node;
}

function render() {
  for (const button of buttons) {
    const open = active !== null && active.button === button;
    button.setAttribute("aria-expanded", String(open));
    button.setAttribute("aria-controls", "panel");
  }
  panel.hidden = active === null;
  if (!active) return;

  title.textContent = active.data ? active.data.title : `Panel ${active.id}`;
  if (active.status === "loading") {
    body.replaceChildren(element("p", "Loading..."));
  } else if (active.status === "failed") {
    const retry = element("button", "Retry");
    retry.type = "button";
    const { id, button } = active;
    retry.addEventListener("click", () => load(id, button));
    body.replaceChildren(element("p", active.error, "error"), retry);
  } else {
    const list = document.createElement("ul");
    list.append(...active.data.items.map((item) => element("li", item)));
    body.replaceChildren(list);
  }
  position();                         // the new content may change the height
}

function position() {
  if (!active) return;
  const b = active.button.getBoundingClientRect();
  const w = panel.offsetWidth, h = panel.offsetHeight;
  const viewW = document.documentElement.clientWidth;
  const viewH = document.documentElement.clientHeight;
  const left = Math.max(0, Math.min(b.left + (b.width - w) / 2, viewW - w));
  const roomBelow = viewH - b.bottom - GAP;
  const roomAbove = b.top - GAP;
  const below = roomBelow >= h || (roomAbove < h && roomBelow >= roomAbove);
  const wanted = below ? b.bottom + GAP : b.top - GAP - h;
  const top = Math.max(0, Math.min(wanted, viewH - h));
  panel.style.left = `${left}px`;
  panel.style.top = `${top}px`;
}

for (const button of buttons) {
  button.addEventListener("click", () => {
    if (active && active.button === button) closePanel(true);
    else load(Number(button.dataset.panel), button);
  });
}
closeButton.addEventListener("click", () => closePanel(true));
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") closePanel(true);
});
document.addEventListener("click", (event) => {
  // composedPath is fixed when the click starts. panel.contains(target) would
  // fail for Retry, because render has already removed that button.
  const path = event.composedPath();
  if (!path.includes(panel) && !buttons.some((b) => path.includes(b))) {
    closePanel(false);
  }
});
window.addEventListener("resize", position);
window.addEventListener("scroll", position, { passive: true });
</script>
</body>
</html>
```

The page uses one panel element and fills it for the active button, because only one panel can be open. The colors, sizes and round buttons are my placeholders, since the reference picture was not available.

**Variants:**

- **Several open panels:** Replace the single `active` value with a map from panel id to session, and give each panel its own element. The staleness check becomes `sessions.get(id) !== session`. The Python model does this with `allow_multiple=True`. Escape closes the last panel in opening order.
- **Reused data:** Save the data on success, and show it at once on the next opening. Save only successes, so a failure is asked again. An answer that arrives after its panel closed is dropped and not saved, which keeps the rule simple at the cost of one more request. The Python model does this with `reuse_loaded=True`.

**Follow-ups:**

1. **Late answer:** The page shows panel 2. Its opening replaced the live request, so the answer for 1 fails the identity check and changes nothing. Example 2 tests this order.
2. **Cancel or ignore:** I do both. `AbortController` stops work that nobody needs, but it cannot undo an answer whose callback is already waiting to run. The identity check protects the page, and the abort saves network traffic. An abort also rejects the promise, and the same check keeps it from showing up as an error.
3. **Keyboard and screen reader:** Real `button` elements give focus, Enter and Space for free. `aria-expanded` reports which button is open, and the panel has a dialog role with a title. Focus moves into the panel on opening and returns to its button on close. An outside click does not pull the focus back. The body is a polite live region, so changes in status can be announced.
4. **Scroll and resize:** The panel has a fixed position, so its place depends on the viewport. The page calls `position` again on both events. It also calls it after each render, because loaded data changes the height. If a scroll container other than the window holds the buttons, I listen in the capture phase.
5. **Untrusted text:** I write server text with `textContent`, which never parses it as HTML. I would not use `innerHTML` for it. A content security policy is a second layer of defense.
6. **Testing:** I put the state rules in a model without a browser and test each path there: idle, loading, loaded, failed, closed and switched. The test controls the order of the answers. A few browser tests then cover focus, Escape, outside clicks and placement at the edges.
7. **More buttons and old data:** For 50 buttons I would use one click listener on their container and keep the single panel. For data that ages, I would store the load time with each saved result. The page could show the saved result at once, fetch a fresh one and replace it under the same identity check.

**Pitfalls:**

- Comparing panel numbers in place of request ids fails when the user closes and reopens the same panel.
- `fetch` does not reject on a 404 or a 500, so the code must check `response.ok`.
- A retry click removes its own button from the page. An outside-click test with `panel.contains(event.target)` then closes the panel by mistake.
- An author rule such as `display: flex` on the panel overrides the `hidden` attribute, so the `[hidden]` rule matters as soon as someone adds one.
- Measuring the panel while it is hidden gives a height of zero.
- An ancestor with a CSS transform changes what `position: fixed` refers to. The panel sits directly under `body` for this reason.
- Truth tests on data treat `0`, an empty string or `None` as not loaded. The status field avoids this.

**How to say it in the interview:**

1. "Before I write code, I want to settle three choices: whether one panel is open at a time, what loading and failure look like, and what the endpoint returns."
2. "I will build the three buttons and the panel with static content first, so the layout matches the picture early."
3. "Next I add one state value for the active panel, and one render function that draws from it."
4. "Now I add the fetch. Answers can arrive out of order, so each opening gets its own identity, and I drop any answer that is not from the current one."
5. "Then I add the four ways to close, return the focus to the button and keep the panel inside the viewport."
6. "Finally I walk through the full path by hand: idle, loading, loaded, failure, retry, close and a fast switch from 1 to 2."
