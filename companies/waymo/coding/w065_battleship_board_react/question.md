# w065: Battleship board in React with ship status

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE, frontend | **Level:** not stated | **Round:** onsite coding, 45 minutes (the report calls it a phone screen) | **Reported:** Apr 2026 (last asked 3 Apr 2026) | **Mentions:** 1 (frequency label: single report) | **Difficulty:** medium

**Source:** a reported Waymo interview (Apr 2026). Part of the answer is adapted from the React board question in the Roblox bank (q014). The source gives the task, notes on the state and no example with data. The source asks for a React component. The Python model, its signatures and the variants are mine, so that you can practice the logic with tests.

## Problem

The interviewer puts a physical toy model of a Battleship board on the table and explains the rules aloud. Questions about the rules take the first 10 to 15 minutes. You then build the board in React.

- The page shows the board as a grid of cells.
- Each cell shows one of three states: empty, a red marker or a white marker.
- A click on a cell moves it to the next state. The order is empty, red, white and then empty again. The source tells you to confirm this order with the interviewer.
- The program knows each ship, with its cells and its length.
- A ship is sunk when every one of its cells has a red marker. Otherwise it is alive.
- After each click, the page shows which ships are sunk and which are alive.

**Python practice model:** The class below replaces the component, and a method call replaces a mouse click. `Ship(ship_id, cells)` is given. Its `cells` are `(row, column)` pairs, and `length` is the number of cells.

- `BattleshipBoard(rows, cols, ships)` holds one board.
- `click(row, col) -> str` moves one cell to its next state and returns `"empty"`, `"red"` or `"white"`.
- `marker(row, col) -> str` returns the state of one cell.
- `markers() -> list[list[str]]` returns a copy of all states, from top to bottom.
- `ship_status() -> dict[str, str]` maps each ship id to `"sunk"` or `"alive"`, in the order of the given ships.
- `status_text() -> str` returns the summary line that the page shows, in the form `Ships sunk: 1 of 2`.

Practice the React component as well, because the interview asked for it.

## Examples

The source gives only the click order. Both examples are mine. They use a board of 3 rows and 4 columns with two ships. The ship `boat` covers `(0, 0)` and `(0, 1)`, and the ship `raft` covers `(2, 2)`.

**Example 1:** Clicks on a `BattleshipBoard`

| Click | New state of the cell | `boat` | `raft` | Status line |
|---|---|---|---|---|
| `(0, 0)` | red | alive | alive | `Ships sunk: 0 of 2` |
| `(0, 1)` | red | sunk | alive | `Ships sunk: 1 of 2` |
| `(1, 3)` | red | sunk | alive | `Ships sunk: 1 of 2` |
| `(2, 2)` | red | sunk | sunk | `Ships sunk: 2 of 2` |
| `(0, 1)` | white | alive | sunk | `Ships sunk: 1 of 2` |
| `(0, 1)` | empty | alive | sunk | `Ships sunk: 1 of 2` |
| `(0, 1)` | red | sunk | sunk | `Ships sunk: 2 of 2` |

The third click puts a marker on water. That is allowed, and it changes no ship.

**Example 2:** Clicks on a `FiringBoard` from variant 1

| Click | State of the cell | Status line |
|---|---|---|
| `(1, 1)` | white | `Ships sunk: 0 of 2` |
| `(0, 0)` | red | `Ships sunk: 0 of 2` |
| `(0, 0)` | red, because a second shot changes nothing | `Ships sunk: 0 of 2` |
| `(0, 1)` | red | `Ships sunk: 1 of 2` |

## Constraints

The source states no limits. I chose these.

- The board has at least one row and one column. The usual game has 10 rows and 10 columns.
- Ships do not overlap, and each ship lies on the board.
- There may be no ship at all.

## Variants

The source mentions the third point as a question for the interviewer. The other two and all signatures are mine. Each class has all the methods of `BattleshipBoard`.

- **Variant 1:** A click is a shot, and the program chooses the marker. A cell of a ship becomes red, and water becomes white. Write `FiringBoard`. A shot at a marked cell changes nothing. Add `is_over() -> bool`, which is `True` when all ships are sunk. After that, no click changes anything.
- **Variant 2:** The board and the fleet are very large, so a click may not look at every ship again. Write `LargeFleetBoard` and add `changed_ship() -> str | None`. It returns the id of the ship that the last click sank or brought back, or `None`. In Example 1 it returns `boat` after clicks 2, 5 and 7, `raft` after click 4, and `None` after the others.
- **Variant 3:** The markers must survive a refresh of the page. Write `SavedBoard` and add `save() -> str` and `restore(text) -> bool`. `restore` returns `False` and keeps the present markers when the text does not fit this board.

## Follow-ups

The source suggests the first three topics. The others are likely ones that I chose.

1. Explain the data flow of your page. Who owns the state, and who may change it?
2. The interviewer asks for explicit actions. How does the click handler look with a reducer?
3. Which components draw again after one click, and how do you keep that number small?
4. Where do you keep the status of each ship, and why there?
5. Two clicks arrive before the page is drawn again. Is the result still right?
6. How do you make the board usable with a keyboard and a screen reader?
7. How would you test the page?
8. Two players on two computers play against each other. What changes?

## Assumptions

- **Order of states:** The source gives the order and says that the real rules may be similar but not equal. Write the code so that the order is easy to change.
- **Markers on water:** Red and white markers are allowed on every cell in the base problem.
- **Losing a hit:** A ship that was sunk becomes alive again when one of its cells is no longer red.
- **Ship shape:** The code does not check that a ship is a straight line. It accepts any set of distinct cells.
- **Visible ships:** The source does not say whether the page shows where the ships are. The component here does not show them. Ask about this.
- **Refresh:** The base problem does not keep the markers after a refresh of the page.
- **Invalid input:** A bad board size, a cell outside the board, an empty or repeated ship id, a ship without cells or two ships on one cell raises `ValueError`. Negative indexes and booleans are not valid indexes. A rejected call changes nothing.
- **Variant 1, no ships:** `is_over()` stays `False` on a board without ships.
- **Variant 3, saved data:** The text holds the markers and no ships. Text that is not valid, has another board size or has an unknown state is refused.
