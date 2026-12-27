"""b030: tic-tac-toe game-over check on an n by n board.

game_over              scan a raw board                      O(n^2) time
game_over_after_move   raw board, last move, filled count    O(n) time
TicTacToe              counters kept between moves           O(1) expected time per move
no_line_can_be_won     early draw check on a raw board       O(n^2) time
wins_k_in_row          k marks in a row through one cell     O(n + k) time

A board cell is "X", "O", or empty. An empty cell is "", " " or None.
A row can be a list, a tuple or a string such as "XO ".
"""
from typing import Dict, Iterator, List, Optional, Sequence, Tuple

Cell = Optional[str]
Board = Sequence[Sequence[Cell]]
MARKS = ("X", "O")


def is_empty(cell: Cell) -> bool:
    return cell is None or cell in ("", " ")


def check_shape(board: Board) -> int:
    """Return n, or raise ValueError when the board is not n by n with n >= 1."""
    n = len(board)
    if n == 0 or any(len(row) != n for row in board):
        raise ValueError("board must be n by n with n >= 1")
    return n


def check_int(value: int, low: int, high: int, name: str) -> None:
    """Raise ValueError unless value is a plain int with low <= value <= high.

    Without this check, an index of -1 would silently read from the end of a list.
    """
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{name} must be an integer from {low} to {high}")


def winning_lines(board: Board, n: int) -> Iterator[List[Cell]]:
    """Yield the 2n + 2 lines that can win: rows, columns and two diagonals."""
    for r in range(n):
        yield [board[r][c] for c in range(n)]
    for c in range(n):
        yield [board[r][c] for r in range(n)]
    yield [board[i][i] for i in range(n)]
    yield [board[i][n - 1 - i] for i in range(n)]


# Base problem ---------------------------------------------------------------

def game_over(board: Board) -> bool:
    """True when a player owns a whole line or when no cell is empty."""
    n = check_shape(board)
    full = True
    for row in board:
        for cell in row:
            if is_empty(cell):
                full = False
            elif cell not in MARKS:
                raise ValueError(f"unknown mark: {cell!r}")
    if full:
        return True
    # A line is won when its first cell is a mark and every cell equals it.
    return any(
        line[0] in MARKS and all(cell == line[0] for cell in line)
        for line in winning_lines(board, n)
    )


# Variant: the last move is known --------------------------------------------

def game_over_after_move(board: Board, row: int, col: int, filled: int) -> bool:
    """Check the game after the mark at (row, col) was placed.

    The caller promises two things. The game was not over before this move, and
    `filled` is the number of occupied cells, including the new one.
    Only the lines through (row, col) are read, so the time is O(n).
    """
    n = check_shape(board)
    check_int(row, 0, n - 1, "row")
    check_int(col, 0, n - 1, "col")
    check_int(filled, 1, n * n, "filled")
    mark = board[row][col]
    if mark not in MARKS:
        raise ValueError("the last move must point to a cell that holds a mark")
    if filled == n * n:
        return True
    if all(board[row][c] == mark for c in range(n)):
        return True
    if all(board[r][col] == mark for r in range(n)):
        return True
    if row == col and all(board[i][i] == mark for i in range(n)):
        return True
    return row + col == n - 1 and all(
        board[i][n - 1 - i] == mark for i in range(n)
    )


# Variant: the stateful class ------------------------------------------------

class TicTacToe:
    """Players 1 and 2 place marks, and each move is checked in O(1) expected time.

    Every line keeps one signed sum. Player 1 adds +1 and player 2 adds -1.
    A line has n cells and each cell is used once, so its sum reaches +n or -n
    only when one player owns all n cells.
    """

    def __init__(self, n: int) -> None:
        if type(n) is not int or n < 1:
            raise ValueError("n must be an integer of at least 1")
        self.n = n
        self.winner = 0  # 0 means that nobody has won
        self._rows = [0] * n
        self._cols = [0] * n
        self._diag = 0
        self._anti = 0
        # A dict keeps insertion order, so it also serves as the move history.
        self._moves: Dict[Tuple[int, int], int] = {}

    def move(self, row: int, col: int, player: int) -> int:
        """Place a mark and return the winner: 0, 1 or 2.

        An illegal move raises ValueError and leaves the state unchanged.
        """
        check_int(row, 0, self.n - 1, "row")
        check_int(col, 0, self.n - 1, "col")
        check_int(player, 1, 2, "player")
        if self.is_over():
            raise ValueError("the game is already over")
        if (row, col) in self._moves:
            raise ValueError("the cell is already taken")
        self._moves[(row, col)] = player
        self._add(row, col, 1 if player == 1 else -1)
        # Only the lines through this cell changed, so only they can be complete.
        # A diagonal without this cell is also safe to test. It did not change,
        # and it was not complete before.
        sums = (self._rows[row], self._cols[col], self._diag, self._anti)
        if any(abs(total) == self.n for total in sums):
            self.winner = player
        return self.winner

    def is_over(self) -> bool:
        """True after a win or when every cell is taken."""
        return self.winner != 0 or len(self._moves) == self.n * self.n

    def undo(self) -> Tuple[int, int, int]:
        """Take back the last move in O(1) time and return (row, col, player)."""
        if not self._moves:
            raise ValueError("there is no move to undo")
        (row, col), player = self._moves.popitem()
        self._add(row, col, -1 if player == 1 else 1)
        # No move is accepted after a win, so nobody had won before this move.
        self.winner = 0
        return row, col, player

    def _add(self, row: int, col: int, step: int) -> None:
        self._rows[row] += step
        self._cols[col] += step
        if row == col:
            self._diag += step
        if row + col == self.n - 1:
            self._anti += step


# Practice follow-ups --------------------------------------------------------

def no_line_can_be_won(board: Board) -> bool:
    """True when every line already holds both marks, so nobody can win."""
    n = check_shape(board)
    for row in board:
        for cell in row:
            if not is_empty(cell) and cell not in MARKS:
                raise ValueError(f"unknown mark: {cell!r}")
    return all("X" in line and "O" in line for line in winning_lines(board, n))


def wins_k_in_row(board: Board, row: int, col: int, k: int) -> bool:
    """True when the mark at (row, col) is part of a run of k or more marks.

    A run is horizontal, vertical or along any diagonal direction.
    """
    n = check_shape(board)
    check_int(row, 0, n - 1, "row")
    check_int(col, 0, n - 1, "col")
    check_int(k, 1, n, "k")
    mark = board[row][col]
    if mark not in MARKS:
        raise ValueError("the last move must point to a cell that holds a mark")
    for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
        run = 1
        for sign in (1, -1):  # walk both ways from the new mark
            r, c = row + sign * dr, col + sign * dc
            while run < k and 0 <= r < n and 0 <= c < n and board[r][c] == mark:
                run += 1
                r, c = r + sign * dr, c + sign * dc
        if run >= k:
            return True
    return False
