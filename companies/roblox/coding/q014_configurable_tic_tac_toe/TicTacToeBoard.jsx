import { memo, useReducer } from "react";
import { newGame, placeMark } from "./boardState.mjs";

export default function TicTacToeBoard({ size = 3 }) {
  // A new key makes React discard the old game when the size changes.
  return <Game key={size} size={size} />;
}

function Game({ size }) {
  const [game, dispatch] = useReducer(placeMark, size, newGame);
  return (
    <section>
      <p aria-live="polite">Current player: {game.player}</p>
      <div role="group" aria-label={`${size} by ${size} tic-tac-toe board`}
           style={{ display: "grid", gap: 4, maxWidth: size * 56 }}>
        {game.rows.map((cells, row) => (
          <Row key={row} row={row} cells={cells} dispatch={dispatch} />
        ))}
      </div>
    </section>
  );
}

// memo skips a row whose cells array is the same object as before.
const Row = memo(function Row({ row, cells, dispatch }) {
  return (
    <div style={{
      display: "grid",
      gap: 4,
      gridTemplateColumns: `repeat(${cells.length}, minmax(0, 1fr))`,
    }}>
      {cells.map((mark, col) => (
        <button
          key={col}
          type="button"
          aria-label={`Row ${row + 1}, column ${col + 1}, ${mark ?? "empty"}`}
          onClick={() => dispatch({ row, col })}
          style={{ aspectRatio: "1", padding: 0, fontSize: 24 }}
        >
          {mark}
        </button>
      ))}
    </div>
  );
});
