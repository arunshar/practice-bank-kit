# Solution f036: Frontend grid game: robot eats candies

The source gives only a summary, so the rules here are the study form from question.md. The listing carries a `bfs` tag, which is why the variants cover breadth-first search. The answer was written from scratch.

**Clarifying questions:**

- What do the given helpers do, and may I change them? Read them aloud before writing any code.
- Does the player steer the robot, or must the robot find the candies itself?
- Are there walls, and what happens at the edge?
- What ends the game, and what do we show at the end?
- Should I use plain JavaScript or a framework?

**Brute force:** Keep the picture as the only state. After each key press, scan all cells to find the robot, write the new picture, scan again for candies, and redraw everything. One move costs $O(RC)$ time for $R$ rows and $C$ columns. This works on a small board, but the rules get mixed into the page code and are hard to test.

**Optimal approach:** Keep a small state apart from the page. It holds the robot cell, a set of candy cells, a set of wall cells, the score and the move count. One move does four steps.

1. Compute the target cell from the direction.
2. Stop if the target is off the grid or is a wall.
3. Move the robot and add one to the move count.
4. If the target is in the candy set, remove it and add one to the score.

The key insight is that a move changes at most two cells: the one that the robot leaves and the one that it enters. The page can therefore repaint two cells and the status line. The game is over when the candy set is empty, so no separate flag can disagree with the state.

**Why it is optimal:** A move does a fixed number of set operations, so it takes $O(1)$ expected time. No method can do better than constant time. The first drawing must paint every cell, so its $O(RC)$ cost is also needed.

**Complexity:**

| Operation | Time | Extra space |
|---|---|---|
| Build or draw the game | $O(RC)$ | $O(RC)$ |
| One move | $O(1)$ expected | $O(1)$ |
| Nearest candy | $O(RC)$ expected | $O(RC)$ |
| Automatic play with $k$ candies | $O((k + 1)RC)$ expected | $O(RC)$ |
| Fewest moves with $k$ candies | $O(kRC + 2^k k^2)$ | $O(RC + 2^k k)$ |

The JavaScript version copies the candy set when a candy is eaten, so that move costs $O(k)$. In return, old states stay unchanged. A version that edits the set in place avoids this cost.

**Variants:**

1. **Nearest candy:** Use breadth-first search from the robot. All moves cost the same, so the search reaches cells in order of distance, and the first level that holds a candy is the nearest one. The code checks the whole level and takes the smallest cell, which applies the tie rule. Each cell stores the cell and direction that first reached it, and walking back through these entries gives the route. Neighbors are tried in the order U, D, L, R. The queue then holds the cells of each level in the order of their best routes, so the first entry into a cell gives the route that the tie rule wants. The worst case has to look at every open cell, because the only candy may be in the last one.
2. **Automatic play:** Repeat the nearest search from the new position. A shortest route to the nearest candy cannot cross another candy, because that candy would be nearer. Each round therefore eats exactly one candy. One last search finds nothing and ends the loop, which is the extra 1 in the table.
3. **Fewest moves:** Always going to the nearest candy can waste moves. In `C...C.R..C`, the robot goes 2 left, then 4 left, then 9 right, for 15 moves. Going right first costs $3 + 9 = 12$. The exact method runs breadth-first search from the robot and from each candy to get all distances. It then stores `best[mask][last]`, the fewest moves that visit the candies in `mask` and end at `last`. This table grows as $2^k$, so the code stops at 12 candies. The general problem is NP-hard. If every open cell except the robot's holds a candy, finishing in one move per candy means visiting each open cell exactly once, which is the Hamiltonian path problem on a grid graph. For many candies, use the nearest rule and improve the order with local swaps.

**Follow-ups:**

1. **Less redrawing:** Create the cell elements once and keep them in an array indexed by `row * cols + col`. After a move, repaint the old and the new robot cell. In React, render memoized cells that take only their kind as a prop, so that unchanged cells skip their render.
2. **Timer movement:** Let the key handler only store the direction. A timer calls the same `step` function with that direction, for example every 150 ms. Clear the timer when the game ends and when the component is removed. Decide whether a blocked robot waits or stops.
3. **Undo:** `step` returns a new state and leaves the old one alone. Push the old state on a stack when a move succeeds, and pop it on undo. For long games, store only the previous robot cell and whether a candy was eaten.
4. **New candies:** Collect the empty cells and pick one at random, which costs $O(RC)$. Picking random cells until one is empty is quick while the board is mostly empty, but it slows down as the board fills. The game then needs another end rule, such as a time limit. Pass the random source in as a parameter so that tests can fix it.
5. **Tests without a browser:** Test the state functions directly, because they never touch the page. Then test the page code with a fake or simulated document by sending key events and reading the cells. `game.test.js` does both.
6. **Accessibility and phones:** The board needs `tabindex` to receive key events. A status line with `aria-live="polite"` announces the score. Do not show the cell kinds by color alone. Add four large buttons that call the same move function for touch screens.
7. **Click to move:** Run the breadth-first search from the robot to the clicked cell and play the route one step per timer tick. Cancel the old route when a new click or key press arrives. If the cell cannot be reached, show a short message.

**Pitfalls:**

- Mixing up rows and columns. Up lowers the row, and right raises the column.
- Checking the wall set before the bounds is harmless with sets. With a nested list, a row of -1 silently reads the last row, so the bounds check must come first.
- Counting a blocked move, or eating the same candy twice when the robot returns.
- Forgetting `preventDefault`, so the arrow keys scroll the page.
- Attaching a new key listener on every render, so that one press moves the robot several times.
- Changing a `Set` in place in React state. React sees the same object and may skip the render.
- Marking cells as visited when they leave the queue. The same cell can then enter the queue many times.

**How to say it in the interview:**

1. "I will read the helpers first and confirm the rules for edges, walls, blocked moves and the end of the game."
2. "I will keep the game state separate from the page. The state is the robot cell, a set of candies, and the score."
3. "I will write one step function that takes a state and a direction. I can test it with a small 3 by 3 board."
4. "Next I will draw the grid once and connect the arrow keys to the step function."
5. "Only two cells change in a move, so I will repaint those two and the status line."
6. "If the robot must play by itself, I will use breadth-first search to the nearest candy. That is not the best total route, and I can show a small example of why."

**JavaScript version:** This is the content of `game.js`. The rules and the page code pass `node game.test.js`, where the page code runs against a small fake document. It was not run in a real browser. To try it, load it in a page with an element whose id is `game`, and call `mountGame(document.getElementById("game"), ["R.C", ".#.", "C.."])`.

```javascript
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
```
