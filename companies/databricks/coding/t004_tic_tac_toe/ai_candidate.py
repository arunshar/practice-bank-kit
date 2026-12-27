"""Generalized tic-tac-toe on an M x N board with K in a row.

The module provides the printed two-player game with an optional computer player,
the cell-choosing helpers behind that player, an early draw check, a sparse
version for very large boards, and an exhaustive search for tiny boards.

A board is a list of rows. A cell holds 0 (empty), 1 (player 1, X) or 2 (player 2, O).
"""
import random
from typing import Callable, Dict, List, Optional, Sequence, Tuple

Cell = Tuple[int, int]
Board = Sequence[Sequence[int]]

EMPTY = 0
DRAW = -1
MAX_PERFECT_CELLS = 12
AI_LEVELS = ("random", "basic", "perfect")

_DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))
_SYMBOLS = {0: " ", 1: "X", 2: "O"}


def _check_int(value: int, low: int, high: Optional[int], name: str) -> None:
    """Raise ValueError unless value is a plain int inside [low, high]."""
    if type(value) is not int or value < low or (high is not None and value > high):
        limit = f"at least {low}" if high is None else f"from {low} to {high}"
        raise ValueError(f"{name} must be an integer {limit}")


def _check_board(board: Board, k: int) -> None:
    """Raise ValueError unless board is a non-empty rectangle of valid marks."""
    _check_int(k, 2, None, "k")
    if not board or not board[0] or any(len(row) != len(board[0]) for row in board):
        raise ValueError("the board must be a non-empty rectangle")
    for row in board:
        for value in row:
            if type(value) is not int or value not in _SYMBOLS:
                raise ValueError("a cell must be 0, 1 or 2")


def _run_length(mark_at: Callable[[int, int], int], row: int, col: int,
                dr: int, dc: int, player: int) -> int:
    """Count player's consecutive marks that start next to (row, col)."""
    count = 0
    r, c = row + dr, col + dc
    while mark_at(r, c) == player:
        count += 1
        r, c = r + dr, c + dc
    return count


def _is_winning(mark_at: Callable[[int, int], int], row: int, col: int,
                player: int, k: int) -> bool:
    """Return True when player's mark at (row, col) is part of a line of k or more."""
    return any(
        1 + _run_length(mark_at, row, col, dr, dc, player)
        + _run_length(mark_at, row, col, -dr, -dc, player) >= k
        for dr, dc in _DIRECTIONS
    )


def _reader(board: Board) -> Callable[[int, int], int]:
    """Return a lookup that treats cells outside the board as empty."""
    rows, cols = len(board), len(board[0])

    def mark_at(r: int, c: int) -> int:
        return board[r][c] if 0 <= r < rows and 0 <= c < cols else EMPTY

    return mark_at


def _empty_cells(board: Board) -> List[Cell]:
    return [(r, c) for r, row in enumerate(board) for c, value in enumerate(row) if value == EMPTY]


def _first_win(board: Board, k: int, player: int) -> Optional[Cell]:
    mark_at = _reader(board)
    for r, c in _empty_cells(board):
        if _is_winning(mark_at, r, c, player, k):
            return r, c
    return None


class TicTacToe:
    """M x N tic-tac-toe with K in a row. With is_ai=True, player 2 is the computer."""

    def __init__(self, rows: int, cols: int, k: int, is_ai: bool = False,
                 ai_level: str = "basic", rng: Optional[random.Random] = None) -> None:
        _check_int(rows, 2, None, "rows")
        _check_int(cols, 2, None, "cols")
        _check_int(k, 2, None, "k")
        if ai_level not in AI_LEVELS:
            raise ValueError("ai_level must be 'random', 'basic' or 'perfect'")
        if is_ai and ai_level == "perfect" and rows * cols > MAX_PERFECT_CELLS:
            raise ValueError("the perfect player only handles tiny boards")
        self.rows, self.cols, self.k = rows, cols, k
        self.is_ai, self.ai_level = is_ai, ai_level
        self.board = [[EMPTY] * cols for _ in range(rows)]
        self.current_player = 1
        self.game_over = False
        self._rng = rng if rng is not None else random.Random()
        self._empty_left = rows * cols

    def move(self, i: int, j: int) -> int:
        """Play the current player's mark at (i, j), then the computer's reply if enabled.

        Returns 1 or 2 for a winner, DRAW for a draw, and 0 while the game continues.
        """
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
        """Alias for move(i, j)."""
        return self.move(i, j)

    def _place(self, i: int, j: int) -> int:
        """Write the current mark, print the board, and report the state of the game."""
        player = self.current_player
        self.board[i][j] = player
        self._empty_left -= 1
        self._print_board()

        if self._empty_left == 0:
            print("Draw")
            self.game_over = True
            return DRAW
        if _is_winning(_reader(self.board), i, j, player, self.k):
            print(f"Player {player} won")
            self.game_over = True
            return player

        self.current_player = 3 - player
        return 0

    def _computer_turn(self) -> int:
        """Choose a cell for the configured level, announce it, and play it."""
        me = self.current_player
        human = 3 - me
        print(f"AI (Player {me}) is thinking...")
        action = "plays"
        if self.ai_level == "random":
            r, c = choose_random_cell(self.board, self._rng)
        elif self.ai_level == "perfect":
            r, c = best_move(self.board, self.k, me)
        else:
            r, c = choose_basic_cell(self.board, self.k, me, self._rng)
            mark_at = _reader(self.board)
            if (_is_winning(mark_at, r, c, human, self.k)
                    and not _is_winning(mark_at, r, c, me, self.k)):
                action = "blocks"
        print(f"AI {action} at ({r}, {c})")
        return self._place(r, c)

    def _print_board(self) -> None:
        print("Board:")
        for row in self.board:
            print("|" + "|".join(f" {_SYMBOLS[value]} " for value in row) + "|")


def find_winning_cell(board: Board, k: int, player: int) -> Optional[Cell]:
    """Return the first empty cell, row by row, where player wins at once, or None."""
    _check_board(board, k)
    _check_int(player, 1, 2, "player")
    return _first_win(board, k, player)


def choose_random_cell(board: Board, rng: random.Random) -> Cell:
    """Return a uniformly random empty cell. Raises ValueError when the board is full."""
    _check_board(board, 2)
    empty = _empty_cells(board)
    if not empty:
        raise ValueError("the board is full")
    return rng.choice(empty)


def choose_basic_cell(board: Board, k: int, player: int, rng: random.Random) -> Cell:
    """Return a winning cell, else a cell that blocks the opponent, else a random empty cell."""
    for candidate in (player, 3 - player):
        cell = find_winning_cell(board, k, candidate)
        if cell is not None:
            return cell
    return choose_random_cell(board, rng)


def win_still_possible(board: Board, k: int) -> bool:
    """Return True when some k cells in a line hold no mark of one of the players.

    For each player, the scan keeps the length of the open run that ends at each
    cell in each direction, so the whole check takes O(M N) time.
    """
    _check_board(board, k)
    last_row, last_col = len(board) - 1, len(board[0]) - 1
    for player in (1, 2):
        opponent = 3 - player
        runs: Dict[Tuple[int, int, int], int] = {}
        for r in range(last_row + 1):
            for c in range(last_col + 1):
                if board[r][c] == opponent:
                    continue
                for d, (dr, dc) in enumerate(_DIRECTIONS):
                    pr, pc = r - dr, c - dc
                    length = 1
                    if pr >= 0 and 0 <= pc < last_col:
                        length += runs.get((pr, pc, d), 0)
                    if length >= k:
                        return True
                    runs[r, c, d] = length
    return False


class LargeTicTacToe:
    """Two-player game for very large boards. Only played cells use memory."""

    def __init__(self, rows: int, cols: int, k: int) -> None:
        _check_int(rows, 2, None, "rows")
        _check_int(cols, 2, None, "cols")
        _check_int(k, 2, None, "k")
        self.rows, self.cols, self.k = rows, cols, k
        self.current_player = 1
        self.game_over = False
        self._marks: Dict[Cell, int] = {}

    def cell(self, i: int, j: int) -> int:
        """Return 0, 1 or 2 for the mark at row i and column j."""
        _check_int(i, 0, self.rows - 1, "row")
        _check_int(j, 0, self.cols - 1, "column")
        return self._mark_at(i, j)

    def move(self, i: int, j: int) -> int:
        """Return 1 or 2 for a winner, DRAW for a draw, and 0 while the game continues."""
        if self.game_over:
            raise ValueError("the game is over")
        if self.cell(i, j) != EMPTY:
            raise ValueError("the cell is taken")
        player = self.current_player
        self._marks[i, j] = player
        if _is_winning(self._mark_at, i, j, player, self.k):
            print(f"Player {player} won")
            self.game_over = True
            return player
        if len(self._marks) == self.rows * self.cols:
            print("Draw")
            self.game_over = True
            return DRAW
        self.current_player = 3 - player
        return 0

    def _mark_at(self, r: int, c: int) -> int:
        return self._marks.get((r, c), EMPTY)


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
    state = [list(row) for row in board]
    memo: Dict[Tuple[Tuple[int, ...], ...], Tuple[int, Cell]] = {}

    def solve(to_move: int, empties: int) -> Tuple[int, Cell]:
        """Return (score, cell) for to_move. A win with e empty cells left scores e."""
        key = tuple(map(tuple, state))
        if key in memo:
            return memo[key]
        win = _first_win(state, k, to_move)
        if win is not None:
            memo[key] = (empties, win)
            return memo[key]
        threat = _first_win(state, k, 3 - to_move)
        options = [threat] if threat is not None else _empty_cells(state)
        best = (-empties - 1, options[0])
        for r, c in options:
            state[r][c] = to_move
            score = -solve(3 - to_move, empties - 1)[0] if empties > 1 else 0
            state[r][c] = EMPTY
            if score > best[0]:
                best = (score, (r, c))
        memo[key] = best
        return best

    return solve(player, empty_count)[1]
