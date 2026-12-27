# u063: solution

**Clarifying questions:**

- Which vehicle types exist, and does every spot fit every type? I assume three types and one kind of spot.
- Does the user leave by plate or by spot? I use the plate, because a spot can already hold another vehicle after a slow click.
- Which free spot should a vehicle get? I take the lowest floor and then the lowest number, because it is easy to predict and test.
- Which plates are valid, and are `abc-123` and `ABC123` the same plate? I treat them as the same.
- Which optional extras matter most, and how much time should I keep for them?

**Brute force:** A direct version keeps a two-dimensional array of spots in component state, plus separate counters for each floor. The click handler finds a free spot in the array it can see, and then calls the setters. The scan costs $O(FS)$ time for $F$ floors and $S$ spots per floor, which is acceptable. The design has two real faults. The counters can disagree with the grid, and the handler chooses a spot from the last render, which may be out of date.

**Optimal approach:** Put every rule in one pure function, `next_state(state, action)`, which React calls a reducer. The component sends only what the user asked for: the plate, the type and the time. The reducer checks the plate and chooses the spot from the state that it is about to replace.

- **Why this is atomic:** JavaScript runs one handler at a time, and React applies queued actions in order. Each action receives the result of the action before it. The second click therefore sees the first vehicle as parked. No gap exists between choosing a spot and taking it, because both happen in one function call.
- **Smallest state:** The state stores a map from spot id to parked vehicle. The grid, the counts and the search results are computed from this map, so they cannot disagree with it.
- **Purity:** The reducer never changes its input and never reads the clock. React Strict Mode calls a reducer twice in development, and a pure function gives the same result both times. The event handler reads the clock and puts the time in the action.

**Why it is optimal:** The first render must output one cell for each spot, so any solution spends at least $FS$ steps there. An action costs no more than that. With $V$ parked vehicles, the search for a free spot passes only taken spots, so it stops after at most $V + 1$ checks. Copying the map also costs $O(V)$. A heap of free spots would speed up the search, but the immutable copy and the render would still dominate the click.

**Complexity:**

| Step | Time | Extra space |
|---|---|---|
| Park or Leave | $O(V)$ | $O(V)$ for the new map |
| Grid, floor counts, search | $O(FS)$ | $O(FS)$ |
| Save | $O(V)$ | $O(V)$ |
| Load | $O(FS + V)$ | $O(FS + V)$ |

Plate lengths are at most 10 characters, so they count as constant.

## Component plan

| Component | Job | Own state |
|---|---|---|
| `LotProvider` | Holds the reducer and saves the lot | the lot |
| `ParkForm` | Plate input, type menu and Park button | text and type being edited |
| `Message` | Shows the error, the new spot or the receipt | none |
| `SearchBox` | Edits the search text | none, because the page owns the text |
| `Floor` | Shows the counts and the cells of one floor | none |
| `SpotCell` | Shows one spot with a Leave button | none |

The lot is shared, so it lives in the reducer. The text in the form matters only to the form, so it stays there. Two contexts carry the state and `dispatch` separately. `dispatch` never changes, so a cell that uses only `dispatch` does not render again when the state changes.

## State code in JavaScript

I ran this file with Node. It gave the same result as `solution.py` on 12,000 random actions, and it left frozen input states unchanged.

```js
// lotState.js: pure functions, no React import.
export const RATES = { car: 300, motorcycle: 150, truck: 500 }; // cents per hour
export const TYPES = Object.keys(RATES);
const MS_PER_HOUR = 3_600_000;

export const spotId = (floor, number) => `F${floor}-S${number}`;

export function createLot({ floors, spotsPerFloor }) {
  return { floors, spotsPerFloor, vehicles: {}, error: null, assigned: null, receipt: null };
}

export function normalizePlate(raw) {
  const plate = String(raw ?? "").replace(/[ -]/g, "").toUpperCase();
  return /^[\p{L}0-9]{1,10}$/u.test(plate) ? plate : null;
}

export function feeCents(type, ms) {
  return Math.ceil(ms / MS_PER_HOUR) * RATES[type];
}

const findSpot = (vehicles, plate) =>
  Object.keys(vehicles).find((id) => vehicles[id].plate === plate) ?? null;

function firstFree({ floors, spotsPerFloor, vehicles }) {
  for (let f = 1; f <= floors; f++)
    for (let n = 1; n <= spotsPerFloor; n++)
      if (!vehicles[spotId(f, n)]) return spotId(f, n);
  return null;
}

export function lotReducer(state, action) {
  const base = { ...state, error: null, assigned: null, receipt: null };
  switch (action.type) {
    case "park": {
      const plate = normalizePlate(action.plate);
      if (!plate) return { ...base, error: "invalid_plate" };
      if (!TYPES.includes(action.vehicleType)) return { ...base, error: "invalid_type" };
      if (findSpot(base.vehicles, plate)) return { ...base, error: "duplicate_plate" };
      const id = firstFree(base); // chosen here, never in the component
      if (!id) return { ...base, error: "lot_full" };
      const vehicle = { plate, type: action.vehicleType, enteredAt: action.at };
      return { ...base, vehicles: { ...base.vehicles, [id]: vehicle }, assigned: id };
    }
    case "leave": {
      const plate = normalizePlate(action.plate);
      if (!plate) return { ...base, error: "invalid_plate" };
      const id = findSpot(base.vehicles, plate);
      if (!id) return { ...base, error: "not_parked" };
      const { [id]: gone, ...vehicles } = base.vehicles;
      const ms = Math.max(0, action.at - gone.enteredAt);
      return { ...base, vehicles, receipt: { plate, spotId: id, ms, cents: feeCents(gone.type, ms) } };
    }
    case "dismiss":
      return base;
    default:
      throw new Error(`unknown action ${action.type}`);
  }
}

// The grid and the counts are computed from the state and never stored.
export function floorView(state, floor) {
  const spots = [];
  const byType = Object.fromEntries(TYPES.map((t) => [t, 0]));
  for (let n = 1; n <= state.spotsPerFloor; n++) {
    const id = spotId(floor, n);
    const vehicle = state.vehicles[id] ?? null;
    if (vehicle) byType[vehicle.type] += 1;
    spots.push({ id, vehicle });
  }
  const occupied = spots.filter((s) => s.vehicle).length;
  return { spots, byType, occupied, free: spots.length - occupied };
}

export function saveLot({ floors, spotsPerFloor, vehicles }) {
  return JSON.stringify({ version: 1, floors, spotsPerFloor, vehicles });
}

export function loadLot(text, config) {
  const empty = createLot(config);
  try {
    const data = JSON.parse(text);
    const sameLot =
      data.version === 1 &&
      data.floors === config.floors &&
      data.spotsPerFloor === config.spotsPerFloor;
    if (!sameLot || typeof data.vehicles !== "object" || Array.isArray(data.vehicles)) return empty;
    const ids = new Set();
    for (let f = 1; f <= config.floors; f++)
      for (let n = 1; n <= config.spotsPerFloor; n++) ids.add(spotId(f, n));
    const plates = new Set();
    for (const [id, v] of Object.entries(data.vehicles)) {
      const ok =
        ids.has(id) &&
        typeof v.plate === "string" &&
        normalizePlate(v.plate) === v.plate &&
        !plates.has(v.plate) &&
        TYPES.includes(v.type) &&
        Number.isSafeInteger(v.enteredAt) &&
        v.enteredAt >= 0;
      if (!ok) return empty;
      plates.add(v.plate);
    }
    return { ...empty, vehicles: data.vehicles };
  } catch {
    return empty; // missing, broken or blocked data starts an empty lot
  }
}
```

## Components in React

I did not run this part, because React was not installed here. It uses the state file above.

```jsx
import { createContext, memo, useContext, useEffect, useReducer, useState } from "react";
import {
  TYPES, createLot, floorView, loadLot, lotReducer, saveLot,
} from "./lotState";

const KEY = "parking-lot";
const StateContext = createContext(null);
const DispatchContext = createContext(null);

function readLot(config) {
  try {
    return loadLot(localStorage.getItem(KEY), config);
  } catch {
    return createLot(config); // the browser can block storage
  }
}

function LotProvider({ config, children }) {
  const [state, dispatch] = useReducer(lotReducer, config, readLot);
  useEffect(() => {
    try {
      localStorage.setItem(KEY, saveLot(state));
    } catch {
      // Storage is full or blocked. The app still works in memory.
    }
  }, [state]);
  return (
    <DispatchContext.Provider value={dispatch}>
      <StateContext.Provider value={state}>{children}</StateContext.Provider>
    </DispatchContext.Provider>
  );
}

function ParkForm() {
  const { assigned } = useContext(StateContext);
  const dispatch = useContext(DispatchContext);
  const [plate, setPlate] = useState("");
  const [vehicleType, setVehicleType] = useState(TYPES[0]);

  // Clear the input only after success, so the user can fix a rejected plate.
  useEffect(() => {
    if (assigned) setPlate("");
  }, [assigned]);

  function handleSubmit(event) {
    event.preventDefault();
    dispatch({ type: "park", plate, vehicleType, at: Date.now() });
  }

  return (
    <form onSubmit={handleSubmit}>
      <label>
        Plate <input value={plate} onChange={(e) => setPlate(e.target.value)} />
      </label>
      <label>
        Type{" "}
        <select value={vehicleType} onChange={(e) => setVehicleType(e.target.value)}>
          {TYPES.map((t) => <option key={t}>{t}</option>)}
        </select>
      </label>
      <button disabled={plate.trim() === ""}>Park</button>
    </form>
  );
}

const ERROR_TEXT = {
  invalid_plate: "Use 1 to 10 letters or digits for the plate.",
  invalid_type: "Pick a vehicle type.",
  duplicate_plate: "This vehicle is already parked.",
  lot_full: "The lot is full.",
  not_parked: "This vehicle is not in the lot.",
};

function Message() {
  const { error, assigned, receipt } = useContext(StateContext);
  const dispatch = useContext(DispatchContext);
  let text = "";
  if (error) text = ERROR_TEXT[error];
  else if (assigned) text = `Parked at ${assigned}.`;
  else if (receipt) text = `${receipt.plate} left. Fee: $${(receipt.cents / 100).toFixed(2)}.`;
  return (
    <div role="status">
      {text}
      {text && <button onClick={() => dispatch({ type: "dismiss" })}>Close</button>}
    </div>
  );
}

function SearchBox({ value, onChange }) {
  return (
    <label>
      Find a plate <input value={value} onChange={(e) => onChange(e.target.value)} />
    </label>
  );
}

const SpotCell = memo(function SpotCell({ id, vehicle, highlighted }) {
  const dispatch = useContext(DispatchContext);
  return (
    <li style={{ fontWeight: highlighted ? "bold" : "normal" }}>
      {id}: {vehicle ? `${vehicle.plate} (${vehicle.type}) ` : "free"}
      {vehicle && (
        <button
          aria-label={`Leave ${vehicle.plate}`}
          onClick={() => dispatch({ type: "leave", plate: vehicle.plate, at: Date.now() })}
        >
          Leave
        </button>
      )}
    </li>
  );
});

function Floor({ floor, query }) {
  const state = useContext(StateContext);
  const { spots, byType, occupied, free } = floorView(state, floor);
  const wanted = query.replace(/[ -]/g, "").toUpperCase();
  return (
    <section>
      <h2>Floor {floor}: {occupied} taken, {free} free</h2>
      <p>{TYPES.map((t) => `${t}: ${byType[t]}`).join(", ")}</p>
      <ul>
        {spots.map(({ id, vehicle }) => (
          <SpotCell
            key={id}
            id={id}
            vehicle={vehicle}
            highlighted={wanted !== "" && vehicle !== null && vehicle.plate.includes(wanted)}
          />
        ))}
      </ul>
    </section>
  );
}

function LotPage({ floors }) {
  const [query, setQuery] = useState("");
  return (
    <main>
      <ParkForm />
      <Message />
      <SearchBox value={query} onChange={setQuery} />
      {Array.from({ length: floors }, (_, i) => (
        <Floor key={i + 1} floor={i + 1} query={query} />
      ))}
    </main>
  );
}

const CONFIG = { floors: 3, spotsPerFloor: 10 };

export default function App() {
  return (
    <LotProvider config={CONFIG}>
      <LotPage floors={CONFIG.floors} />
    </LotProvider>
  );
}
```

**Variants:**

1. **Search by plate:** Clean the query the same way as a plate, and keep the taken spots whose plate contains it. The query is screen state, so it stays in the page component. The Python function treats an empty query as a match for every parked vehicle. The page highlights nothing for an empty query, because highlighting every vehicle does not help the user.
2. **Price:** The Park action stores the entry time. Leave computes the stay and rounds it up to started hours with $\lceil d / 3{,}600{,}000 \rceil$ for a stay of $d$ milliseconds. Money stays in whole cents. The browser clock is under the user's control, so a real product must price the stay on a server.
3. **localStorage:** The initializer of `useReducer` loads the lot once, and an effect saves it after each change. Saved text is outside input, so `load_lot` checks the version, the lot size, the spot ids, the plates and the times. It rejects the text as a whole, because half a lot would be misleading.

**Follow-ups:**

1. **State across components:** The lot sits in one reducer behind two contexts. Form text and search text stay in local state. Counts and grid cells are computed during the render. I would add a state library only when many parts of the page need small slices of a large state.
2. **Quick clicks:** The reducer chooses the spot, so a stale screen cannot cause a double allocation. The unique plate check rejects a repeated Park, and Leave uses the plate, so a repeated Leave cannot remove the next vehicle. Disabling a button improves the experience, but the rule in the reducer gives the guarantee.
3. **Two tabs:** Each tab has its own memory, so the last tab to save overwrites the other. A `storage` event can refresh the second tab, but two tabs can still act at the same moment. The Web Locks API can wrap a read, change and save step across tabs. A server is the better owner of shared data.
4. **Several gates and a backend:** The server must allocate inside a database transaction, with a unique constraint on the active spot and another on the active plate. Each request carries an idempotency key, so a retry returns the first answer. The page shows a pending state and then accepts the server's result.
5. **Spot sizes:** Give each spot a size and each vehicle type an ordered list of sizes that it accepts. The reducer tries the sizes in that order. Entry u001 has the full object design for typed spots and buses.
6. **Many spots:** Unchanged vehicles keep the same object, so `memo` skips their cells. The next step is to draw only the visible rows, which is called windowing. Showing one floor at a time also cuts the work.
7. **Testing:** Test the reducer with plain function calls, including two actions prepared from the same old screen. Compare it with a simple array model on random actions. Then add a few browser-level tests with React Testing Library for a double click on Park, each error message and a reload.

**Pitfalls:**

- The handler chooses the spot and sends it in the action. Two actions from one old render can then name the same spot.
- Leave sends a spot id only. A late second click can remove the vehicle that arrived next.
- The reducer changes the old map in place. React may skip the render, and Strict Mode can apply the change twice.
- The reducer calls `Date.now()` or writes to localStorage. Both are side effects and belong outside it.
- Counters are stored next to the grid, and one of them is missed in an update.
- The app compares raw plates, so `abc-123` and `ABC123` park twice.
- The array index becomes the spot number shown to the user, and a filter then changes the numbers.

**How to say it in the interview:**

1. "I will first agree on the rules: three vehicle types, any vehicle in any spot, and the lowest free spot first."
2. "I keep one source of truth, a map from spot id to vehicle. The counts and the grid are computed from it."
3. "All rules live in a pure reducer. The component sends the plate, the type and the time, and the reducer picks the spot."
4. "React applies actions one after another, so the second of two fast clicks sees the first vehicle as parked. That gives me atomic operations in one tab."
5. "I will write the reducer first and test it without a screen. Then I will build the form, the message, the floors and the cells."
6. "With time left, I add search, the fee and localStorage. For several gates, I would move the allocation into a database transaction."
