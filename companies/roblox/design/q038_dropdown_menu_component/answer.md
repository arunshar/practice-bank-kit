# q038 answer: Reusable dropdown menu component

**Summary:** Build a small set of compound React components over one state machine. The parent may own the open state, or the root may own it. Focus moves through the items with a roving `tabindex`. The menu renders in a portal, and a pure function computes its position with flip and shift steps. Styling stays outside the behavior layer.

**Source:** a reported Roblox interview (Jun 2026). The design below is original and goes beyond the report's unverified solution.

## **Clarify:**

Ask these questions first, and state a default for each one so that the round keeps moving.

| Question | Default taken here |
|---|---|
| Is this a menu of actions or a form value picker? | It is a menu of actions. A picker is a separate Select that uses listbox semantics. |
| Does a selection persist? | Plain items fire once. Radio and checkbox items persist. |
| Are submenus or search needed? | Neither is in version 1, but the design leaves room for submenus. |
| Who uses it? | Many product teams use it, so the API is hard to change later. |
| Which platforms matter? | Evergreen desktop and mobile browsers matter, and so does server rendering. |
| Does the design system own the styling? | Yes. Behavior ships unstyled, and a themed wrapper sits on top. |

**Requirements:** The menu opens, closes and selects by mouse, touch and keyboard. It meets the ARIA menu button pattern. It stays inside the viewport and is never clipped by a parent.

**Out of scope:** Text inputs inside the menu are excluded, because typing conflicts with menu keyboard rules.

## **Scale:**

This is a client component, so scale means nodes, listeners, renders and bytes. The inputs below are assumptions for the interview.

- **DOM nodes:** Suppose a table has 1,000 rows, and each row has a menu of 10 items. Eager rendering creates 1,000 x 10 = 10,000 item nodes. Mounting the menu only while it is open leaves 1,000 triggers and at most 10 items.
- **Global listeners:** Outside press, scroll and resize need 3 listeners. If every instance registers them at mount, the page has 1,000 x 3 = 3,000. If only the open menu registers them, the page has 3.
- **Renders:** An arrow key changes the `tabindex` of 2 items, the old one and the new one. Rendering all 50 items on each key does 50 / 2 = 25 times the necessary work. This is still cheap at 50 items, so memoize only after measuring.
- **Frame budget:** At 60 Hz a frame lasts 1000 / 60 = 16.7 ms. A scroll can fire several events per frame, so position updates run at most once per animation frame.
- **Bytes:** Assume a budget of 8 KB compressed. At 10 million uncached loads a day, that is 8 KB x 10,000,000 = 80 GB a day. Continuous integration should fail the build when the budget is exceeded.

## **API:**

Compound components fit best because callers can put icons, separators and links inside the menu without new props on the root.

```tsx
type Placement =
  | 'bottom-start' | 'bottom-end' | 'top-start' | 'top-end';

type CloseReason =
  | 'trigger' | 'outside' | 'escape' | 'tab' | 'select';

interface DropdownProps {
  open?: boolean;                 // controlled when defined
  defaultOpen?: boolean;          // initial value when uncontrolled
  onOpenChange?: (open: boolean, info: { reason: CloseReason | 'keyboard' }) => void;
  placement?: Placement;          // a preference, default 'bottom-start'
  closeOnSelect?: boolean;        // default true, an item may override it
  disabled?: boolean;
  children: React.ReactNode;
}

interface DropdownMenuProps {
  container?: HTMLElement | null; // portal target, default document.body
  children: React.ReactNode;
}

interface DropdownItemProps {
  onSelect?: (event: { preventDefault(): void }) => void;
  disabled?: boolean;
  closeOnSelect?: boolean;
  textValue?: string;             // typeahead label when children are not text
  children: React.ReactNode;
}

// Items whose choice persists
<DropdownRadioGroup value={sort} onValueChange={setSort}>
  <DropdownRadioItem value="new">Newest</DropdownRadioItem>
  <DropdownRadioItem value="top">Top rated</DropdownRadioItem>
</DropdownRadioGroup>
<DropdownCheckboxItem checked={mute} onCheckedChange={setMute}>
  Mute
</DropdownCheckboxItem>
```

**Contract rules:**

- `onOpenChange` is a request. In controlled use the menu stays as it is until the parent passes a new `open` value. A parent can therefore refuse to close.
- The extra `info` argument is compatible with `onOpenChange={setOpen}`, because a React state setter ignores a second argument.
- `onSelect` fires for mouse, touch and keyboard alike. Calling `preventDefault()` keeps the menu open for that one selection.
- A disabled item never calls `onSelect`.
- The component warns in development when a caller switches between controlled and uncontrolled use.
- The trigger renders a real `<button type="button">`. An `asChild` option can merge the behavior into the caller's own button, and that button must forward its ref and props.

One hook gives both modes:

```tsx
function useControllable<T>(
  value: T | undefined,
  initial: T,
  onChange?: (next: T, info?: unknown) => void,
) {
  const [inner, setInner] = useState(initial);
  const controlled = value !== undefined;
  const current = controlled ? value : inner;
  const request = (next: T, info?: unknown) => {
    if (Object.is(next, current)) return;
    if (!controlled) setInner(next);
    onChange?.(next, info);
  };
  return [current, request] as const;
}
```

## **Data model:**

| State | Owner | Notes |
|---|---|---|
| `open` | parent or root | It passes through `useControllable`. |
| `activeId` | root | This is the id of the focused item, or null. |
| `selected value` | parent or radio group | It is separate from `activeId`. Focus is not selection. |
| `items` | registry in a ref | Each entry holds id, element, disabled flag and label. |
| `coords`, `resolvedPlacement` | menu | They come from measurement and are never set by callers. |
| `typeahead` | ref | It holds a short text buffer and the time of the last key. |

The report's solution stores an active index. I store an id because items can appear or disappear while the menu is open, and an index would then point at the wrong item.

Items register on mount. Mount order can differ from visual order after a conditional render, so the registry sorts by DOM position before it is used. If the active item disappears, focus moves to the nearest enabled item.

Pure functions hold the navigation rules, so they need no DOM to test:

```js
function nextEnabled(items, activeId, step) {
  const n = items.length;
  const at = items.findIndex((it) => it.id === activeId);
  const start = at === -1 ? (step > 0 ? -1 : n) : at;
  for (let k = 1; k <= n; k++) {
    const i = (((start + step * k) % n) + n) % n;
    if (!items[i].disabled) return items[i].id;
  }
  return null; // empty, or every item is disabled
}
```

Each call takes O(n) time and O(1) space. ArrowDown uses `step = 1`, and ArrowUp uses `step = -1`. Home calls it with a null id and step 1. End calls it with a null id and step -1.

## **Architecture:**

```text
 <Dropdown>  root: open state, activeId, item registry, ids (useId)
    |  context
    +-- <DropdownTrigger>  real button, ARIA, opens on click and arrow keys
    |
    +-- <DropdownMenu>  mounted only while open
           |  portal to document.body or to `container`
           +-- dismiss layer   outside press, Escape, layer stack
           +-- focus manager   move in, roving tabindex, restore
           +-- position engine measure -> flip -> shift -> limit height
           +-- <DropdownItem>, radio, checkbox, group, separator
```

**State transitions:**

```text
            click, Enter, Space, ArrowDown -> focus first enabled item
 CLOSED  ------------------------------------------------------------>  OPEN
            ArrowUp                        -> focus last enabled item

            Escape, select, trigger click  -> focus returns to the trigger
 OPEN    ------------------------------------------------------------>  CLOSED
            outside press                  -> focus follows the press
            Tab                            -> focus leaves in page order
```

**Sequence on open:**

1. The trigger requests `open = true`.
2. The menu mounts in the portal with `visibility: hidden`.
3. A layout effect measures the trigger and the menu, and then it writes the coordinates before paint. The user never sees the menu jump.
4. The menu becomes visible, and focus moves to the first enabled item with `preventScroll: true`. This order matters because a hidden element cannot take focus.
5. The listeners for outside press, scroll and resize start. They stop when the menu closes.

## **Deep dives:**

### 1. Keyboard and focus

| Key | On the trigger | In the menu |
|---|---|---|
| Enter, Space | opens on the first enabled item | activates the item |
| ArrowDown | opens on the first enabled item | moves to the next enabled item and wraps |
| ArrowUp | opens on the last enabled item | moves to the previous enabled item and wraps |
| Home, End | no effect | moves to the first or last enabled item |
| Printable key | no effect | moves to the next item whose label starts with the typed text |
| Escape | no effect | closes and focuses the trigger |
| Tab, Shift+Tab | normal | closes, and focus leaves relative to the trigger |

- **Roving tabindex:** The active item has `tabindex="0"`, the others have `-1`, and DOM focus really moves. The other choice is `aria-activedescendant`, which keeps focus on the container. That choice suits a combobox, where focus must stay in a text field.
- **All items disabled:** `nextEnabled` returns null. The menu container has `tabindex="-1"` and takes focus itself, so Escape still works.
- **Tab with a portal:** The menu sits at the end of the body, so a plain Tab would jump to the end of the page. On keydown, the code focuses the trigger and does not cancel the event. The browser then moves from the trigger to its natural neighbor.
- **Key repeat:** A held Enter can select an item, return focus to the trigger and then open the menu again. For Enter and Space, the keydown handlers on the trigger and the items call `preventDefault()` when `event.repeat` is true. An early return is not enough, because a native button turns each repeated Enter into a new click.
- **Focus restore:** After Escape or a selection, focus returns to the trigger only if nothing else has taken it. For example, an Edit action may open a dialog that focuses its own field.

### 2. ARIA

- The trigger has `aria-haspopup="menu"` and `aria-expanded`. It has `aria-controls` only while the menu exists, so the id never points at a missing node.
- The menu has `role="menu"` and takes its name from the trigger through `aria-labelledby`.
- Actions have `role="menuitem"`. Lasting choices have `role="menuitemradio"` or `role="menuitemcheckbox"` with `aria-checked`. `aria-selected` belongs to listbox options and is wrong here.
- Disabled items have `aria-disabled="true"`, and the handler blocks activation. The attribute alone blocks nothing.
- Skipping disabled items follows the report. The ARIA authoring guidance allows focus on disabled menu items, because a screen reader user can then learn that Delete exists. I would offer this as an option and test it with users.
- A site navigation list should stay a list of links with a disclosure button. `role="menu"` promises application-style keys, and it hides the link semantics.

### 3. Outside press and layers

- Listen for `pointerdown` on the document in the capture phase. A child that stops propagation then cannot hide the event.
- Treat the press as inside when `event.composedPath()` contains the menu or the trigger. The trigger check prevents a known bug, where the press closes the menu and the following click opens it again.
- On touch, a press may be the start of a scroll. For `pointerType === 'touch'`, wait for the click before closing.
- Keep a stack of open layers. Escape and outside press act only on the top layer, so a menu inside a dialog closes before the dialog does.
- React events bubble through a portal along the React tree. A click on an item can therefore reach an `onClick` on the table row that contains the trigger. The menu should stop that click at its own boundary, and the documentation should say so.

### 4. Positioning

The function takes plain rectangles and returns coordinates for `position: fixed`.

```js
function place(trigger, menu, view, placement, gap = 4, pad = 8) {
  let [side, align] = placement.split('-');
  const below = view.height - pad - (trigger.bottom + gap);
  const above = trigger.top - gap - pad;
  const room = { bottom: below, top: above };
  const other = side === 'bottom' ? 'top' : 'bottom';
  if (menu.height > room[side] && room[other] > room[side]) side = other;

  const maxHeight = Math.max(0, room[side]);
  const height = Math.min(menu.height, maxHeight);
  const top = side === 'bottom' ? trigger.bottom + gap : trigger.top - gap - height;

  const leftFor = { start: trigger.left, end: trigger.right - menu.width };
  const fits = (x) => x >= pad && x + menu.width <= view.width - pad;
  const flipped = align === 'start' ? 'end' : 'start';
  if (!fits(leftFor[align]) && fits(leftFor[flipped])) align = flipped;
  const maxLeft = Math.max(pad, view.width - pad - menu.width);
  const left = Math.min(Math.max(leftFor[align], pad), maxLeft);
  return { top, left, maxHeight, placement: `${side}-${align}` };
}
```

**Worked example:** The viewport is 1280 x 800. The trigger spans left 1180 to right 1260 and top 760 to bottom 792. The menu is 200 x 240, and the request is `bottom-start`.

1. The room below is 800 - 8 - (792 + 4) = -4, so the menu does not fit.
2. The room above is 760 - 4 - 8 = 748, so the side flips to top. The top is 760 - 4 - 240 = 516.
3. Start alignment ends at 1180 + 200 = 1380, which is past 1272. End alignment starts at 1260 - 200 = 1060 and fits.
4. The result is top 516, left 1060 and placement `top-end`.

- **Updates:** Recompute on resize and on scroll, once per animation frame. Scroll events do not bubble, so the listener needs `capture: true` to see nested scroll areas. A `ResizeObserver` covers changes in menu size.
- **Transformed container:** `place` returns viewport coordinates. If `container` or one of its ancestors has a transform, `position: fixed` is measured from that element. Subtract the origin of that element, or pass a container without a transform. A dialog that is centered with a transform is the usual case.
- **Trigger scrolled away:** Close the menu or hide it when the trigger leaves its scroll area.
- **Portal reasons:** A portal escapes `overflow: hidden`, stacking contexts, and transformed ancestors that change how `position: fixed` works.
- **Portal costs:** React context still reaches the menu, but inherited CSS does not. The theme class or variables must also exist on the portal container.

### 5. Testing

| Layer | What it proves | Tool type |
|---|---|---|
| Unit | `nextEnabled` handles wrap, all disabled and empty lists. `place` handles flip, shift and tiny viewports. | plain test runner |
| Component | Open, close, Escape, outside press, skipped items, `onSelect` and `onOpenChange` counts and reasons, both modes | simulated DOM with user-level events |
| Browser | Real focus order, Tab, clipping, flip at each edge, touch scroll, zoom | real browsers |
| Accessibility | Roles, names and attributes through axe | component and browser runs |
| Visual | Themes, long labels, right-to-left | screenshot comparison |
| Manual | Speech output with common screen readers | a release checklist |

A simulated DOM such as jsdom reports zero for every rectangle, so it cannot test positioning. Tools such as axe catch only part of the accessibility problems. The keyboard tests and the manual pass are still required.

These cases are worth naming aloud:

- A controlled parent that refuses to close leaves the menu open, with exactly one `onOpenChange(false)` call.
- A click on the trigger while the menu is open closes it once and does not reopen it.
- A click on a disabled item neither calls `onSelect` nor closes the menu.
- Unmounting an open menu removes every global listener.
- Server output and the first client render have matching ids.

## **Trade-offs:**

| Decision | Choice | Cost and when I would change it |
|---|---|---|
| Compound parts or an `items` array | compound parts | An array is easier to validate and virtualize. I would add it as a thin wrapper for simple menus. |
| Roving focus or `aria-activedescendant` | roving focus | It needs real DOM nodes. A searchable list needs the other choice. |
| Portal or inline | portal | Inline rendering keeps CSS inheritance and tab order. It suits pages with no clipping. |
| Own position code or a library | library in production | The function above shows the idea. A tested library covers more edge cases, such as nested scroll areas. |
| JavaScript or native popover and CSS anchor positioning | JavaScript with a clean seam | Native features remove code. I would switch when the supported browser list allows it. |
| Non-modal or modal | non-modal | Modal blocks stray clicks but also blocks page scrolling. |
| Unmount or hide when closed | unmount | Exit animations need a short delay before the unmount. |

**Build or adopt:** Real teams should start from a mature headless library and wrap it in their own API. The wrapper keeps the library replaceable. In the interview, explain the internals anyway, because the round tests them.

## **Failure modes and monitoring:**

| Failure | Effect | Defense |
|---|---|---|
| Two layers both handle Escape | The dialog closes with the menu | Use the layer stack and a nested test. |
| Body portal under a native modal dialog | The menu is inert or hidden | Pass the dialog as `container`. |
| Press lands inside an iframe | The document never sees it | Also close when the window loses focus to the frame. |
| `onSelect` throws | The menu may stay open | Request the close in a `finally` block and let the error surface. |
| Double selection | An action runs twice | Accept one activation per open cycle when the menu closes on select. The server still needs idempotent actions. |
| Items change while open | Focus is lost to the body | Move focus to the nearest enabled item. |
| Listener leak | Pages slow down over time | Test that listener counts return to the baseline. |

**Monitoring:** Track component errors by version, interaction latency for opening (p75 and p95), and bundle size on every change. Track how many teams use each version. Sample the closing reasons as well. A high share of quick `outside` closes can point to accidental opens. Do not log item labels, since they can hold user content.

**Rollout:** Release behind a flag to one product area, compare error rate and latency, and then widen. Keep the older version available for rollback.

## **Follow-ups:**

1. **Submenus:** Each submenu is another layer with a parent link. ArrowRight opens it, and ArrowLeft closes it and returns to the parent item. Selecting a leaf closes the whole chain. Pointer users need a tolerance triangle, so that a diagonal move toward the submenu does not close it.
2. **Value picker or multiple selection:** Build a Select with `role="listbox"`, options with `aria-selected`, and a hidden input for forms. It reuses the dismiss layer, the position engine and the navigation functions. Inside a menu, checkbox items with `closeOnSelect={false}` handle a few toggles.
3. **Thousands of items or server data:** Menus are a poor fit there, so use a combobox with search. Virtualize the rows and set `aria-setsize` and `aria-posinset`. For loading, show a status row, cancel stale requests and keep focus stable when results arrive.
4. **Inside a modal dialog:** Render into the dialog through `container`, and correct the coordinates if the dialog has a transform. The dialog's focus trap must accept the menu, and Escape must close only the menu.
5. **Phone and right-to-left:** Use touch targets of about 44 px and consider a bottom sheet on small screens. Follow the visual viewport while the user zooms. In right-to-left text, `start` means the right edge, and the submenu arrows swap.
6. **Breaking change:** Use semantic versions, a deprecation warning, a codemod and a dated removal plan. Run both versions side by side while usage data shows who is left.
7. **Build or adopt:** Compare accessibility coverage, size, styling freedom, maintenance and license. Adopt by default, and build only for a measured gap.
8. **No framework allowed:** Write a `createDropdown(trigger, items, options)` function that returns `open`, `close` and `destroy`. `nextEnabled`, `place` and the ARIA rules stay the same. The function builds the nodes with `document.createElement`, appends the menu to the body, and removes its listeners in `close` and `destroy`.

## **What a strong answer shows at each level:**

- **Mid level:** The candidate gives a clean API, both state modes, outside click, Escape and arrow keys. The main ARIA attributes are right. Tests cover the basic flows.
- **Senior level:** The report calls this the senior developer round, so aim for this level. The candidate also separates focus from selection, restores focus correctly, explains the trigger race, and handles flip and shift. The candidate raises portal costs without a prompt and knows what jsdom cannot test.
- **Staff level:** The candidate also treats the component as a platform. The answer covers layers, dialogs, versioning, migration, adoption data and build or adopt. It also names the native browser path and says when to move to it.

**Likely traps:** Candidates often call every dropdown a listbox, use an index as identity, or forget that `aria-disabled` blocks nothing. Many also test positioning only in a simulated DOM.

**Timing for a 60 minute round:** Spend 5 minutes on questions, 12 on the API, 10 on state and architecture, 20 on keyboard, focus and positioning, 8 on tests and 5 on trade-offs.
