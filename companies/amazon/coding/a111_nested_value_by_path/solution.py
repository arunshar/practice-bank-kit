"""Read and write values inside nested dicts and lists by a path string."""

from typing import Any, List, Tuple, Union

# A step is a str for a map key and an int for a list position.
_Step = Union[str, int]

_DIGITS = frozenset("0123456789")
_SPECIAL = frozenset(".[]")
_ESCAPABLE = frozenset(".[]\\")
_MAX_INDEX_DIGITS = 18


def _read_index(path: str, pos: int) -> Tuple[int, int]:
    """Read digits at pos. Return the index and the position after them."""
    start = pos
    while pos < len(path) and path[pos] in _DIGITS:
        pos += 1
    text = path[start:pos]
    if not text:
        raise ValueError(f"expected an index at position {start}")
    if len(text) > 1 and text[0] == "0":
        raise ValueError(f"extra leading zero at position {start}")
    if len(text) > _MAX_INDEX_DIGITS:
        raise ValueError(f"index is too long at position {start}")
    return int(text), pos


def _read_quoted(path: str, pos: int) -> Tuple[str, int]:
    """Read a quoted key whose opening quote is at pos."""
    start = pos
    pos += 1
    chars: List[str] = []
    while pos < len(path):
        char = path[pos]
        if char == '"':
            return "".join(chars), pos + 1
        if char == "\\":
            pos += 1
            if pos == len(path) or path[pos] not in '"\\':
                raise ValueError(f"bad escape at position {pos - 1}")
            char = path[pos]
        chars.append(char)
        pos += 1
    raise ValueError(f"quote opened at position {start} is never closed")


def _read_name(path: str, pos: int, allow_escapes: bool) -> Tuple[str, int]:
    """Read one bare name at pos. Return it and the position after it."""
    start = pos
    chars: List[str] = []
    while pos < len(path) and path[pos] not in _SPECIAL:
        char = path[pos]
        if allow_escapes and char == "\\":
            pos += 1
            if pos == len(path) or path[pos] not in _ESCAPABLE:
                raise ValueError(f"bad escape at position {pos - 1}")
            char = path[pos]
        chars.append(char)
        pos += 1
    if pos == start:
        raise ValueError(f"expected a name at position {start}")
    return "".join(chars), pos


def _parse(path: str, allow_quotes: bool = False, allow_escapes: bool = False,
           allow_negative: bool = False) -> List[_Step]:
    """Turn the whole path into steps, or raise ValueError."""
    if not isinstance(path, str):
        raise ValueError("path must be a string")
    steps: List[_Step] = []
    pos = 0
    while pos < len(path):
        if path[pos] == "[":
            pos += 1
            step: _Step
            if allow_quotes and pos < len(path) and path[pos] == '"':
                step, pos = _read_quoted(path, pos)
            elif allow_negative and path.startswith("-", pos):
                step, pos = _read_index(path, pos + 1)
                if step == 0:
                    raise ValueError(f"minus zero at position {pos - 2}")
                step = -step
            else:
                step, pos = _read_index(path, pos)
            if pos == len(path) or path[pos] != "]":
                raise ValueError(f"expected ']' at position {pos}")
            pos += 1
            steps.append(step)
            continue

        # Every name except one at the very start needs a dot before it.
        if pos > 0:
            if path[pos] != ".":
                raise ValueError(f"expected '.' or '[' at position {pos}")
            pos += 1
        name, pos = _read_name(path, pos, allow_escapes)
        steps.append(name)
    return steps


def _walk(obj: Any, steps: List[_Step], default: Any) -> Any:
    """Follow the steps from obj. Return default at the first failed step."""
    current = obj
    for step in steps:
        if isinstance(step, str):
            # The membership test keeps a defaultdict from adding an entry.
            if not isinstance(current, dict) or step not in current:
                return default
        elif (not isinstance(current, list)
              or not -len(current) <= step < len(current)):
            # Only get_with_negative can produce a step below zero.
            return default
        current = current[step]
    return current


def get(obj: Any, path: str, default: Any = None) -> Any:
    """Return the value that path reaches inside obj.

    Names pick from dicts and bracketed indices pick from lists. Return
    default when the path is well formed but no such value exists. Return obj
    for an empty path. Raise ValueError when the path is malformed. Never
    change obj.
    """
    return _walk(obj, _parse(path), default)


def set_value(obj: Any, path: str, value: Any) -> None:
    """Return None after storing value at path inside obj, in place.

    Create missing dicts and lists along the way. An index equal to the length
    of a list appends. Raise IndexError for a larger index, TypeError when a
    step does not fit the container already there, and ValueError for an empty
    or malformed path. Leave obj unchanged when raising.
    """
    steps = _parse(path)
    if not steps:
        raise ValueError("an empty path has no place to store a value")

    # Walk the part that already exists. Stop at the container that changes.
    current = obj
    last = len(steps) - 1
    depth = 0
    while True:
        step = steps[depth]
        if isinstance(step, str):
            if not isinstance(current, dict):
                raise TypeError(f"step {depth} needs a dict")
            exists = step in current
        else:
            if not isinstance(current, list):
                raise TypeError(f"step {depth} needs a list")
            if step > len(current):
                raise IndexError(f"step {depth} would leave a gap in the list")
            exists = step < len(current)
        if depth == last or not exists:
            break
        current = current[step]
        depth += 1

    # Build the missing part from the inside out before touching obj, so that
    # an error here leaves obj as it was.
    new_part = value
    for later_step in reversed(steps[depth + 1:]):
        if isinstance(later_step, str):
            new_part = {later_step: new_part}
        elif later_step == 0:
            new_part = [new_part]
        else:
            raise IndexError("a new list must start at index 0")

    if isinstance(step, int) and step == len(current):
        current.append(new_part)
    else:
        current[step] = new_part


def get_quoted(obj: Any, path: str, default: Any = None) -> Any:
    """Return what get returns, and also accept quoted keys in brackets.

    A quoted key looks like ["x.y"] and may hold any character. A backslash
    comes before a double quote or a backslash that belongs to the key. Raise
    ValueError when the path is malformed.
    """
    return _walk(obj, _parse(path, allow_quotes=True), default)


def has(obj: Any, path: str) -> bool:
    """Return True when path reaches a value that exists inside obj.

    A stored None, 0, False or empty value exists. Raise ValueError when the
    path is malformed. Never change obj.
    """
    missing = object()
    return _walk(obj, _parse(path), missing) is not missing


def get_strict(obj: Any, path: str) -> Any:
    """Return the value that path reaches, and raise when there is none.

    Raise KeyError for a missing dict key, IndexError for a position past the
    end of a list, TypeError when a step does not fit the current value, and
    ValueError for a malformed path. Never change obj.
    """
    current = obj
    for depth, step in enumerate(_parse(path)):
        if isinstance(step, str):
            if not isinstance(current, dict):
                raise TypeError(f"step {depth} ({step!r}) needs a dict, "
                                f"found {type(current).__name__}")
            if step not in current:
                raise KeyError(f"step {depth}: no key {step!r}")
        else:
            if not isinstance(current, list):
                raise TypeError(f"step {depth} ([{step}]) needs a list, "
                                f"found {type(current).__name__}")
            if step >= len(current):
                raise IndexError(f"step {depth}: no position {step}")
        current = current[step]
    return current


def get_loose(obj: Any, path: str, default: Any = None) -> Any:
    """Return the value that path reaches, treating keys and positions alike.

    A name made of digits may pick from a list, and a bracketed number may pick
    the matching string key from a dict. Return default when no such value
    exists. Raise ValueError when the path is malformed. Never change obj.
    """
    current = obj
    for step in _parse(path):
        text = str(step)
        if isinstance(current, dict) and text in current:
            current = current[text]
        elif isinstance(current, list):
            # A name must look exactly like a bracketed number to count.
            canonical = (len(text) <= _MAX_INDEX_DIGITS
                         and set(text) <= _DIGITS
                         and (text == "0" or not text.startswith("0")))
            if not canonical or int(text) >= len(current):
                return default
            current = current[int(text)]
        else:
            return default
    return current


def get_escaped(obj: Any, path: str, default: Any = None) -> Any:
    """Return what get returns, and also accept a backslash inside a name.

    A backslash comes before a dot, a square bracket or a backslash that
    belongs to the key. Raise ValueError when the path is malformed.
    """
    return _walk(obj, _parse(path, allow_escapes=True), default)


def get_with_negative(obj: Any, path: str, default: Any = None) -> Any:
    """Return what get returns, and also accept positions counted from the end.

    The position [-1] is the last element of a list. Return default when the
    position is before the start. Raise ValueError when the path is malformed,
    which includes [-0].
    """
    return _walk(obj, _parse(path, allow_negative=True), default)
