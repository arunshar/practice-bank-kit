// Robot candy game in plain JavaScript: pure game rules first, then the page code.

const STEPS = {
  ArrowUp: [-1, 0],
  ArrowDown: [1, 0],
  ArrowLeft: [0, -1],
  ArrowRight: [0, 1],
};

const key = (row, col) => `${row},${col}`;

// Build the state from a drawing such as ["R.C", ".#.", "C.."].
function createState(lines) {
  if (!lines.length || !lines[0].length) throw new Error("the drawing is empty");
  const state = {
    rows: lines.length,
    cols: lines[0].length,
    robot: null,
    candies: new Set(),
    walls: new Set(),
    score: 0,
    moves: 0,
  };
  lines.forEach((line, row) => {
    if (line.length !== state.cols) throw new Error("rows differ in length");
    [...line].forEach((char, col) => {
      if (char === "R") {
        if (state.robot) throw new Error("more than one robot");
        state.robot = [row, col];
      } else if (char === "C") state.candies.add(key(row, col));
      else if (char === "#") state.walls.add(key(row, col));
      else if (char !== ".") throw new Error(`unknown character ${char}`);
    });
  });
  if (!state.robot) throw new Error("no robot");
  return state;
}

const isOver = (state) => state.candies.size === 0;

// Return the next state. Return the same object when nothing changes.
function step(state, arrow) {
  if (!Object.hasOwn(STEPS, arrow) || isOver(state)) return state;
  const row = state.robot[0] + STEPS[arrow][0];
  const col = state.robot[1] + STEPS[arrow][1];
  const inside = row >= 0 && row < state.rows && col >= 0 && col < state.cols;
  if (!inside || state.walls.has(key(row, col))) return state;
  const eats = state.candies.has(key(row, col));
  let candies = state.candies;
  if (eats) {
    candies = new Set(candies);
    candies.delete(key(row, col));
  }
  return {
    ...state,
    robot: [row, col],
    candies,
    score: state.score + (eats ? 1 : 0),
    moves: state.moves + 1,
  };
}

function cellKind(state, row, col) {
  if (state.robot[0] === row && state.robot[1] === col) return "robot";
  if (state.candies.has(key(row, col))) return "candy";
  if (state.walls.has(key(row, col))) return "wall";
  return "empty";
}

const SYMBOLS = { robot: "R", candy: "C", wall: "#", empty: "" };

// Draw the game inside root and listen for arrow keys. Return a cleanup function.
function mountGame(root, lines, doc = document) {
  let state = createState(lines);

  const status = doc.createElement("p");
  status.setAttribute("aria-live", "polite");
  const board = doc.createElement("div");
  board.className = "board";
  board.tabIndex = 0; // The board must be focusable to receive key events.
  board.style.display = "grid";
  board.style.gridTemplateColumns = `repeat(${state.cols}, 40px)`;

  const cells = [];
  for (let i = 0; i < state.rows * state.cols; i += 1) {
    const cell = doc.createElement("div");
    cells.push(cell);
    board.append(cell);
  }

  const paintCell = ([row, col]) => {
    const kind = cellKind(state, row, col);
    const cell = cells[row * state.cols + col];
    cell.className = `cell ${kind}`;
    cell.textContent = SYMBOLS[kind];
  };
  const paintStatus = () => {
    const end = isOver(state) ? " All candies are eaten." : "";
    status.textContent = `Score: ${state.score}. Moves: ${state.moves}.${end}`;
  };

  const onKeyDown = (event) => {
    if (!Object.hasOwn(STEPS, event.key)) return;
    event.preventDefault(); // Arrow keys would scroll the page.
    const before = state;
    state = step(state, event.key);
    if (state === before) return;
    // Only two cells can change in one move.
    paintCell(before.robot);
    paintCell(state.robot);
    paintStatus();
  };

  for (let row = 0; row < state.rows; row += 1) {
    for (let col = 0; col < state.cols; col += 1) paintCell([row, col]);
  }
  paintStatus();
  board.addEventListener("keydown", onKeyDown);
  root.append(status, board);
  board.focus();

  return () => {
    board.removeEventListener("keydown", onKeyDown);
    status.remove();
    board.remove();
  };
}

if (typeof module !== "undefined") {
  module.exports = { createState, step, isOver, mountGame };
}
