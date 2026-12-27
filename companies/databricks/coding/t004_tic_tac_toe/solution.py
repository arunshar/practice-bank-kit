"""t004: generalized tic-tac-toe with an automatic player.

TicTacToe            M x N board, K in a row, optional computer player
find_winning_cell    first empty cell that wins at once           O(M N) time
choose_random_cell   the intern version of the computer player    O(M N) time
choose_basic_cell    win, else block, else random                 O(M N) time
win_still_possible   early draw check                             O(M N) time
best_move            exhaustive game search for tiny boards       exponential time
LargeTicTacToe       same rules, memory only for played cells     O(K) expected time per move

A board is a list of rows. A cell holds 0 (empty), 1 (player 1, X) or 2 (player 2, O).
"""
import random
from typing import Callable, Dict, List, Optional, Sequence, Tuple

Cell = Tuple[int, int]
Board = Sequence[Sequence[int]]

EMPTY = 0
DRAW = -1
MAX_PERFECT_CELLS = 12

_AXES = ((0, 1), (1, 0), (1, 1), (1, -1))  # row, column, main diagonal, anti-diagonal
_SYMBOLS = {0: " ", 1: "X", 2: "O"}


# Shared helpers ---------------------------------------------------------------

def _check_int(value: int, low: int, high: Optional[int], name: str) -> None:
    """Raise ValueError unless value is a plain int in range.

    Without this check, an index of -1 would silently read from the end of a list.
    """
    if type(value) is not int or value < low or (high is not None and value > high):
        limit = f"at least {low}" if high is None else f"from {low} to {high}"
        raise ValueError(f"{name} must be an integer {limit}")


def _check_board(board: Board, k: int) -> None:
    _check_int(k, 2, None, "k")
    if not board or not board[0] or any(len(row) != len(board[0]) for row in board):
        raise ValueError("the board must be a non-empty rectangle")
    if any(type(cell) is not int or cell not in _SYMBOLS for row in board for cell in row):
        raise ValueError("a cell must be 0, 1 or 2")


def _completes_line(mark_at: Callable[[int, int], int], row: int, col: int,
                    player: int, k: int) -> bool:
    """Would player's mark at (row, col) be part of k or more marks in a row?

    The cell itself is counted without being read, so the same function serves
    a mark that was just placed and a move that is only being considered.
    mark_at must return EMPTY for a cell outside the board.
    """
    for dr, dc in _AXES:
        run = 1  # the mark at (row, col)
        for step in (1, -1):  # walk both ways, because the new mark can join two runs
            r, c = row + step * dr, col + step * dc
            while mark_at(r, c) == player:
                run += 1
                r, c = r + step * dr, c + step * dc
        if run >= k:
            return True
    return False


def _reader(board: Board) -> Callable[[int, int], int]:
    rows, cols = len(board), len(board[0])

    def mark_at(r: int, c: int) -> int:
        return board[r][c] if 0 <= r < rows and 0 <= c < cols else EMPTY

    return mark_at


def _empty_cells(board: Board) -> List[Cell]:
    return [(r, c) for r, row in enumerate(board) for c, cell in enumerate(row) if cell == EMPTY]


def _first_win(board: Board, k: int, player: int) -> Optional[Cell]:
    mark_at = _reader(board)
    for r, c in _empty_cells(board):
        if _completes_line(mark_at, r, c, player, k):
            return r, c
    return None


# Base problem and the automatic player ------------------------------------------

class TicTacToe:
    """M x N tic-tac-toe with K in a row. With is_ai=True, player 2 is the computer."""

    def __init__(self, rows: int, cols: int, k: int, is_ai: bool = False,
                 ai_level: str = "basic", rng: Optional[random.Random] = None) -> None:
        _check_int(rows, 2, None, "rows")
        _check_int(cols, 2, None, "cols")
        _check_int(k, 2, None, "k")
        if ai_level not in ("random", "basic", "perfect"):
            raise ValueError("ai_level must be 'random', 'basic' or 'perfect'")
        if is_ai and ai_level == "perfect" and rows * cols > MAX_PERFECT_CELLS:
            raise ValueError("the perfect player only handles tiny boards")
        self.rows, self.cols, self.k = rows, cols, k
        self.is_ai, self.ai_level = is_ai, ai_level
        self.board = [[EMPTY] * cols for _ in range(rows)]
        self.current_player = 1
        self.game_over = False
        self._rng = rng if rng is not None else random.Random()
        self._empty_left = rows * cols  # makes the draw check O(1)

    def move(self, i: int, j: int) -> int:
        """Return 1 or 2 for a winner, DRAW for a draw, and 0 while the game continues."""
        if self.game_over:
            raise ValueError("the game is over")
        _check_int(i, 0, self.rows - 1, "row")
        _check_int(j, 0, self.cols - 1, "column")
        if self.board[i][j] != EMPTY:
            raise ValueError("the cell is taken")
        result = self._place(i, j)
        if self.is_ai and not self.game_over:
            result = self._computer_turn()
        return result

    def play(self, i: int, j: int) -> int:
        """Return the same result as move(i, j)."""
        return self.move(i, j)

    def _place(self, i: int, j: int) -> int:
        """Put the current mark on an empty cell, print, and settle the result."""
        player = self.current_player
        self.board[i][j] = player
        self._empty_left -= 1
        self._print_board()
        # The win check comes first, because the move that fills the board can also win.
        if _completes_line(_reader(self.board), i, j, player, self.k):
            print(f"Player {player} won")
            self.game_over = True
            return player
        if self._empty_left == 0:
            print("Draw")
            self.game_over = True
            return DRAW
        self.current_player = 3 - player
        return 0

    def _computer_turn(self) -> int:
        me, human = self.current_player, 3 - self.current_player
        print(f"AI (Player {me}) is thinking...")
        if self.ai_level == "random":
            r, c = choose_random_cell(self.board, self._rng)
        elif self.ai_level == "basic":
            r, c = choose_basic_cell(self.board, self.k, me, self._rng)
        else:
            r, c = best_move(self.board, self.k, me)
        mark_at = _reader(self.board)
        blocks = (_completes_line(mark_at, r, c, human, self.k)
                  and not _completes_line(mark_at, r, c, me, self.k))
        print(f"AI {'blocks' if blocks else 'plays'} at ({r}, {c})")
        return self._place(r, c)

    def _print_board(self) -> None:
        print("Board:")
        for row in self.board:
            print("|" + "|".join(f" {_SYMBOLS[cell]} " for cell in row) + "|")


# Choosing a cell for the computer ----------------------------------------------

def find_winning_cell(board: Board, k: int, player: int) -> Optional[Cell]:
    """Return the first empty cell, row by row, where player wins at once, or None."""
    _check_board(board, k)
    _check_int(player, 1, 2, "player")
    return _first_win(board, k, player)


def choose_random_cell(board: Board, rng: random.Random) -> Cell:
    """Return a random empty cell. Raises ValueError when the board is full."""
    _check_board(board, 2)
    empty = _empty_cells(board)
    if not empty:
        raise ValueError("the board is full")
    # One call to the random API is enough. Guessing cells until one is empty
    # would get slow on a nearly full board and would never stop on a full one.
    return empty[rng.randrange(len(empty))]


def choose_basic_cell(board: Board, k: int, player: int, rng: random.Random) -> Cell:
    """Return a winning cell, else a cell that blocks the opponent, else a random empty cell."""
    win = find_winning_cell(board, k, player)
    if win is not None:
        return win
    block = find_winning_cell(board, k, 3 - player)
    if block is not None:
        return block
    return choose_random_cell(board, rng)


# Follow-up: early draw ----------------------------------------------------------

def win_still_possible(board: Board, k: int) -> bool:
    """Return True when some k cells in a line hold no mark of one of the players."""
    _check_board(board, k)
    rows, cols = len(board), len(board[0])
    for player in (1, 2):
        # open_run[r][c][a] is the number of cells in a row that end at (r, c) on
        # axis a and that player owns or could still take.
        open_run = [[[0] * 4 for _ in range(cols)] for _ in range(rows)]
        for r in range(rows):
            for c in range(cols):
                if board[r][c] == 3 - player:
                    continue
                for a, (dr, dc) in enumerate(_AXES):
                    pr, pc = r - dr, c - dc
                    inside = pr >= 0 and 0 <= pc < cols
                    run = 1 + (open_run[pr][pc][a] if inside else 0)
                    if run >= k:
                        return True
                    open_run[r][c][a] = run
    return False


# Follow-up: large boards --------------------------------------------------------

class LargeTicTacToe:
    """The two-player game for a very large board. It does not print the board."""

    def __init__(self, rows: int, cols: int, k: int) -> None:
        _check_int(rows, 2, None, "rows")
        _check_int(cols, 2, None, "cols")
        _check_int(k, 2, None, "k")
        self.rows, self.cols, self.k = rows, cols, k
        self.current_player = 1
        self.game_over = False
        self._marks: Dict[Cell, int] = {}  # only the played cells

    def cell(self, i: int, j: int) -> int:
        """Return 0, 1 or 2 for the mark at row i and column j."""
        _check_int(i, 0, self.rows - 1, "row")
        _check_int(j, 0, self.cols - 1, "column")
        return self._marks.get((i, j), EMPTY)

    def move(self, i: int, j: int) -> int:
        """Return 1 or 2 for a winner, DRAW for a draw, and 0 while the game continues."""
        if self.game_over:
            raise ValueError("the game is over")
        if self.cell(i, j) != EMPTY:
            raise ValueError("the cell is taken")
        player = self.current_player
        self._marks[i, j] = player
        # A cell outside the board is never in the dictionary, so no bounds test is needed.
        if _completes_line(lambda r, c: self._marks.get((r, c), EMPTY), i, j, player, self.k):
            print(f"Player {player} won")
            self.game_over = True
            return player
        if len(self._marks) == self.rows * self.cols:
            print("Draw")
            self.game_over = True
            return DRAW
        self.current_player = 3 - player
        return 0


# Follow-up: stronger computer player --------------------------------------------

def best_move(board: Board, k: int, player: int) -> Cell:
    """Return a cell with the best result for player when both sides play perfectly.

    A win beats a draw and a draw beats a loss. A faster win and a slower loss are better.
    Raises ValueError when the board is full or has more than MAX_PERFECT_CELLS empty cells.
    """
    _check_board(board, k)
    _check_int(player, 1, 2, "player")
    empty_count = len(_empty_cells(board))
    if not 1 <= empty_count <= MAX_PERFECT_CELLS:
        raise ValueError(f"the board needs 1 to {MAX_PERFECT_CELLS} empty cells")
    state = [list(row) for row in board]  # work on a copy
    memo: Dict[Tuple[Tuple[int, ...], ...], Tuple[int, Cell]] = {}

    def solve(to_move: int, empties: int) -> Tuple[int, Cell]:
        """Best (score, cell) for to_move. A win with e empty cells left scores +e."""
        key = tuple(map(tuple, state))  # the same position always has the same side to move
        if key in memo:
            return memo[key]
        win = _first_win(state, k, to_move)
        if win is not None:
            result = (empties, win)  # no later win can score more
        else:
            threat = _first_win(state, k, 3 - to_move)
            # Ignoring a threat loses on the next move, which is the worst score there is.
            options = [threat] if threat is not None else _empty_cells(state)
            result = (-empties - 1, options[0])
            for r, c in options:
                state[r][c] = to_move
                score = -solve(3 - to_move, empties - 1)[0] if empties > 1 else 0
                state[r][c] = EMPTY
                if score > result[0]:
                    result = (score, (r, c))
        memo[key] = result
        return result

    return solve(player, empty_count)[1]


if __name__ == "__main__":
    game = TicTacToe(3, 4, 3)
    for cell in [(0, 0), (0, 1), (1, 0), (1, 1), (2, 0)]:
        game.move(*cell)
