"""Reference solution for m012: fewest bracket removals."""

from __future__ import annotations

_CLOSER_FOR = {"(": ")", "[": "]", "{": "}"}
_CLOSERS = frozenset(_CLOSER_FOR.values())


def min_remove(text: str) -> str:
    """Return a valid string left after deleting the fewest "(" and ")" from text.

    All other characters stay in place. Any answer with the fewest deletions is fine.
    """
    waiting: list[int] = []  # indices of "(" that have no partner yet
    removed: set[int] = set()
    for i, ch in enumerate(text):
        if ch == "(":
            waiting.append(i)
        elif ch == ")":
            if waiting:
                waiting.pop()
            else:
                removed.add(i)
    removed.update(waiting)
    return "".join(ch for i, ch in enumerate(text) if i not in removed)


def count_min_removals(text: str) -> int:
    """Return the fewest "(" and ")" deletions that make text valid."""
    waiting = 0
    bad_closers = 0
    for ch in text:
        if ch == "(":
            waiting += 1
        elif ch == ")":
            if waiting:
                waiting -= 1
            else:
                bad_closers += 1
    return waiting + bad_closers


def remove_by_reported_rule(text: str) -> str:
    """Return what the rule from variant 3 leaves of text, for (), [] and {}.

    A closing bracket stays only when its type matches the most recent opening
    bracket that is still waiting. Other closing brackets go, and so does every
    opening bracket that still waits at the end.
    """
    waiting: list[tuple[int, str]] = []  # (index, closer that would match it)
    removed: set[int] = set()
    for i, ch in enumerate(text):
        if ch in _CLOSER_FOR:
            waiting.append((i, _CLOSER_FOR[ch]))
        elif ch in _CLOSERS:
            if waiting and waiting[-1][1] == ch:
                waiting.pop()
            else:
                removed.add(i)
    removed.update(i for i, _ in waiting)
    return "".join(ch for i, ch in enumerate(text) if i not in removed)


def min_remove_multi(text: str) -> str:
    """Return a valid string left after deleting the fewest (), [] and {} brackets.

    Pairs must match in type and must not cross. All other characters stay in
    place. Any answer with the fewest deletions is fine.
    """
    brackets = [i for i, ch in enumerate(text) if ch in _CLOSER_FOR or ch in _CLOSERS]
    removed: set[int] = set()
    core = _uncancelled(text, brackets)
    while hopeless := _hopeless(text, core):
        # Without these brackets, more matching pairs can become neighbors.
        removed |= hopeless
        core = _uncancelled(text, [i for i in core if i not in hopeless])
    removed |= set(core) - _best_kept(text, core)
    return "".join(ch for i, ch in enumerate(text) if i not in removed)


def _uncancelled(text: str, brackets: list[int]) -> list[int]:
    """Cancel neighboring matching pairs repeatedly and return the other indices.

    A cancelled pair is safe to keep (solution.md has the argument). A closer
    that does not match stays on the stack and blocks what lies below it.
    """
    stack: list[int] = []
    for i in brackets:
        if stack and _CLOSER_FOR.get(text[stack[-1]]) == text[i]:
            stack.pop()
        else:
            stack.append(i)
    return stack


def _hopeless(text: str, core: list[int]) -> set[int]:
    """Return the indices in core that have no possible partner in core."""
    found: set[int] = set()
    openers_seen: set[str] = set()  # holds the closer that each opener needs
    for i in core:
        if text[i] in _CLOSER_FOR:
            openers_seen.add(_CLOSER_FOR[text[i]])
        elif text[i] not in openers_seen:
            found.add(i)
    closers_seen: set[str] = set()
    for i in reversed(core):
        if text[i] in _CLOSERS:
            closers_seen.add(text[i])
        elif _CLOSER_FOR[text[i]] not in closers_seen:
            found.add(i)
    return found


def _best_kept(text: str, core: list[int]) -> set[int]:
    """Return the indices from core that one largest valid selection keeps."""
    m = len(core)
    chars = [text[i] for i in core]
    # best[i][j] is the largest number of pairs inside chars[i:j].
    # partner[i][j] is the partner of i in one best choice, or -1 to delete i.
    best = [[0] * (m + 1) for _ in range(m + 2)]
    partner = [[-1] * (m + 1) for _ in range(m + 1)]
    for i in range(m - 1, -1, -1):
        want = _CLOSER_FOR.get(chars[i])
        matches = [k for k in range(i + 1, m) if chars[k] == want]
        for j in range(i + 1, m + 1):
            top, choice = best[i + 1][j], -1
            for k in matches:
                if k >= j:
                    break
                pairs = 1 + best[i + 1][k] + best[k + 1][j]
                if pairs > top:
                    top, choice = pairs, k
            best[i][j] = top
            partner[i][j] = choice

    # Walk the choices with an explicit list, so depth is not a concern.
    kept: set[int] = set()
    todo = [(0, m)]
    while todo:
        i, j = todo.pop()
        if i >= j:
            continue
        k = partner[i][j]
        if k == -1:
            todo.append((i + 1, j))
        else:
            kept.update((core[i], core[k]))
            todo.append((i + 1, k))
            todo.append((k + 1, j))
    return kept
