// The game rules without React. TicTacToeBoard.jsx imports them.
export function newGame(size) {
  if (!Number.isInteger(size) || size < 1) {
    throw new RangeError(`size must be a positive integer: ${size}`);
  }
  return {
    rows: Array.from({ length: size }, () => Array(size).fill(null)),
    player: "X",
  };
}

// Return the next state. A click on a filled cell returns the same object.
export function placeMark(game, { row, col }) {
  if (game.rows[row][col] !== null) return game;
  const nextRow = [...game.rows[row]];
  nextRow[col] = game.player;
  const rows = [...game.rows];      // the other rows keep their identity
  rows[row] = nextRow;
  return { rows, player: game.player === "X" ? "O" : "X" };
}
