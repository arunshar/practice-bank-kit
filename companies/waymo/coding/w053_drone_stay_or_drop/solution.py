"""w053: give every drone a `stay` or `drop` command."""

from typing import Iterable, Iterator, Optional

Cell = tuple[int, int]

STAY = "stay"
DROP = "drop"
MODULUS = 1_000_000_007

_DIGITS = frozenset("0123456789")


def _checked(positions: Iterable[Cell]) -> list[Cell]:
    """Copy the cells into a list and reject bad or repeated cells."""
    cells: list[Cell] = []
    seen: set[Cell] = set()
    for item in positions:
        if not isinstance(item, (tuple, list)) or len(item) != 2:
            raise ValueError(f"not a (row, col) pair: {item!r}")
        row, col = item
        for value in (row, col):
            if not isinstance(value, int) or isinstance(value, bool):
                raise ValueError(f"not an integer coordinate: {value!r}")
        if (row, col) in seen:
            raise ValueError(f"repeated start cell: {(row, col)}")
        seen.add((row, col))
        cells.append((row, col))
    return cells


def _runs(cells: list[Cell]) -> Iterator[list[int]]:
    """Yield drone indices of each maximal block of touching drones in a row."""
    index = {cell: i for i, cell in enumerate(cells)}
    for row, col in cells:
        if (row, col - 1) in index:
            continue  # not the left end of its block
        run = []
        while (row, col) in index:
            run.append(index[(row, col)])
            col += 1
        yield run


def _droppable(cells: list[Cell]) -> list[bool]:
    """For each drone, say whether the drop rule lets it drop."""
    taken = set(cells)
    return [
        not any((r + 1, c + step) in taken for step in (-1, 0, 1))
        for r, c in cells
    ]


def _run_choices(run: list[int], free: list[bool]) -> list[list[int]]:
    """List the valid sets of dropping drones for one block.

    Neighbors in a block need different commands, so only the two
    alternating patterns can work. A pattern is valid when every drone
    that it drops is allowed to drop. A single drone gets "stay" and,
    when allowed, "drop".
    """
    if len(run) == 1:
        patterns = [[], run]
    else:
        patterns = [run[0::2], run[1::2]]
    return [group for group in patterns if all(free[i] for i in group)]


def _choices(cells: list[Cell]) -> Iterator[list[list[int]]]:
    free = _droppable(cells)
    for run in _runs(cells):
        yield _run_choices(run, free)


def can_assign(positions: Iterable[Cell]) -> bool:
    """Return True when some choice of commands satisfies both rules."""
    return all(_choices(_checked(positions)))


def plan_commands(positions: Iterable[Cell]) -> Optional[list[str]]:
    """Return one valid command per drone in input order, or None."""
    cells = _checked(positions)
    commands = [STAY] * len(cells)
    for options in _choices(cells):
        if not options:
            return None
        for i in options[0]:
            commands[i] = DROP
    return commands


def fewest_drops(positions: Iterable[Cell]) -> Optional[int]:
    """Return the smallest number of drops in a valid choice, or None."""
    total = 0
    for options in _choices(_checked(positions)):
        if not options:
            return None
        total += min(len(group) for group in options)
    return total


def count_assignments(positions: Iterable[Cell]) -> int:
    """Return the number of valid command lists, modulo MODULUS."""
    total = 1
    for options in _choices(_checked(positions)):
        total = total * len(options) % MODULUS
    return total


def _finish_order(graph: list[list[int]]) -> list[int]:
    """Return the nodes in depth-first finishing order, without recursion."""
    seen = [False] * len(graph)
    order: list[int] = []
    for start in range(len(graph)):
        if seen[start]:
            continue
        seen[start] = True
        stack = [(start, iter(graph[start]))]
        while stack:
            node, edges = stack[-1]
            for nxt in edges:
                if not seen[nxt]:
                    seen[nxt] = True
                    stack.append((nxt, iter(graph[nxt])))
                    break
            else:
                stack.pop()
                order.append(node)
    return order


def can_assign_without_drop_rule(positions: Iterable[Cell]) -> bool:
    """Return True when the final layout rule alone can be satisfied.

    Every drone may drop here, whatever starts below it.
    """
    cells = _checked(positions)
    index = {cell: i for i, cell in enumerate(cells)}
    # Node 2*i means "drone i stays" and node 2*i+1 means "drone i drops".
    graph: list[list[int]] = [[] for _ in range(2 * len(cells))]
    reverse: list[list[int]] = [[] for _ in range(2 * len(cells))]

    def imply(a: int, b: int) -> None:
        # Add "a implies b" together with its contrapositive.
        for u, v in ((a, b), (b ^ 1, a ^ 1)):
            graph[u].append(v)
            reverse[v].append(u)

    for i, (row, col) in enumerate(cells):
        right = index.get((row, col + 1))
        if right is not None:  # touching drones need different commands
            imply(2 * i, 2 * right + 1)
            imply(2 * i + 1, 2 * right)
        for step in (-1, 0, 1):
            below = index.get((row + 1, col + step))
            if below is not None:  # if the upper one drops, so must the lower
                imply(2 * i + 1, 2 * below + 1)

    # Label strongly connected components on the reversed graph.
    label = [-1] * len(graph)
    for count, root in enumerate(reversed(_finish_order(graph))):
        if label[root] != -1:
            continue
        label[root] = count
        todo = [root]
        while todo:
            node = todo.pop()
            for nxt in reverse[node]:
                if label[nxt] == -1:
                    label[nxt] = count
                    todo.append(nxt)
    return all(label[2 * i] != label[2 * i + 1] for i in range(len(cells)))


def _to_int(field: str) -> int:
    body = field[1:] if field.startswith("-") else field
    if not body or not set(body) <= _DIGITS:
        raise ValueError(f"not an integer: {field!r}")
    return int(field)


def solve_text(text: str) -> str:
    """Read "n" and then n lines "r c", and return "True" or "False"."""
    rows = [line.split() for line in text.rstrip().split("\n")]
    if len(rows[0]) != 1:
        raise ValueError("the first line must hold n")
    n = _to_int(rows[0][0])
    if n != len(rows) - 1:
        raise ValueError("the line count does not match n")
    if any(len(fields) != 2 for fields in rows[1:]):
        raise ValueError("each drone line must hold two integers")
    cells = [(_to_int(r), _to_int(c)) for r, c in rows[1:]]
    return str(can_assign(cells))
