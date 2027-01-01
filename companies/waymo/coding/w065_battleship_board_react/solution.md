# w065 solution: Battleship board in React with ship status

**Clarifying questions:**

- Does each cell have three states, and does a click move through empty, red and white in this order?
- Does a ship sink exactly when red covers each of its cells? Can it come back to life when a marker changes?
- May a player put a red or white marker on water?
- Are the ships given to the component, and should the page show where they are?
- Is the board always 10 by 10?
- Should the markers survive a refresh of the page?

The source warns that this talk can use up the time for coding. I would put the first three points into one sentence, ask for a yes or no, and start.

**Brute force:** Keep only the list of clicks. On every draw, count the clicks on each cell, take the count modulo 3, and then look at every ship. After $m$ clicks on a board with $R$ rows and $C$ columns, one draw costs $O(RC + m)$ time plus the cells of all ships. The list also grows without limit. The randomized test uses this idea as its check.

**Optimal approach:** Store the smallest state and compute the rest. The markers are the only thing that changes. The ships are fixed input, and the status follows from both.

1. The state is a grid of markers. Each marker is `empty`, `red` or `white`.
2. A table gives the next marker for each marker. A click replaces one marker with its next one.
3. A function takes the ships and the markers and returns the status. A ship is sunk when `every` cell of it is red.
4. The page draws the grid and the status from these values.

**Why it is optimal:** The first draw must create all $RC$ cells, and the state meets that bound. A click in the Python model changes one marker in $O(1)$ time. The status reads each ship cell at most once, which takes $O(S)$ time for $S$ ship cells in total. That is not the lowest possible cost per click, because variant 2 updates the status in $O(1)$. With the usual fleet of 17 cells the difference does not matter, and the simple function cannot get out of step with the markers.

**Complexity:** Let $R$ and $C$ be the numbers of rows and columns, $K$ the number of ships and $S$ the number of ship cells.

| Operation | Time | Extra space |
|---|---|---|
| Create the board | $O(RC + S)$ | $O(RC + S)$ |
| Python `click`, `marker` | $O(1)$ | $O(1)$ |
| Python `ship_status`, `status_text` | $O(K + S)$ | $O(K)$ |
| Variant 2 `click`, `changed_ship`, `status_text` | $O(1)$ expected | $O(1)$ |
| Variant 2 `ship_status` | $O(K)$ | $O(K)$ |
| `save`, `restore` | $O(RC)$ for text of that size | $O(RC)$ |
| Click in the JavaScript rules module | $O(R + C)$ for the copies | $O(R + C)$ |

The layout and paint work of the browser is not part of this table.

**React code:** The code is also saved in two files. I ran the rules module in Node with `node test_battleshipState.mjs`, and its checks passed. The component compiles with `esbuild`. I also ran it with a small stand-in for the React functions that it imports. It followed Example 1, and each click drew one row and one cell again. I did not run it with the real React library or in a browser, so paste both files into a React sandbox and repeat Example 1.

`battleshipState.mjs` holds the rules:

```js
const NEXT = { empty: "red", red: "white", white: "empty" };

export function newMarkers(rows, cols) {
  for (const size of [rows, cols]) {
    if (!Number.isInteger(size) || size < 1) throw new RangeError(`bad board size: ${size}`);
  }
  return Array.from({ length: rows }, () => Array(cols).fill("empty"));
}

// Reducer for one click. Only the outer array and one row are copied.
export function cycleMarker(markers, { row, col }) {
  const next = [...markers];
  next[row] = markers[row].with(col, NEXT[markers[row][col]]);
  return next;
}

// Derived data. It is computed from the markers and never stored.
export function shipStatus(ships, markers) {
  return ships.map(({ id, cells }) => ({
    id,
    sunk: cells.every(([row, col]) => markers[row][col] === "red"),
  }));
}
```

`BattleshipBoard.jsx` holds the view:

```jsx
import { memo, useMemo, useReducer } from "react";
import { cycleMarker, newMarkers, shipStatus } from "./battleshipState.mjs";

// ships: [{ id, cells: [[row, col], ...], length }]. Keep this array stable between renders.
export default function BattleshipBoard({ rows = 10, cols = 10, ships }) {
  // A new key starts an empty board when the size changes.
  return <Board key={`${rows}x${cols}`} rows={rows} cols={cols} ships={ships} />;
}

function Board({ rows, cols, ships }) {
  const [markers, dispatch] = useReducer(cycleMarker, null, () => newMarkers(rows, cols));
  const status = useMemo(() => shipStatus(ships, markers), [ships, markers]);
  return (
    <section>
      <div role="group" aria-label="Battleship board" style={{ display: "grid", gap: 2 }}>
        {markers.map((cells, row) => (
          <Row key={row} row={row} cells={cells} dispatch={dispatch} />
        ))}
      </div>
      <Status status={status} />
    </section>
  );
}

// memo skips a row whose cells array is the same object as before.
const Row = memo(function Row({ row, cells, dispatch }) {
  return (
    <div style={{ display: "grid", gap: 2, gridTemplateColumns: `repeat(${cells.length}, 32px)` }}>
      {cells.map((marker, col) => (
        <Cell key={col} row={row} col={col} marker={marker} dispatch={dispatch} />
      ))}
    </div>
  );
});

const LOOK = {
  empty: { background: "#9ecae1", text: "" },
  red: { background: "#d62728", text: "X" },
  white: { background: "#ffffff", text: "o" },
};

// memo works here because dispatch keeps its identity for the life of the board.
const Cell = memo(function Cell({ row, col, marker, dispatch }) {
  return (
    <button
      type="button"
      aria-label={`Row ${row + 1}, column ${col + 1}, ${marker}`}
      onClick={() => dispatch({ row, col })}
      style={{ height: 32, padding: 0, background: LOOK[marker].background }}
    >
      {LOOK[marker].text}
    </button>
  );
});

function Status({ status }) {
  const sunk = status.filter((ship) => ship.sunk).length;
  return (
    <div>
      <p role="status">Ships sunk: {sunk} of {status.length}</p>
      <ul>
        {status.map((ship) => (
          <li key={ship.id}>{ship.id}: {ship.sunk ? "sunk" : "alive"}</li>
        ))}
      </ul>
    </div>
  );
}
```

If time is short, write the state, one plain grid of buttons and the status list first. The two `memo` wrappers can come later. `Array.prototype.with` needs a recent browser. In an old one, copy the row with `[...row]` and assign one element.

**Variants:**

- **Variant 1:** Put all ship cells in a set. A shot at an empty cell writes red when the cell is in the set and white otherwise. A counter of the ship cells that are not red yet tells when the game ends. Each shot takes $O(1)$ expected time. This is the rule of the real game, where the caller never chooses the color.
- **Variant 2:** Keep a map from each ship cell to its ship, and for each ship the number of cells that are not red. Only a change to red or away from red touches the count. The ship changes its status exactly when the count becomes 0 or stops being 0. Ships do not overlap, so one click changes at most one ship. The price is a second copy of the truth, which every future way to change a marker must also update.
- **Variant 3:** Save the markers, one letter per cell, together with a version number. Do not save the status, because it can be computed. In the browser, `localStorage` can hold this text, and an effect can write it after each change. Saved data can be old or damaged, so `restore` checks every part before it changes anything.

**Follow-ups:**

1. **Data flow:** `Board` owns the markers. It passes them down to `Row` and `Cell` as props. A cell never changes its own state. It sends the action `{ row, col }` up through `dispatch`, the reducer returns new markers, and React draws the page again. Data goes down and actions go up, so there is one place where a marker can change.
2. **Explicit actions:** The component above already uses `useReducer`. With several actions I would add a type, and the whole handler stays short:

   ```js
   function reducer(markers, action) {
     if (action.type === "click") return cycleMarker(markers, action);
     if (action.type === "clear") return newMarkers(markers.length, markers[0].length);
     throw new Error(`unknown action: ${action.type}`);
   }
   ```

3. **Work after one click:** `Board` and `Status` run again. Only one row has a new array, so `memo` skips the other rows. Inside that row, only one cell has a new marker, so `memo` skips the other cells. The trap is the handler. If `Board` creates a new arrow function for each cell on each draw, every cell gets a new prop and `memo` skips nothing. I pass `dispatch`, which stays the same, and the cell builds its own handler. On a 10 by 10 board none of this is needed for speed, and I would say so.
4. **Place of the status:** I do not store it. `sunk` follows from the markers and the ships. A stored copy can be wrong after one forgotten update, for example when a red cell turns white. The ship records stay unchanged for the whole game.
5. **Two fast clicks:** React applies queued actions in order, and the reducer gets the newest markers each time. Two clicks on one cell move it two states. React 18 normally finishes the update of one click before it handles the next click. The danger remains when one event makes two updates, or when a timer updates the board later. A handler that reads `markers` from an old draw and calls `setMarkers` with a value can then lose one of the updates. The reducer must not change its input, because React Strict Mode calls it twice in development.
6. **Keyboard and screen reader:** Each cell is a real button, so Tab, Enter and Space work. The label names the row, the column and the state. The markers also differ by a letter, because color alone is not enough. On a large board I would use the full grid pattern with arrow keys and one Tab stop.
7. **Testing:** The rules module needs no browser, so I test the click order, the unchanged old state and the sunk rule with plain calls. I would add a few component tests with React Testing Library. One of them sinks a ship, turns one cell white and expects `alive` again.
8. **Two computers:** The server owns both boards, and no client ever receives the other fleet. A client sends a shot and the number of the turn. The server checks the turn, applies variant 1 and answers with hit, miss or sunk. The turn number lets the server ignore a repeated message.

**Preparation notes from the source:**

- Prepare a board template that you can write in less than 20 minutes. It needs the state, the click handler, the sunk check and a simple CSS grid.
- Practice saying the data flow aloud, and have a reducer of about four lines ready.
- Read the rules of the game once before the interview. You need to be able to say what it means for a ship to be sunk.

**Pitfalls:**

- The source names the main danger: too much time goes into the rules, and no time is left for the code.
- `Array(rows).fill(Array(cols).fill("empty"))` puts the same row object in every position. A click that changes the row in place then marks a whole column.
- A direct change such as `markers[r][c] = "red"` keeps the same objects, so React may skip the draw.
- A check for "any marker" on every ship cell is wrong, because white does not count as a hit.
- A `ships` array written inside the parent's JSX is a new object on every draw of the parent, so `useMemo` computes the status again each time. The result is still right.
- Python reads the index `-1` from the end of a list, so the model checks the range first.

**How to say it in the interview:**

1. "Let me check my reading of the rules. A click moves a cell to the next of three states, and a ship sinks once every cell of it shows red. Is that right?"
2. "The markers are my only state. The ships are fixed, and I compute the status from both."
3. "I split the page into a board, rows, cells and a status panel. The board owns the state, and a cell only sends its position."
4. "I write the grid and the click first. Then I add the status function and the panel."
5. "I test by sinking a ship of length 2. Then I click one of its cells again, and the ship must be alive."
6. "With more time I would add arrow keys and component tests. For a very large fleet I would keep one counter per ship."
