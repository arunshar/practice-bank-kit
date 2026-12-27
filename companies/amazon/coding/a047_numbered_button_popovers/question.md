# a047: Three numbered buttons with data popovers

**Kind:** coding (front end) | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** untagged | **Round:** phone screen, 45 minutes | **Reported:** Aug 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Amazon interview (Aug 2026). The full question page was available. The reference image that the candidate received was not on the page, so its exact layout is unknown. The page gave no examples, no variants and no follow-ups.

## Problem

The interviewer gives you a picture of a small web page and asks you to rebuild it. Match the layout and the styling of the picture.

The page must do these things:

- It shows three buttons, numbered 1, 2 and 3.
- A click on a button opens the floating panel that belongs to that button.
- Opening a panel fetches the data for that panel and shows it inside the panel.
- The user can close every panel.

You write the page in a live code editor. The editor does not complete keywords, and you may not look anything up. You may ask clarifying questions. The source says that the main interaction and layout come first, and that knowledge of how the browser works counts for more than exact pixels.

**Browser task:** Write the page in plain HTML, CSS and JavaScript. Practice it once in an editor with completion turned off.

**Python drill:** The bank adds this part so that tests can check the logic without a browser. Write these names in `solution.py`:

- `PopoverController(panel_ids, allow_multiple, reuse_loaded)` tracks what each panel shows. Its methods are `click`, `close`, `escape`, `retry`, `resolve`, `reject`, `view`, `open_panels` and `pending_requests`.
- `run_events(events, ...)` plays a list of events on a fresh page and returns what is visible after each one.
- `place_panel(button, panel_size, viewport_size, gap)` returns the position of a panel next to its button.

A panel is idle, loading, loaded or failed. Requests get the ids 1, 2, 3 and so on in the order they start. The network may answer them in any order, and an answer may arrive after the user has moved on.

The placement rule is this one:

1. The panel is centered on its button from left to right. It moves sideways only as far as it must to stay inside the viewport.
2. The panel goes below the button, `gap` pixels away, when its full height fits there.
3. Otherwise it goes above the button, `gap` pixels away, when its full height fits there.
4. Otherwise it goes to the side with more room. It then moves up or down only as far as it must to stay inside the viewport.

## Examples

The source has no examples. All four examples below are mine. Each snapshot lists the open panels as `[panel, status, detail]`.

Example 1 opens a panel, loads it and closes it.

```text
events: ["click",1]  ["resolve",1,"A"]  ["close",1]
after each event:
  [[1,"loading",null]]
  [[1,"loaded","A"]]
  []
```

Example 2 switches panels, and the first answer arrives last.

```text
events: ["click",1]  ["click",2]  ["resolve",2,"B"]  ["resolve",1,"A"]
after each event:
  [[1,"loading",null]]
  [[2,"loading",null]]
  [[2,"loaded","B"]]
  [[2,"loaded","B"]]
```

Example 3 fails once and then loads on a second try.

```text
events: ["click",3]  ["reject",1,"timeout"]  ["retry",3]  ["resolve",2,"C"]
after each event:
  [[3,"loading",null]]
  [[3,"failed","timeout"]]
  [[3,"loading",null]]
  [[3,"loaded","C"]]
```

Example 4 places a 200 by 120 panel in a 400 by 300 viewport with a gap of 8.

```text
button (left 180, top 40, width 40, height 40)   -> left 100, top 88, below
button (left 180, top 250, width 40, height 40)  -> left 100, top 122, above
```

## Constraints

- The source states no numeric limits beyond the three buttons and the 45 minutes.
- The browser code uses no framework and no library.
- The Python drill should handle 100,000 events. This number is mine.
- Panel ids are distinct positive integers, and the default is 1, 2 and 3.
- All sizes and positions in `place_panel` are whole pixels.

## Variants

The source lists no variants. It does say to ask whether several panels may stay open. The variants below are mine.

- **Several open panels:** With `allow_multiple=True`, a click on one button leaves the other panels open. The Escape key closes the panel that opened last.
- **Reused data:** With `reuse_loaded=True`, a panel that has loaded once shows the same data at once when it opens again. The page sends no new request.

## Follow-ups

The source lists no follow-ups. These are the ones that I would expect.

1. The user clicks 1 and then 2, and the answer for 1 arrives last. What does the page show, and why?
2. Is it enough to cancel the old request?
3. How does the page work for a user who has only a keyboard or a screen reader?
4. What happens to an open panel when the user scrolls or resizes the window?
5. The panel text comes from a server. How do you keep it from running as code?
6. How would you test this page?
7. How would the design change for 50 buttons, or for data that goes out of date?

## Assumptions

- **Open panels:** At most one panel is open in the base problem. Opening one closes the other.
- **Same button:** A click on the button of an open panel closes that panel.
- **Closing:** The browser page also closes a panel through its close button, the Escape key or a click outside it.
- **Fetching:** The base problem sends a new request every time a panel opens. It keeps no data from the last opening.
- **Leaving early:** An answer for a panel that was closed or switched away is dropped, even if the same panel is open again with a newer request.
- **Loading and failure:** The panel opens at once and shows a loading message. A failed request shows an error message and a retry button.
- **Retry:** Retry works only on an open panel whose request failed. In every other case it does nothing and returns `None`.
- **Repeated answers:** Only the first answer to a request counts.
- **Empty data:** `None` is valid data, so the status decides whether a panel has loaded.
- **Order of panels:** Snapshots list panels in the order they opened. A retry does not change that order, and closing then opening a panel puts it last.
- **Bad input:** An unknown panel, a request id that was never started or a malformed event raises `ValueError`. `True` does not count as panel 1.
- **Touching rule:** A panel that exactly touches the viewport edge fits.
- **Tie rule:** When the panel fits on neither side and both sides have equal room, it goes below.
- **Half pixels:** When centering gives a half pixel, the panel goes to the lower whole number, which is to the left.
- **Large panel:** A panel that is wider or taller than the viewport starts at 0 on that axis.
- **Zero sizes:** A width or height of zero or less, or a negative gap, raises `ValueError`. A gap of zero is allowed.
- **Server data:** The source does not describe the data. The browser code assumes a JSON object with a `title` string and an `items` list, served at a path that ends in the panel number.
