"""Print a CSV of tasks and subtasks as a hierarchy.

The work is split into three stages: parse the CSV into rows, link every subtask
to its parent, and render the result as plain lines.
"""
from __future__ import annotations

import csv
import io
import sys
from collections import defaultdict
from dataclasses import dataclass
from typing import Iterable, Optional, TextIO

SUBTASK_FIRST = "subtask_first"  # date,subtask,subtask-id,parent-id,name,...
PARENT_FIRST = "parent_first"    # date,subtask,parent-id,subtask-id,name,...

MIN_COLUMNS = {"task": 4, "subtask": 5}


@dataclass(frozen=True)
class TaskRow:
    """One input row. parent_id is None for a task."""

    date: str
    row_id: str
    parent_id: Optional[str]
    name: str


# Connector for a middle child, connector for the last child, then the
# continuation text below a middle child and below the last child.
TreeStyle = tuple[str, str, str, str]
BOX_STYLE: TreeStyle = ("├─ ", "└─ ", "│  ", "   ")
SPACE_STYLE: TreeStyle = ("  ", "  ", "  ", "  ")


def _read_records(text: str) -> list[list[str]]:
    """Return the stripped cells of every non-blank line, after validating them."""
    source = io.StringIO(text.removeprefix("\ufeff"), newline=None)
    reader = csv.reader(source, skipinitialspace=True, strict=True)
    records: list[list[str]] = []
    try:
        for raw in reader:
            cells = [cell.strip() for cell in raw]
            if not cells or cells == [""]:
                continue
            _validate_record(cells, reader.line_num)
            records.append(cells)
    except csv.Error as error:
        raise ValueError(f"line {reader.line_num}: {error}") from error
    return records


def _validate_record(cells: list[str], line: int) -> None:
    """Raise ValueError unless the cells form a complete task or subtask row."""
    kind = cells[1] if len(cells) > 1 else ""
    if kind not in MIN_COLUMNS:
        raise ValueError(f"line {line}: unknown row type {kind!r}")
    needed = MIN_COLUMNS[kind]
    if len(cells) < needed:
        raise ValueError(f"line {line}: a {kind} row needs {needed} columns")
    if not all(cells[2:needed - 1]):
        raise ValueError(f"line {line}: a required column is empty")
    if any("\n" in cell for cell in cells[2:needed]):
        raise ValueError(f"line {line}: a required column contains a line break")


def parse_rows(text: str, layout: str = SUBTASK_FIRST) -> list[TaskRow]:
    """Parse the CSV text into rows, in input order."""
    if layout not in (SUBTASK_FIRST, PARENT_FIRST):
        raise ValueError(f"unknown layout {layout!r}")
    rows: list[TaskRow] = []
    for cells in _read_records(text):
        if cells[1] == "task":
            rows.append(TaskRow(cells[0], cells[2], None, cells[3]))
            continue
        if layout == SUBTASK_FIRST:
            row_id, parent_id = cells[2], cells[3]
        else:
            parent_id, row_id = cells[2], cells[3]
        rows.append(TaskRow(cells[0], row_id, parent_id, cells[4]))
    return rows


def _index_by_id(rows: Iterable[TaskRow]) -> dict[str, TaskRow]:
    """Map each ID to its row. IDs must be unique."""
    by_id: dict[str, TaskRow] = {}
    for row in rows:
        if row.row_id in by_id:
            raise ValueError(f"duplicate ID {row.row_id!r}")
        by_id[row.row_id] = row
    return by_id


def _label(row: TaskRow) -> str:
    return f"{row.row_id} - {row.name}"


def task_lines(text: str) -> list[str]:
    """Part 1: one "ID - name" line per task."""
    tasks = [row for row in parse_rows(text) if row.parent_id is None]
    return [_label(row) for row in _index_by_id(tasks).values()]


def grouped_lines(text: str, layout: str = SUBTASK_FIRST) -> list[str]:
    """Part 2: an "ID:" line per task, followed by its indented subtasks."""
    rows = list(_index_by_id(parse_rows(text, layout)).values())
    groups: dict[str, list[str]] = {
        row.row_id: [f"{row.row_id}:"] for row in rows if row.parent_id is None
    }
    for row in rows:
        if row.parent_id is None:
            continue
        if row.parent_id not in groups:
            raise ValueError(f"{row.row_id!r}: parent {row.parent_id!r} is not a task")
        groups[row.parent_id].append(f"  {_label(row)}")
    return [line for group in groups.values() for line in group]


def _link(
    by_id: dict[str, TaskRow], orphans: str
) -> tuple[list[TaskRow], dict[str, list[TaskRow]]]:
    """Return the root rows and a map from each parent ID to its child rows."""
    tasks: list[TaskRow] = []
    detached: list[TaskRow] = []
    children: dict[str, list[TaskRow]] = defaultdict(list)
    for row in by_id.values():
        if row.parent_id is None:
            tasks.append(row)
        elif row.parent_id in by_id:
            children[row.parent_id].append(row)
        elif orphans == "root":
            detached.append(row)
        else:
            raise ValueError(f"{row.row_id!r}: parent {row.parent_id!r} is missing")
    return tasks + detached, children


def tree_lines(
    text: str,
    layout: str = SUBTASK_FIRST,
    style: TreeStyle = BOX_STYLE,
    orphans: str = "error",
) -> list[str]:
    """Parts 3 and 4: one line per row, drawn as a tree of any depth."""
    if orphans not in ("error", "root"):
        raise ValueError(f"orphans must be 'error' or 'root', got {orphans!r}")
    middle, last, bar, gap = style
    by_id = _index_by_id(parse_rows(text, layout))
    roots, children = _link(by_id, orphans)
    if by_id and not roots:
        raise ValueError("the parent links form a loop")

    lines: list[str] = []
    # Each entry holds a row, the text before its label, and the prefix of its children.
    stack: list[tuple[TaskRow, str, str]] = [(root, "", "") for root in reversed(roots)]
    while stack:
        row, lead, prefix = stack.pop()
        lines.append(lead + _label(row))
        siblings = children.get(row.row_id, [])
        for position in range(len(siblings) - 1, -1, -1):
            if position == len(siblings) - 1:
                connector, continuation = last, gap
            else:
                connector, continuation = middle, bar
            stack.append((siblings[position], prefix + connector, prefix + continuation))
    return lines


def detect_layout(text: str) -> str:
    """Work out which subtask column holds the parent ID."""
    records = _read_records(text)
    task_ids = {cells[2] for cells in records if cells[1] == "task"}
    subtasks = [cells for cells in records if cells[1] == "subtask"]
    if not subtasks:
        return SUBTASK_FIRST
    parent_first = any(cells[2] in task_ids for cells in subtasks)
    subtask_first = any(cells[3] in task_ids for cells in subtasks)
    if parent_first == subtask_first:
        raise ValueError("cannot tell which column holds the parent ID")
    return PARENT_FIRST if parent_first else SUBTASK_FIRST


def print_tree(source: TextIO, target: TextIO, layout: str = SUBTASK_FIRST) -> None:
    """Read CSV rows from source and write the tree to target, one line per row."""
    lines = tree_lines(source.read(), layout)
    target.writelines(f"{line}\n" for line in lines)


if __name__ == "__main__":
    print_tree(sys.stdin, sys.stdout, sys.argv[1] if len(sys.argv) > 1 else SUBTASK_FIRST)
