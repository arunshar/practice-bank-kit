"""Reference solution for m045: fewest insertions to make parentheses valid."""

from __future__ import annotations

_CLOSER_FOR = {"(": ")", "[": "]", "{": "}"}
_ALL_BRACKETS = "()[]{}"


def _unexpected(ch: str) -> ValueError:
    return ValueError(f"unexpected character: {ch!r}")


def min_insertions(text: str) -> int:
    """Return the fewest "(" and ")" insertions that make text valid.

    Raise ValueError if text holds any character other than "(" and ")".
    """
    waiting = 0  # "(" that have no partner yet
    inserted = 0  # "(" added for a ")" that had no partner
    for ch in text:
        if ch == "(":
            waiting += 1
        elif ch == ")":
            if waiting:
                waiting -= 1
            else:
                inserted += 1
        else:
            raise _unexpected(ch)
    return inserted + waiting


def repair(text: str) -> str:
    """Return a valid string made from text with the fewest insertions.

    The characters of text keep their order. Any answer with the fewest
    insertions is fine. Raise ValueError if text holds any character other
    than "(" and ")".
    """
    waiting = 0
    out: list[str] = []
    for ch in text:
        if ch == "(":
            waiting += 1
        elif ch == ")":
            if waiting:
                waiting -= 1
            else:
                out.append("(")  # give this ")" a partner right before it
        else:
            raise _unexpected(ch)
        out.append(ch)
    out.append(")" * waiting)
    return "".join(out)


def min_insertions_double_close(text: str) -> int:
    """Return the fewest insertions when each "(" needs two touching ")".

    Each inserted character counts as one. Raise ValueError if text holds any
    character other than "(" and ")".
    """
    owed = 0  # ")" still needed; an odd value means half a "))" was read
    inserted = 0
    for ch in text:
        if ch == "(":
            if owed % 2 == 1:
                # A "(" may not split a "))", so finish that pair first.
                inserted += 1
                owed -= 1
            owed += 2
        elif ch == ")":
            if owed == 0:
                inserted += 1  # add the missing "("
                owed = 2
            owed -= 1
        else:
            raise _unexpected(ch)
    return inserted + owed


def min_insertions_multi(text: str) -> int:
    """Return the fewest insertions that make text valid for (), [] and {}.

    Pairs must match in type and must not cross. Raise ValueError if text
    holds any character other than these six brackets.
    """
    for ch in text:
        if ch not in _ALL_BRACKETS:
            raise _unexpected(ch)

    n = len(text)
    # cost[i][j] is the answer for text[i:j]. Empty slices cost 0.
    cost = [[0] * (n + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        want = _CLOSER_FOR.get(text[i])  # None when text[i] is a closer
        partners = [k for k in range(i + 1, n) if text[k] == want]
        for j in range(i + 1, n + 1):
            best = 1 + cost[i + 1][j]  # text[i] gets an inserted partner
            for k in partners:
                if k >= j:
                    break
                best = min(best, cost[i + 1][k] + cost[k + 1][j])
            cost[i][j] = best
    return cost[0][n]
