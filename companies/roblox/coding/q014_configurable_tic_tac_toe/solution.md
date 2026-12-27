# q014 solution: Tic-tac-toe board of any size in React

**Clarifying questions:**

- Do you want wins, draws or a reset button? The reported prompt does not define them, so I start without them.
- If you want wins on a larger board, how many marks in a line does a player need?
- Can the `size` prop change during a game? I assume yes, and a new size starts an empty game.
- How large can `size` get? I assume any positive integer, and I ask whether 1000 is realistic.
- May I use hooks and inline styles, or is there a style file to follow?

**Brute force:** Keep only the list of clicks. On every draw, replay the list to find each mark and the current player. After $m$ clicks on a board of size $n$, one draw costs $O(n^2 + m)$ time, and the list keeps growing because repeated clicks stay in it. The randomized test uses a replay as its check.

**Optimal approach:** The key insight is that the mark and the turn must change together, or neither may change. Put both in one state object, and let one pure function compute the next object from the present one.

1. The state is `{ rows, player }`. It starts with $n$ rows of $n$ empty cells and the player `X`.
2. `placeMark(game, { row, col })` returns the same object when the cell is filled. React then keeps the board and the turn as they are.
3. For an empty cell, it copies the array of rows and the one row that changes. It writes the mark, switches the player and returns a new object.
4. `useReducer` runs this function on the latest state, so two fast clicks are applied one after the other.
5. The component is keyed by `size`. When the size changes, React removes the old game and creates an empty one.

The Python class follows the same rule. It can change its list in place, because no other code compares the old and new state.

**Why it is optimal:** The first draw must create $n^2$ cells, so it needs $\Omega(n^2)$ work, and the state meets that bound. A click in the Python model reads one cell and changes at most one cell and the turn, which is $O(1)$. The React version copies two arrays of length $n$, which costs $O(n)$. I do not claim that $O(n)$ is the lowest possible cost for an immutable update, but it is far below a copy of all $n^2$ cells.

**Complexity:** Let $n$ be the size.

| Operation | Time | Extra space |
|---|---|---|
| Create or resize the board | $O(n^2)$ | $O(n^2)$ |
| Python `click`, `cell`, `current_player` | $O(1)$ | $O(1)$ |
| Python `rows` | $O(n^2)$ | $O(n^2)$ |
| React click on an empty cell | $O(n)$ in the component code | $O(n)$ |
| React click on a filled cell | $O(1)$ in the reducer | $O(1)$ |

The solution in the source stores one flat array, so its valid click costs $O(n^2)$. That is fine for a small board. The layout and paint work of the browser is not part of this table.

**React code:** The code is also saved in two files. I ran the rules module in Node with `node test_boardState.mjs`, and its checks passed. I compiled the component with TypeScript and ran it once against a small stand-in for React. Example 1, a change of size and a bad size behaved as described. I have not run it with the real React library or in a browser, so paste both files into a React sandbox and click through Example 1.

`boardState.mjs` holds the rules:

```js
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
```

`TicTacToeBoard.jsx` holds the view (not run with real React):

```jsx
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
```

If time is short, write the state and one plain list of buttons first. The `memo` wrapper and the separate `Row` can come later.

**The solution in the source has weak points:** I checked its code by reading it. It is a good exercise in review.

- It sets a local flag inside a `setBoard` updater and reads the flag on the next lines. React does not promise to run the updater before those lines. The updater may run at once when no other update is waiting, so the code can pass a quick manual test. When it runs later, the mark appears but the turn does not switch.
- It resets the game in an effect. After a size change, React first renders the old marks in the new column count, and only then clears them.
- It gives each button a label with only its row and column. That label replaces the button text for a screen reader, so the user never hears the mark.
- It puts `gridcell` elements straight inside a `grid` element. That role pattern also expects `row` elements and arrow key movement.

**Variants:**

- **Variant 1:** Only a line through the new mark can become complete, so check four directions from that cell. Walk both ways, count equal marks and stop at `to_win`. A click costs $O(k)$ for $k$ marks in a line. A counter of filled cells detects the draw in $O(1)$, and the win check comes first. If the rule is always a full line, one signed counter per row, column and main diagonal gives an $O(1)$ check.
- **Variant 2:** Store the moves and not the boards. `undo` takes the last move, empties its cell, switches the turn and puts the move on a second list. `redo` does the reverse. Each step costs $O(1)$, and the history needs $O(n^2)$ space because each cell holds at most one mark. A placed mark clears the second list. In React, I would keep a list of past `game` objects, since they share their unchanged rows.

**Follow-ups:**

1. **Two fast clicks:** I put the check, the mark and the turn in one reducer. React applies the queued actions in order, and each action sees the result of the one before it. Two clicks on one cell place one mark. Two clicks on different cells place an `X` and an `O`. The reducer must stay pure, because React Strict Mode calls it twice in development.
2. **Size change:** I start a new game, and `key={size}` does it without an effect. If the product wants to keep the marks, I would ask what happens to marks outside a smaller board. I would also ask whether the change needs a confirmation.
3. **Large boards:** A size of 200 gives 40,000 buttons, and a size of 1000 gives a million. The first draw and the memory of the page are the main cost. `memo` on each row limits a click to one row of cells. Beyond that, I would draw only the visible part of the board, or use a canvas with a separate accessible view. I would measure with the React profiler before I change anything.
4. **Accessibility:** Real buttons already work with Tab, Enter and Space. The label names the row, the column and the mark, and `aria-live` announces the turn. On a large board, Tab through every cell is slow. I would then use the full grid pattern, with `row` and `gridcell` roles, one Tab stop and arrow keys. I would mark a filled cell with `aria-disabled`, because the `disabled` attribute can take the focus away.
5. **Testing:** The rules module needs no browser, so I test it with plain function calls. I would add a few component tests with React Testing Library. They would follow Example 1, count the buttons for sizes 1, 3 and 5, change the size in the middle of a game, and click twice inside one update.
6. **More players:** I would keep a list of marks and an index, and the next index is `(index + 1) % players.length`. The rest of the code does not change. The marks must differ in more than color.
7. **Two computers:** The server owns the game. A client sends the cell and the move number that it expects. The server checks the turn and the cell, applies the move and sends the new state to both players. The move number lets the server reject a late or repeated message. The page can show the mark at once and take it back if the server says no.

**Pitfalls:**

- `Array(size).fill(Array(size).fill(null))` puts the same row object in every position. One click then marks a whole column. Python has the same trap with `[[""] * n] * n`.
- A direct change such as `game.rows[r][c] = "X"` keeps the same objects, so React may skip the draw.
- A turn switch outside the check for an empty cell lets a click on a filled cell pass the turn.
- A prop from a text input is a string. Convert it to a number and check it before you use it as `size`.
- A win check for 3 in a row is wrong for other sizes until the interviewer gives the rule.
- The reporter lost time because the preview did not refresh, and error marks were visible only to the interviewer. Say early what you see on your screen, and ask what the interviewer sees.

**How to say it in the interview:**

1. "I will confirm the scope first. I need a board of any size, turns, and a line that shows the current player. Wins and reset are not in the prompt, so I will ask before I add them."
2. "The mark and the turn must change together, so I will keep them in one state object with one reducer."
3. "First I will render the grid from `size` and check it with 3 and 5. Then I will add the click."
4. "The reducer returns the same object for a filled cell, so nothing changes. For an empty cell, it copies one row and switches the player."
5. "I will run the example now: top left, center, top left again. Then I will change the size in the middle of a game."
6. "With more time, I would add the win rule that you choose, unit tests for the reducer, and arrow keys for large boards."

**Reuse note:** The line walk in Variant 1 is adapted from the k in a row follow-up of a tic-tac-toe question in the ByteDance bank. The rest is new.
