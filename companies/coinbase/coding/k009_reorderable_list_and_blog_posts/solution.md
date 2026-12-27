# k009: Solution

The source gives only a short summary with no examples, so the rules here follow the Assumptions in `question.md`. The Python file models the state. The component code is at the end.

**Clarifying questions:**

- Does the user reorder with buttons, with drag and drop, or with both?
- What happens when the first item moves up? I assume that nothing changes and the button is disabled.
- Do items have stable ids, and can two labels be equal?
- What does the API return, and which fields can the user sort by?
- What is the default order, and how do ties break?
- Should I show loading, empty and error states? I assume yes.

**Brute force:** For the list, swap neighbors until the item reaches its target, and copy the array at each swap so that the state stays immutable. A move across $n$ places then costs $O(n^2)$. For the posts, repeatedly pick the next post from those that are left, which also costs $O(n^2)$.

**Optimal approach:** Keep the smallest state, and compute the rest from it.

1. The list state is one array of items. `move_item` copies it once, removes the item, and inserts it at the target. The removal comes first, so inserting at `to_index` makes that the final position. The Up and Down buttons are the same move with a target one step away, held inside the list.
2. The feed stores the raw posts and the sort choice separately. The sorted list is derived on each render, so the two can never disagree.
3. The sort needs a fixed tie-break. The code sorts by `id` first and then by the chosen field. Python's sort is stable, also with `reverse=True`, so equal posts keep ascending ids in both directions.
4. Each request gets a number. The feed accepts an answer only when it belongs to the latest request and that request is still open. A slow old answer therefore cannot overwrite a newer one.

**Why it is optimal:** A move returns a new array with $n$ entries, and writing $n$ entries takes $\Omega(n)$ time, so one copy is the best order of growth under the no-mutation rule. For sorting, any method that learns about keys only through comparisons needs $\Omega(n \log n)$ comparisons in the worst case, because it must tell $n!$ orders apart. The built-in sort meets that bound. A radix sort on fixed-length dates could avoid the bound, but it brings no visible gain at this size.

**Complexity:** Let $n$ be the number of rows. We treat text lengths as bounded.

- `move_item`, `move_up`, `move_down`, `drop_in_gap` and `button_states` take $O(n)$ time and $O(n)$ space.
- `parse_posts` and `receive` take expected $O(n)$ time and $O(n)$ space.
- `sort_posts` and `visible_posts` take $O(n \log n)$ time and $O(n)$ space.
- `next_sort`, `start_request`, `fail` and `click_header` take $O(1)$ time.

**Variants:**

- **Move to a position:** `move_item` handles it directly.
- **Drag and drop:** The user drops into a gap, and there are $n + 1$ gaps. Lifting row $i$ shifts every later gap left by one. The target is therefore `gap - 1` when `gap > i`, and `gap` in the other case. Gaps $i$ and $i + 1$ both touch the lifted row, so neither one changes the order.
- **Vue:** Hold the items in a `ref`, and put the sorted posts in a `computed`. Vue tracks array changes, so an in-place `splice` also updates the screen.
- **Angular:** Hold the items in a `signal`, and put the sorted posts in a `computed`. Render with `@for (item of items(); track item.id)`. The Angular CDK drag-and-drop module offers `moveItemInArray`, which changes the array in place, so copy a signal's array before the call.

**Follow-ups:**

1. **Row keys:** Use a stable item id. With the array index as the key, React matches rows by position after a move. Text typed into a row, its local state and its focus then stay at the old position while the label moves. A label is a poor key too, because labels can repeat.
2. **Keyboard and screen readers:** Real `<button>` elements work with a keyboard at once. Give each one a label that names the item, such as "Move ETH up". Announce the new position in an `aria-live` region. Check where the focus goes when a button becomes disabled at an end of the list. If drag and drop is the main control, keep the buttons as a second way.
3. **Saving the order:** Update the screen first, then send the ordered ids and a version number. If the save fails, reload the server order and show a message, because blindly restoring a snapshot could erase later moves. Send one save at a time so that saves cannot arrive out of order. If another user changed the list, the version check fails and the server returns a conflict.
4. **Sorting on the server:** Sort in the browser when all the posts are loaded. When the API returns pages, the browser sees only a part of the data, and sorting that part gives a wrong global order. Then send the sort field and direction to the API, use the `id` as the tie-break there as well, and go back to the first page when the sort changes.
5. **100,000 rows:** Drawing the rows is likely to cost more than the array copy, so render only the visible rows and measure before changing anything else. On the server, a position column forces many updates for one move. A rank between the two neighbors updates one row, and the ranks need an occasional rebuild when no space is left between them.
6. **Testing:** Unit test the pure functions as this folder does. Then render each component, click through the buttons, and check the row order that the user sees. Mock the API for success, an empty list, an HTTP error, malformed data and two answers that arrive in the wrong order.

**Pitfalls:**

- `splice` and `sort` change an array in place. In React that mutates state, and React can skip the render because the reference is the same.
- `fetch` does not reject on a 404 or 500 status, so check `response.ok`.
- Reversing an ascending sort also reverses the ties. The two directions then break ties differently.
- In Python a negative index silently reads from the end of the list, so the code checks positions first.
- In a drop handler, forgetting the shift after the lift puts the item one row too low.
- `date.fromisoformat` accepts more shapes than `YYYY-MM-DD` in recent Python versions, so the code checks the shape first.
- An empty list of posts needs its own message. A blank screen looks like a bug.

**How to say it in the interview:**

1. "I will confirm the controls, the response shape, the sort fields and the tie rule first."
2. "My state is one array of items for the list. For the posts it is the raw data, the sort choice and the load status."
3. "I write the move as a pure function that copies, removes and inserts, so I can test it without a screen."
4. "The sorted posts are derived from the state, and equal posts fall back to the id."
5. "I handle loading, empty and error states, and I cancel an old request so that a late answer cannot win."
6. "I finish with stable keys, labeled buttons, and tests for both ends of the list."

## Front-end code

The pure JavaScript functions below were run in Node against the examples in `question.md` and some edge cases. The React and Vue components were not run.

```js
// logic.mjs
export function moveItem(items, from, to) {
  const valid = (i) => Number.isInteger(i) && i >= 0 && i < items.length;
  if (!valid(from) || !valid(to)) throw new RangeError("bad position");
  const next = [...items];
  const [moved] = next.splice(from, 1);
  next.splice(to, 0, moved);
  return next;
}

export function dropInGap(items, from, gap) {
  return moveItem(items, from, gap > from ? gap - 1 : gap);
}

export function sortPosts(posts, field, descending) {
  const sign = descending ? -1 : 1;
  return [...posts].sort((a, b) => {
    const x = a[field].toLowerCase();
    const y = b[field].toLowerCase();
    if (x !== y) return x < y ? -sign : sign;
    return a.id - b.id; // the sign does not apply to ties
  });
}

export function nextSort(sort, clicked) {
  return sort.field === clicked
    ? { field: clicked, descending: !sort.descending }
    : { field: clicked, descending: false };
}
```

JavaScript's `toLowerCase` and Python's `casefold` differ for a few letters, such as the German sharp s. JavaScript also compares strings by UTF-16 code unit, so characters such as emoji can sort in another place than in Python. For names that people read, `Intl.Collator` gives better language order.

```jsx
// ReorderableList.jsx (not run)
import { useState } from "react";
import { moveItem } from "./logic.mjs";

export function ReorderableList({ initialItems }) {
  const [items, setItems] = useState(initialItems); // [{ id, label }]

  // Look the row up by id inside the updater, so quick clicks stay correct.
  function shift(id, step) {
    setItems((current) => {
      const from = current.findIndex((item) => item.id === id);
      const to = from + step;
      if (from < 0 || to < 0 || to >= current.length) return current;
      return moveItem(current, from, to);
    });
  }

  if (items.length === 0) return <p>No items yet.</p>;
  return (
    <ol>
      {items.map((item, index) => (
        <li key={item.id}>
          {item.label}
          <button
            type="button"
            aria-label={`Move ${item.label} up`}
            disabled={index === 0}
            onClick={() => shift(item.id, -1)}
          >
            Up
          </button>
          <button
            type="button"
            aria-label={`Move ${item.label} down`}
            disabled={index === items.length - 1}
            onClick={() => shift(item.id, 1)}
          >
            Down
          </button>
        </li>
      ))}
    </ol>
  );
}
```

```jsx
// BlogPosts.jsx (not run)
import { useEffect, useMemo, useState } from "react";
import { nextSort, sortPosts } from "./logic.mjs";

const COLUMNS = [
  ["title", "Title"],
  ["author", "Author"],
  ["published_at", "Published"],
];

export function BlogPosts({ url }) {
  const [posts, setPosts] = useState([]);
  const [status, setStatus] = useState("loading");
  const [attempt, setAttempt] = useState(0);
  const [sort, setSort] = useState({ field: "published_at", descending: true });

  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      setStatus("loading");
      try {
        const response = await fetch(url, { signal: controller.signal });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        const data = await response.json();
        if (controller.signal.aborted) return;
        // A full version also checks each field, as parse_posts does.
        if (!Array.isArray(data)) throw new Error("unexpected response");
        setPosts(data);
        setStatus("ready");
      } catch {
        if (!controller.signal.aborted) setStatus("error");
      }
    }
    load();
    return () => controller.abort(); // a new url or an unmount cancels the old load
  }, [url, attempt]);

  const visible = useMemo(
    () => sortPosts(posts, sort.field, sort.descending),
    [posts, sort],
  );

  return (
    <section>
      {status === "loading" && <p role="status">Loading posts...</p>}
      {status === "error" && (
        <p role="alert">
          The posts did not load.{" "}
          <button type="button" onClick={() => setAttempt((n) => n + 1)}>
            Try again
          </button>
        </p>
      )}
      {status === "ready" && visible.length === 0 && <p>No posts yet.</p>}
      {visible.length > 0 && (
        <table>
          <thead>
            <tr>
              {COLUMNS.map(([field, label]) => {
                const active = sort.field === field;
                const order = sort.descending ? "descending" : "ascending";
                return (
                  <th key={field} scope="col" aria-sort={active ? order : "none"}>
                    <button type="button" onClick={() => setSort((s) => nextSort(s, field))}>
                      {label}
                    </button>
                  </th>
                );
              })}
            </tr>
          </thead>
          <tbody>
            {visible.map((post) => (
              <tr key={post.id}>
                <td>{post.title}</td>
                <td>{post.author}</td>
                <td>{post.published_at}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
```

```html
<!-- ReorderableList.vue (not run) -->
<script setup>
import { ref } from "vue";
import { moveItem } from "./logic.mjs";

const props = defineProps({ initialItems: { type: Array, required: true } });
const items = ref([...props.initialItems]);

function shift(index, step) {
  items.value = moveItem(items.value, index, index + step);
}
</script>

<template>
  <ol>
    <li v-for="(item, index) in items" :key="item.id">
      {{ item.label }}
      <button type="button" :aria-label="`Move ${item.label} up`"
              :disabled="index === 0" @click="shift(index, -1)">Up</button>
      <button type="button" :aria-label="`Move ${item.label} down`"
              :disabled="index === items.length - 1" @click="shift(index, 1)">Down</button>
    </li>
  </ol>
</template>
```
