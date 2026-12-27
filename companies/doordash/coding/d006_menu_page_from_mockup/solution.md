# d006 solution: menu page from a mockup and an API

The source gives no mockup and no data shape, so this answer follows the practice version in question.md. The only source examples are the price formats `$12.99` and `$1,234.56`, and both are consistent with the code.

**Clarifying questions:**

1. What does the API return, and can I log one response before I plan the components?
2. Do two pressed filters mean "has both" or "has either"? Can a category behave differently? I assume "has both" unless the category says otherwise.

   Does the API send prices in cents or in dollars? I assume cents.
3. Which condition hides a category? I assume that it has no match or is outside its hours.
4. How many items show before "See more", and does the section stay expanded when a filter changes? I assume 3 items, and it stays expanded.
5. Must the CSS match to the pixel, and at which widths? I ask for spacing, font sizes and colors if the picture does not label them.
6. Does the picture show loading, empty and error states? If it does not, I add plain ones.

**Brute force:** For each category, scan the full item list and keep the matching items. With $c$ categories, $n$ items and $f$ pressed filters, this takes about $O(c \cdot n \cdot f)$ time when each tag check is constant time. It is correct, and it is acceptable for a small menu. The random test uses it as the reference.

**Optimal approach:** Store only the facts that cannot be computed: the menu, the pressed tags, the expanded category ids and the request status. Compute the sections from those facts on every render. The key insight is that filters, hidden categories and "See more" are three steps of one calculation, so they cannot disagree with each other.

1. Make an empty list for each open category, in API order.
2. Scan the items once. Add an item to its category's list if it passes that category's filter rule.
3. Walk through the categories in order. Skip the ones with an empty list.
4. If a list is longer than the limit, cut it unless the category is expanded, and choose the button text.

Step 4 must follow step 2. If the code cuts the list before it filters, a match beyond the limit disappears and the hidden count is wrong.

**Why it is optimal:** Suppose that an algorithm never reads one item. That item could belong to a section that is longer than the limit, or to a category that is closed. The two cases give different hidden counts, and the algorithm cannot tell them apart. So any correct method that starts from the raw list reads all $n$ items in the worst case. The single scan matches that bound when each item and the filter bar have a small, fixed number of tags.

**Complexity:** Let $T$ be the total number of tags on all items. One build takes $O(c + n(1 + f) + T)$ time and $O(c + n)$ extra space. `grid_columns` takes $O(1)$ arithmetic operations. `parse_menu` takes $O(c + n + T)$ expected time, because it uses hash tables. `field_labels` and `filter_by_field` read each record and each value of the chosen field once.

**Variants:**

- **Filter buttons:** `filter_tags` builds the labels from the data, so a new tag needs no code change.
- **Filter by a response field:** `field_labels` and `filter_by_field` take the field name as an argument. They treat a single string and a list of strings the same way. This avoids a test for part of a string, where "start" would match "starter".
- **A category with its own filter behavior:** Put the rule in the data as `filter_mode`, and keep it in one small function. "All" is a subset test, "any" is an overlap test and "ignore" is always true. No pressed filter must be handled first, because an overlap with an empty set is false.
- **Conditional categories:** `is_open` holds the time rule in one place. The window includes its start and excludes its end. When the start is after the end, the minute must be after the start or before the end.
- **See more and see less:** The state is a set of expanded ids, not one flag for the page. Each section then opens on its own.
- **Exact CSS:** Start from the CSS file if one is given. Match the layout first, then spacing, then type, then color. In a flex row, give the image a fixed size with `flex-shrink: 0` and `object-fit: cover`, so it keeps its aspect ratio. Compare at the width of the mockup.
- **Full-stack E4 version:** It is the same page with the grid, the fetch states and the currency text. `MenuPage`, `grid_columns` and `format_price` cover those rules.
- **Responsive card grid:** $k$ cards need $k \cdot w + (k - 1) \cdot g$ pixels, where $w$ is the card width and $g$ is the gap. Solving for $k$ gives $\lfloor (W + g) / (w + g) \rfloor$ for a container of width $W$, with a minimum of 1. CSS does this calculation itself with `repeat(auto-fill, minmax(...))`, so the page needs no resize code.

**Front-end code:** I ran `menu.ts` with Node, which strips the types without checking them. It gave the same sections and price texts as `solution.py` on 2,000 random menus. I have not type-checked it, and I have not run the React component or the CSS. The path `/api/menu` is a placeholder.

```ts
// menu.ts (run in Node, not type-checked)
export type FilterMode = "all" | "any" | "ignore";

export interface Category {
  id: string;
  name: string;
  hours?: [number, number] | null;
  filter_mode?: FilterMode | null;
}

export interface MenuItem {
  id: string;
  category_id: string;
  name: string;
  price_cents: number;
  tags?: string[];
  image_url?: string;
}

export interface MenuResponse {
  categories: Category[];
  items: MenuItem[];
}

export interface Section {
  category: Category;
  visible: MenuItem[];
  hidden: number;
  control: "See more" | "See less" | null;
}

// A shallow check. It narrows unknown to the response type without using any.
export function isMenuResponse(data: unknown): data is MenuResponse {
  if (typeof data !== "object" || data === null) return false;
  const { categories, items } = data as Record<string, unknown>;
  return Array.isArray(categories) && Array.isArray(items);
}

const money = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });

export const formatPrice = (cents: number): string => money.format(cents / 100);

function isOpen(hours: Category["hours"], now: number): boolean {
  if (!hours) return true;
  const [start, end] = hours;
  return start <= end ? start <= now && now < end : now >= start || now < end;
}

function passes(mode: FilterMode, active: ReadonlySet<string>, tags: string[]): boolean {
  if (mode === "ignore" || active.size === 0) return true;
  const has = (tag: string) => tags.includes(tag);
  return mode === "any" ? [...active].some(has) : [...active].every(has);
}

export function buildSections(
  menu: MenuResponse,
  active: ReadonlySet<string>,
  expanded: ReadonlySet<string>,
  now: number,
  limit = 3,
): Section[] {
  const modes = new Map<string, FilterMode>();
  const matches = new Map<string, MenuItem[]>();
  for (const category of menu.categories) {
    modes.set(category.id, category.filter_mode ?? "all");
    if (isOpen(category.hours, now)) matches.set(category.id, []);
  }
  for (const item of menu.items) {
    const mode = modes.get(item.category_id) ?? "all";
    if (passes(mode, active, item.tags ?? [])) matches.get(item.category_id)?.push(item);
  }
  return menu.categories.flatMap((category): Section[] => {
    const found = matches.get(category.id) ?? [];
    if (found.length === 0) return [];
    const long = found.length > limit;
    const open = expanded.has(category.id);
    return [{
      category,
      visible: long && !open ? found.slice(0, limit) : found,
      hidden: long && !open ? found.length - limit : 0,
      control: long ? (open ? "See less" : "See more") : null,
    }];
  });
}
```

```tsx
// MenuPage.tsx (not run)
import { useEffect, useMemo, useState } from "react";
import { buildSections, formatPrice, isMenuResponse } from "./menu";
import type { MenuResponse, Section } from "./menu";
import "./menu.css";

const toggled = (set: ReadonlySet<string>, value: string): Set<string> => {
  const next = new Set(set); // React needs a new object to see the change.
  if (!next.delete(value)) next.add(value);
  return next;
};

const minuteOfDay = (): number => {
  const now = new Date();
  return now.getHours() * 60 + now.getMinutes();
};

interface LoadState {
  status: "loading" | "ready" | "error";
  menu: MenuResponse | null;
}

function useMenu(url: string) {
  const [state, setState] = useState<LoadState>({ status: "loading", menu: null });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setState((old) => ({ ...old, status: "loading" }));
    fetch(url, { signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json();
      })
      .then((data: unknown) => {
        if (!isMenuResponse(data)) throw new Error("unexpected response shape");
        if (!controller.signal.aborted) setState({ status: "ready", menu: data });
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setState((old) => ({ ...old, status: "error" }));
        }
      });
    return () => controller.abort(); // An old request cannot change the page.
  }, [url, attempt]);

  return { ...state, retry: () => setAttempt((n) => n + 1) };
}

interface MenuSectionProps {
  section: Section;
  onToggle: (categoryId: string) => void;
}

function MenuSection({ section, onToggle }: MenuSectionProps) {
  const { category, visible, hidden, control } = section;
  const listId = `items-${category.id}`;
  return (
    <section aria-labelledby={`title-${category.id}`}>
      <h2 id={`title-${category.id}`}>{category.name}</h2>
      <ul className="grid" id={listId}>
        {visible.map((item) => (
          <li className="card" key={item.id}>
            {item.image_url && <img src={item.image_url} alt="" />}
            <div className="details">
              <h3>{item.name}</h3>
              <p>{category.name}</p>
            </div>
            <p className="price">{formatPrice(item.price_cents)}</p>
          </li>
        ))}
      </ul>
      {control && (
        <button
          type="button"
          aria-expanded={hidden === 0}
          aria-controls={listId}
          onClick={() => onToggle(category.id)}
        >
          {control}
        </button>
      )}
    </section>
  );
}

export default function MenuPage() {
  const { status, menu, retry } = useMenu("/api/menu");
  const [active, setActive] = useState<ReadonlySet<string>>(new Set<string>());
  const [expanded, setExpanded] = useState<ReadonlySet<string>>(new Set<string>());
  const now = minuteOfDay(); // Read again on each render. A timer is an extra.

  const tags = useMemo(
    () => (menu ? [...new Set(menu.items.flatMap((item) => item.tags ?? []))] : []),
    [menu]
  );
  const sections = useMemo(
    () => (menu ? buildSections(menu, active, expanded, now) : []),
    [menu, active, expanded, now]
  );

  return (
    <main>
      <h1>Menu</h1>
      <div className="filters" role="group" aria-label="Filter items">
        {tags.map((tag) => (
          <button
            type="button"
            key={tag}
            aria-pressed={active.has(tag)}
            onClick={() => setActive((old) => toggled(old, tag))}
          >
            {tag}
          </button>
        ))}
      </div>
      <p role="status">
        {status === "loading" && "Loading menu"}
        {status === "ready" && sections.length === 0 && "No items match"}
      </p>
      {status === "error" && (
        <p role="alert">
          The menu did not load.{" "}
          <button type="button" onClick={retry}>Try again</button>
        </p>
      )}
      {sections.map((section) => (
        <MenuSection
          key={section.category.id}
          section={section}
          onToggle={(id) => setExpanded((old) => toggled(old, id))}
        />
      ))}
    </main>
  );
}
```

```css
/* menu.css (not run). Replace the values with those of the mockup. */
:root { --gap: 32px; --card: 200px; }
* { box-sizing: border-box; }
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(var(--card), 100%), 1fr));
  gap: var(--gap);
  margin: 0;
  padding: 0;
  list-style: none;
}
.card {
  display: flex;
  align-items: center;
  gap: 12px;
  border: 1px solid #ddd;
  border-radius: 8px;
  padding: 16px;
}
.card img { width: 72px; height: 72px; object-fit: cover; flex-shrink: 0; }
.details { min-width: 0; }
.price { margin-left: auto; white-space: nowrap; }
.filters { display: flex; flex-wrap: wrap; gap: 8px; }
.filters button[aria-pressed="true"] { background: #222; color: #fff; }
```

The React version is shorter than the Python model in two places. It does not check the payload fields, and it does not drop pressed tags after a reload. Say this aloud, and add both if the interviewer cares about reloads.

**Follow-ups:**

1. **Improve the code:** Name concrete changes and their order. First, validate every field of the response with a schema, because the type guard is shallow. Second, drop pressed tags and expanded ids that a reload removed. Third, move the fetch into a shared data hook with caching and retry. Fourth, split the filter bar, section and card into files with their own tests. Then cover accessibility and large lists.
2. **Old response arrives last:** Only the newest request may change the page. The Python model gives each request a number and ignores every other number. The React code aborts the old request when the effect is cleaned up, and it checks the abort flag before it sets state.
3. **Accessibility:** Use real buttons, so the keyboard works without extra code. Mark a pressed filter with `aria-pressed` and the collapse control with `aria-expanded`. Announce loading and empty results in a status region. Color must not be the only sign that a filter is on. "See more" repeats in each section, so give each button a longer accessible name that includes the category.
4. **5,000 items:** Measure first. The single scan is likely to be cheap next to drawing thousands of cards. The collapse limit already keeps most cards out of the page. For an expanded section, draw only the rows near the screen, load images lazily, and ask the API for pages of results. If filters move to the server, the counts must come from the server too.
5. **Testing:** Test the section logic as a plain function, as this folder does. Then test the page through what the user sees: click a filter by its label and check the visible names. Fake the network for the slow, failed and out-of-order cases. Use a screenshot comparison for the exact CSS.
6. **Refresh and shared links:** Keep the pressed filters in the query string and read them on the first render. Ignore tags that the menu does not have. The expanded state can stay local, because few people need to share it.
7. **`console.log` prints `undefined`:** Log the raw response inside the `then` step, before any field access. A common cause is reading data before the request resolves, or reading state right after setting it. Another cause is a field name or nesting level that differs from the type. A type does not check data at run time.

**Pitfalls:**

- Storing the filtered list as separate state lets it drift from the menu and the filters.
- Cutting the list before filtering hides valid matches.
- Changing a `Set` in place does not make React draw again, because the object is the same.
- `fetch` does not reject on an HTTP error status, so the code must check `response.ok`.
- Using `any` for the response loses a graded point in this report.
- Leaving "See more" until the data and filters work is the source's advice, so build it last.
- Using the array index as a key can attach old card state to a different item after a filter change.
- Prices as decimal dollars bring rounding errors. Keep cents as integers until the text is made.
- Spending most of the 75 minutes on CSS leaves no time for the behavior. Get real data on the page first.

**Preparation from the source:**

- Spend one to two hours in HackerRank's React playground, and learn how its console and shortcuts work.
- Build a small project with a list view, filter buttons, a collapsible section and a flexbox row. Learn the starting code by heart.
- Build the card grid once, with fetch on load and with loading, error and success states.
- Practice writing types for a JSON shape in under 2 minutes.
- Prepare a `formatPrice(n: number): string` helper in advance.
- Before the second round, reread your phone screen code. Prepare a component skeleton with `useState`, `useEffect` and a `map` over the data.
- Check the image aspect ratio in each row, the price decimals and currency sign, and the space between buttons.

**How to say it in the interview:**

1. "I will log one API response first, write its types, and then name the parts of the picture: filter bar, section, card and see more button."
2. "I store the menu, the pressed filters, the expanded ids and the request status. I compute everything else from them."
3. "One function turns that state into sections. It filters, drops empty categories, and then cuts long lists."
4. "I will show real data in plain HTML first. Then I add filters, the category rule and See more, and I check each one before I go on."
5. "Now I match the CSS: the grid, then spacing, type and color. The grid sets its own column count, so it adapts to narrow screens."
6. "I finish with the loading, error and empty states, keyboard use, and what I would test next."
