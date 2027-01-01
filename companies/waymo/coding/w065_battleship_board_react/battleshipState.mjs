// The board rules without React. BattleshipBoard.jsx imports them.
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
