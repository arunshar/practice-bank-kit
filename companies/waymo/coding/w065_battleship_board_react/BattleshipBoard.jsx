// Compiled with esbuild and run with a small stand-in for React, but not with the real library.
// The rules in battleshipState.mjs are tested with Node.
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
