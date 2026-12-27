"""f062: decide whether real play can reach a tic-tac-toe board.

A board is n by n. A cell is "X", "O" or a space for an empty cell.
A row can be a string such as "XO " or a list or tuple of single characters.
"""
from typing import Iterable, Iterator, List, Optional, Sequence, Set, Tuple

Board = Sequence[Sequence[str]]
Cell = Tuple[int, int]
X, O, EMPTY = "X", "O", " "


# Shared checks ----------------------------------------------------------------

def _check_row(row: Sequence[str], n: int) -> None:
    if len(row) != n:
        raise ValueError("board must be n by n with n >= 1")
    for cell in row:
        if cell not in (X, O, EMPTY):
            raise ValueError(f"unknown mark: {cell!r}")


def _check_board(board: Board) -> int:
    """Return n, or raise ValueError for a bad shape or an unknown mark."""
    n = len(board)
    if n == 0:
        raise ValueError("board must be n by n with n >= 1")
    for row in board:
        _check_row(row, n)
    return n


def _last_mover(x_count: int, o_count: int) -> Optional[str]:
    """Return who placed the last mark, or None when the counts are illegal.

    Equal counts mean that O moved last. The empty board also returns O. That is
    harmless, because an empty board holds no line.
    """
    if x_count == o_count:
        return O
    if x_count == o_count + 1:
        return X
    return None


def _count_marks(board: Board) -> Tuple[int, int]:
    x_count = sum(cell == X for row in board for cell in row)
    o_count = sum(cell == O for row in board for cell in row)
    return x_count, o_count


# Base problem -------------------------------------------------------------------

def is_reachable(board: Board) -> bool:
    """Return True when some legal game passes through this exact board.

    X moves first, players alternate, and play stops at the first win. A win is
    a whole row, a whole column or one of the two main diagonals.
    Raise ValueError for an empty or non-square board or an unknown mark.
    """
    n = _check_board(board)
    last = _last_mover(*_count_marks(board))
    if last is None:
        return False
    span = range(n)

    def won_lines(mark: str) -> Tuple[List[bool], List[bool], bool, bool]:
        return (
            [all(board[r][c] == mark for c in span) for r in span],
            [all(board[r][c] == mark for r in span) for c in span],
            all(board[i][i] == mark for i in span),
            all(board[i][n - 1 - i] == mark for i in span),
        )

    # The other player moved earlier, so a line of theirs would have ended play.
    rows, cols, diag, anti = won_lines(O if last == X else X)
    if any(rows) or any(cols) or diag or anti:
        return False

    # One final mark must finish every line that the last mover owns.
    rows, cols, diag, anti = won_lines(last)
    total = sum(rows) + sum(cols) + diag + anti
    if total == 0:
        return True
    return any(
        rows[r] + cols[c] + (diag and r == c) + (anti and r + c == n - 1) == total
        for r in span
        for c in span
    )


# Variant 1: k marks in a row ------------------------------------------------------

def _straight_paths(n: int) -> Iterator[List[Cell]]:
    """Yield every row, column and diagonal of the board as a list of cells."""
    for i in range(n):
        yield [(i, c) for c in range(n)]
        yield [(r, i) for r in range(n)]
    for d in range(-(n - 1), n):  # d = c - r
        yield [(r, r + d) for r in range(max(0, -d), min(n, n - d))]
    for s in range(2 * n - 1):  # s = r + c
        yield [(r, s - r) for r in range(max(0, s - n + 1), min(n, s + 1))]


def _finishing_cells(board: Board, mark: str, k: int) -> Optional[Set[Cell]]:
    """Return the cells whose removal leaves `mark` without k in a row.

    Return None when `mark` has no k in a row at all.
    """
    common: Optional[Set[Cell]] = None
    for path in _straight_paths(len(board)):
        start = 0
        for end in range(len(path) + 1):
            if end < len(path) and board[path[end][0]][path[end][1]] == mark:
                continue
            run = path[start:end]  # a maximal run of the mark
            start = end + 1
            extra = len(run) - k
            if extra >= 0:
                # The windows of length k start at 0..extra. Together they share
                # the positions extra..k-1, which is empty when the run is 2k or more.
                core = set(run[extra:k])
                common = core if common is None else common & core
    return common


def _check_k(k: int, n: int) -> None:
    if type(k) is not int or not 1 <= k <= n:
        raise ValueError(f"k must be an integer from 1 to {n}")


def is_reachable_k(board: Board, k: int) -> bool:
    """Return True when some legal game passes through this board, where k marks win.

    A win is k or more adjacent marks of one player in a row, a column or any
    diagonal. Raise ValueError unless k is an integer from 1 to n.
    """
    _check_k(k, _check_board(board))  # legal_move_order would accept k = None
    return legal_move_order(board, k) is not None


# Variant 2: show the game ----------------------------------------------------------

def legal_move_order(board: Board, k: Optional[int] = None) -> Optional[List[Cell]]:
    """Return the moves of one legal game that ends on this board, or None.

    The moves are (row, col) pairs in playing order, so X owns moves 0, 2, 4 and
    so on. Any legal order is accepted. The empty board gives an empty list.
    k is the number of marks in a row that wins, and None means k = n.
    """
    n = _check_board(board)
    if k is None:
        k = n
    _check_k(k, n)
    cells = {
        mark: [(r, c) for r in range(n) for c in range(n) if board[r][c] == mark]
        for mark in (X, O)
    }
    last = _last_mover(len(cells[X]), len(cells[O]))
    if last is None or _finishing_cells(board, O if last == X else X, k) is not None:
        return None
    finishing = _finishing_cells(board, last, k)
    if finishing is not None:
        if not finishing:
            return None
        final = min(finishing)
        cells[last].remove(final)
        cells[last].append(final)  # the winning mark goes last
    order: List[Cell] = []
    for i, x_cell in enumerate(cells[X]):
        order.append(x_cell)
        if i < len(cells[O]):
            order.append(cells[O][i])
    return order


# Follow-up: constant extra space -----------------------------------------------------

def is_reachable_constant_space(board: Board) -> bool:
    """Return the same answer as is_reachable without storage that grows with n."""
    n = _check_board(board)
    last = _last_mover(*_count_marks(board))
    if last is None:
        return False
    span = range(n)
    won_row = won_col = -1  # -1 means that the last mover owns no such line
    for i in span:
        for is_row in (True, False):
            mark = board[i][0] if is_row else board[0][i]
            if mark == EMPTY:
                continue
            if not all((board[i][j] if is_row else board[j][i]) == mark for j in span):
                continue
            if mark != last:
                return False
            if (won_row if is_row else won_col) != -1:
                return False  # two parallel lines share no cell
            if is_row:
                won_row = i
            else:
                won_col = i
    diag = board[0][0] != EMPTY and all(board[i][i] == board[0][0] for i in span)
    anti = board[0][n - 1] != EMPTY and all(
        board[i][n - 1 - i] == board[0][n - 1] for i in span
    )
    if (diag and board[0][0] != last) or (anti and board[0][n - 1] != last):
        return False
    return _lines_share_cell(n, won_row, won_col, diag, anti)


def _lines_share_cell(n: int, won_row: int, won_col: int, diag: bool, anti: bool) -> bool:
    """Return True when one cell lies on every won line, or when there is none."""
    return any(
        (won_row in (-1, r))
        and (won_col in (-1, c))
        and (not diag or r == c)
        and (not anti or r + c == n - 1)
        for r in (range(n) if won_row == -1 else (won_row,))
        for c in (range(n) if won_col == -1 else (won_col,))
    )


# Follow-up: rows arrive one at a time ---------------------------------------------------

def is_reachable_stream(rows: Iterable[Sequence[str]]) -> bool:
    """Return the same answer as is_reachable for rows that arrive top to bottom.

    Each row is read once and is not kept. The first row sets n. Raise ValueError
    when the number of rows is not n, when a row has another length, or when a
    mark is unknown.
    """
    n = seen = x_count = o_count = 0
    won_rows: List[Tuple[int, str]] = []  # at most two entries are kept per mark
    columns: List[str] = []  # the owner so far, or EMPTY once a column is mixed
    diag = anti = EMPTY
    for r, row in enumerate(rows):
        if r == 0:
            n = len(row)
            if n == 0:
                raise ValueError("board must be n by n with n >= 1")
        if r >= n:
            raise ValueError("board must be n by n with n >= 1")
        _check_row(row, n)
        seen += 1
        x_count += sum(cell == X for cell in row)
        o_count += sum(cell == O for cell in row)
        if r == 0:
            columns, diag, anti = list(row), row[0], row[n - 1]
        else:
            for c in range(n):
                if row[c] != columns[c]:
                    columns[c] = EMPTY
            if row[r] != diag:
                diag = EMPTY
            if row[n - 1 - r] != anti:
                anti = EMPTY
        if row[0] != EMPTY and all(cell == row[0] for cell in row):
            if sum(mark == row[0] for _, mark in won_rows) < 2:
                won_rows.append((r, row[0]))
    if seen == 0 or seen != n:
        raise ValueError("board must be n by n with n >= 1")

    last = _last_mover(x_count, o_count)
    if last is None:
        return False
    other = O if last == X else X
    if other in columns or other in (diag, anti) or any(m == other for _, m in won_rows):
        return False
    won_cols = [c for c in range(n) if columns[c] == last]
    if len(won_rows) > 1 or len(won_cols) > 1:
        return False
    return _lines_share_cell(
        n,
        won_rows[0][0] if won_rows else -1,
        won_cols[0] if won_cols else -1,
        diag == last,
        anti == last,
    )
