# w020 solution: autocomplete search box with debounce

**Clarifying questions:**

- Does an input at the exact planned time cancel the search? The source says yes.
- Does each event carry the full text or only the new character? It carries the full text, so I never rebuild it.
- Does the last search run even though no event follows it? It does, and the source example shows it.
- Can the box become empty, and should an empty box search? The simulation searches, and real front-end code should not.
- In the live version, what should the screen show while a request is open, when it fails, and when an old response comes late?

**Brute force:** Look at each event $i$ and scan all other events. The search of event $i$ runs exactly when no event $j$ has $t_i < t_j \le t_i + delay$. This takes $O(n^2)$ time. Another simple method walks through every millisecond, which takes $O(T + delay)$ steps for a last event at time $T$. That can be about $10^9$ steps here.

**Optimal approach:** The times are sorted, so the next event decides everything. If event $i+1$ comes later than $t_i + delay$, the search of event $i$ runs. If it comes at that time or earlier, the search is canceled. No event after $i+1$ can change this result.

At most one search is therefore planned at any moment. The code keeps that one `pending` pair. For each new event it does two steps:

1. If the pending time is strictly less than the event time, the search already ran, so the code adds it to the answer.
2. The code replaces the pending pair with `(time + delay, query)`.

After the loop, the code adds the last pending pair, because nothing can cancel it.

The source example shows the steps with delay 300. The events at 100 and 250 replace the plans for 300 and 400. The event at 700 finds a plan for 550, so `550 abc` runs. The plan for 1000 is left at the end, so `1000 abcd` runs.

**Why it is optimal:** Take an input where every gap is larger than `delay`. All $n$ searches run, so the answer has $n$ pairs, and writing them takes at least $n$ steps. The worst case is thus $\Omega(n)$, and the single pass meets that bound.

**Complexity:** The time is $O(n)$ for $n$ events when a query has bounded length. For the text form it is linear in the input size. The extra space is $O(1)$ apart from the answer. `run_simulation` also stores the parsed events, so it uses $O(n)$ space.

**Variants:**

1. **Live search bar:** The front-end code is in the last section of this file.
2. **Longest wait:** `searches_with_max_wait` also remembers the forced time, which is `max_wait` after the first uncovered input. The planned time is `min(time + delay, forced_time)`. When a search runs, the forced time is cleared, and the next input sets a new one. An event at the exact forced time replaces the text but cannot move the forced time, so the search runs at once with the new text. The time stays $O(n)$.
3. **Late responses:** `displayed_results` shows response $i$ when it arrives strictly before search $i+1$ runs. The last response is shown in every case. Only the next search matters, because the searches run in increasing time order. The shown responses are also in arrival order, since a shown response arrives before the next search even starts.
4. **Live events:** `DebouncedSearchBox` keeps the same single pending pair between calls. `on_input` uses the strict comparison, and `advance_to` includes the exact time, because all input up to that time was already delivered. Each call takes $O(1)$ time, apart from the check of the query text.

**Follow-ups:**

1. **Debounce or throttle:** A debounce waits for a pause and then runs once. A throttle runs at most once per interval while the activity continues. A search box usually fits a debounce, because the text in the middle of a word is rarely useful. A throttle fits scroll or map movement, where the user needs regular updates. The longest wait variant mixes both ideas.
2. **Wrong list on the screen:** A debounce lowers the number of requests, but it does not order the responses. I give each request a number and ignore a response whose number is not the newest. I also abort the old request with `AbortController` to save work in the browser. The number check stays, because an abort can come too late or the search function may ignore the signal.
3. **Empty, short and repeated text:** An empty box cancels the timer, drops the open request and closes the list at once. A minimum length such as two characters can skip very broad searches, but some languages have useful one-character words, so I would ask the product owner. If the text returns to the last searched value, the current list is still right. I can skip the request in that case, unless the last request failed.
4. **Testing:** I pass the time in as data, as `DebouncedSearchBox` does, or I use the fake timers of the test tool. The tests cover a pause one millisecond before, at and after the delay. They also resolve two fake requests in reverse order and check that the old one is ignored.
5. **Choosing the delay:** A longer delay saves requests, and every user waits longer for the first suggestion. I would start with a value around 200 to 300 ms as a guess. Then I would measure the gaps between keystrokes, the requests per finished search and the time to a useful suggestion, and I would compare values in an experiment.
6. **Accessibility:** The input uses the `combobox` role with `aria-expanded`, `aria-controls` and `aria-activedescendant`. The list uses `listbox`, and each item uses `option`. The arrow keys move the active item, Enter selects it and Escape closes the list. Focus stays in the input. A small live region announces the number of results. While an input method editor is composing a character, Enter should not select an item.
7. **Overloaded service:** I would cache recent answers in the browser with a size limit and a short lifetime. A shared cache on the server helps for popular prefixes. The server also needs a rate limit per user, because a client can skip the debounce. If the full list for a prefix is small and complete, the browser can filter it for longer text without a new request.

**Pitfalls:**

- Using `<=` in place of `<` when comparing the pending time with the event time breaks the tie rule.
- Forgetting the last pending search loses one line of output on every non-empty input.
- Emitting the text of the new event with the time of the old plan is an easy slip. The time and the text must be stored together.
- Creating a new debounced function on every React render gives each keystroke its own timer, and then nothing is canceled.
- Leaving the timer active after the component is removed causes a request that nobody needs.
- Showing an `AbortError` as a failure flashes an error message during normal typing.
- In RxJS, a `catchError` outside `switchMap` ends the whole stream after the first failed request.
- `splitlines` and `isdigit` in Python accept more characters than the input format allows.

**How to say it in the interview:**

1. "I will restate the rule. A search runs after `delay` milliseconds without input, and an input at the exact time cancels it."
2. "Each event competes only with the next event, because the times increase. So I need one pending search and no queue."
3. "For each event I first emit the pending search if its time is strictly smaller. Then I replace it. At the end I emit the last one."
4. "On the example, 550 is before 700, so `abc` runs, and `abcd` runs at 1000. This is linear time and constant extra space."
5. "In a browser, `setTimeout` and `clearTimeout` play the role of the pending pair. I also need to handle responses that arrive out of order, so I abort old requests and check a request number."
6. "I would test the tie, a pause that is one millisecond longer, a cleared box, a failed request and two responses in reverse order."

## Front-end code

**What was run:** The TypeScript controller below was run in Node with fake timers and a fake search function. The React and Angular code was not run or compiled.

**Browser timing:** `setTimeout` promises a minimum wait and no exact time. The browser does not promise the order of a timer and a key event in the same millisecond. The tie rule of the simulation is therefore a rule for the model, and a real page may do either.

### Controller without a framework

The controller holds all timing rules, so any framework can use it. Its state is one object, and the screen draws that object. A new search replaces the old request when it runs, which matches the late response variant. The old list stays visible until the next search runs, and then the state changes to loading.

```ts
type SearchState<T> =
  | { status: "idle" }
  | { status: "loading"; query: string }
  | { status: "ready"; query: string; items: T[] }
  | { status: "error"; query: string };

interface SearchOptions<T> {
  delayMs: number;
  search: (query: string, signal: AbortSignal) => Promise<T[]>;
  onState: (state: SearchState<T>) => void;
}

function createSearchController<T>(options: SearchOptions<T>) {
  const { delayMs, search, onState } = options;
  let timer: ReturnType<typeof setTimeout> | undefined;
  let request: AbortController | undefined;

  function cancelAll(): void {
    clearTimeout(timer);
    request?.abort();
    request = undefined;
  }

  async function run(query: string): Promise<void> {
    request?.abort();
    const mine = new AbortController();
    request = mine; // this object also serves as the request number
    onState({ status: "loading", query });
    try {
      const items = await search(query, mine.signal);
      if (request === mine) onState({ status: "ready", query, items });
    } catch {
      // A replaced request may reject with an AbortError. It is not a failure.
      if (request === mine) onState({ status: "error", query });
    }
  }

  return {
    input(text: string): void {
      const query = text.trim();
      if (query === "") {
        cancelAll();
        onState({ status: "idle" });
        return;
      }
      clearTimeout(timer);
      timer = setTimeout(() => void run(query), delayMs);
    },
    destroy: cancelAll,
  };
}
```

### React component (not run)

The effect creates one controller per mounted component and destroys it on removal. The keyboard code moves an active index, and focus stays in the input.

```tsx
import { useEffect, useRef, useState } from "react";
import type { KeyboardEvent } from "react";

async function fetchSuggestions(query: string, signal: AbortSignal): Promise<string[]> {
  const response = await fetch(`/api/suggest?q=${encodeURIComponent(query)}`, { signal });
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return response.json();
}

export function SearchBox({ onSelect }: { onSelect: (value: string) => void }) {
  const [text, setText] = useState("");
  const [state, setState] = useState<SearchState<string>>({ status: "idle" });
  const [active, setActive] = useState(-1);
  const controller = useRef<ReturnType<typeof createSearchController<string>> | null>(null);

  useEffect(() => {
    const created = createSearchController<string>({
      delayMs: 300,
      search: fetchSuggestions,
      onState: (next) => {
        setState(next);
        setActive(-1);
      },
    });
    controller.current = created;
    return () => created.destroy();
  }, []);

  const items = state.status === "ready" ? state.items : [];

  function choose(value: string) {
    setText(value);
    controller.current?.input(""); // cancels open work and closes the list
    onSelect(value);
  }

  function onKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.nativeEvent.isComposing) return;
    if (event.key === "Escape") {
      controller.current?.input("");
    } else if (items.length === 0) {
      return;
    } else if (event.key === "ArrowDown") {
      event.preventDefault();
      setActive((active + 1) % items.length);
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      setActive(active <= 0 ? items.length - 1 : active - 1);
    } else if (event.key === "Enter" && active >= 0) {
      event.preventDefault();
      choose(items[active]);
    }
  }

  return (
    <div>
      <input
        role="combobox"
        aria-label="Search"
        aria-autocomplete="list"
        aria-expanded={items.length > 0}
        aria-controls="suggestions"
        aria-activedescendant={active >= 0 ? `suggestion-${active}` : undefined}
        value={text}
        onChange={(event) => {
          setText(event.target.value);
          controller.current?.input(event.target.value);
        }}
        onKeyDown={onKeyDown}
      />
      <ul id="suggestions" role="listbox" aria-label="Suggestions" hidden={items.length === 0}>
        {items.map((item, index) => (
          <li
            key={item}
            id={`suggestion-${index}`}
            role="option"
            aria-selected={index === active}
            onMouseDown={(event) => event.preventDefault()}
            onClick={() => choose(item)}
          >
            {item}
          </li>
        ))}
      </ul>
      <p role="status">
        {state.status === "loading" && "Loading"}
        {state.status === "error" && "The search failed. Type again to retry."}
        {state.status === "ready" && `${items.length} results`}
      </p>
    </div>
  );
}
```

The item text is used as the React key, so the service must return distinct strings. React escapes the text, so a suggestion cannot inject HTML here.

### Angular version (not run)

An earlier round in the same loop used Angular, so this version is worth knowing. Each new text makes `switchMap` cancel the previous timer or request. The common short form is `debounceTime(300)` followed by `switchMap`.

```ts
import { AsyncPipe } from "@angular/common";
import { HttpClient } from "@angular/common/http";
import { Component, inject } from "@angular/core";
import { FormControl, ReactiveFormsModule } from "@angular/forms";
import { Observable, catchError, map, of, startWith, switchMap, timer } from "rxjs";

@Component({
  selector: "app-search-box",
  standalone: true,
  imports: [AsyncPipe, ReactiveFormsModule],
  template: `
    <input [formControl]="box" aria-label="Search" />
    @if (state$ | async; as state) {
      @if (state.status === "ready") {
        <ul>
          @for (item of state.items; track item) { <li>{{ item }}</li> }
        </ul>
      }
      <p role="status">{{ state.status }}</p>
    }
  `,
})
export class SearchBoxComponent {
  private readonly http = inject(HttpClient);
  readonly box = new FormControl("", { nonNullable: true });

  readonly state$: Observable<SearchState<string>> = this.box.valueChanges.pipe(
    map((text) => text.trim()),
    // An empty box must clear at once, so only real text waits for the timer.
    switchMap((query) =>
      query === ""
        ? of<SearchState<string>>({ status: "idle" })
        : timer(300).pipe(switchMap(() => this.request(query))),
    ),
  );

  private request(query: string): Observable<SearchState<string>> {
    return this.http.get<string[]>("/api/suggest", { params: { q: query } }).pipe(
      map((items): SearchState<string> => ({ status: "ready", query, items })),
      startWith<SearchState<string>>({ status: "loading", query }),
      catchError(() => of<SearchState<string>>({ status: "error", query })),
    );
  }
}
```

The code uses `timer` inside `switchMap` because an empty box should not wait, and `debounceTime` would delay it too. It is a little stricter than the controller, since any new text also cancels the open request. The short template leaves out the combobox roles and the arrow keys, which would match the React version.
