"""b066: count the atoms of each element in a chemical formula.

Grammar of the base problem:
    formula = unit, one or more times
    unit    = (name | "(" formula ")") [count]
    name    = one uppercase ASCII letter, then zero or more lowercase ones
    count   = a digit from 1 to 9, then zero or more digits

Malformed text raises ValueError. No function here recurses, so deep nesting
cannot hit Python's recursion limit.
"""

DIGITS = frozenset("0123456789")
LOWER = frozenset("abcdefghijklmnopqrstuvwxyz")
UPPER = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZ")

# Each closing bracket maps to the opening bracket that it needs.
ROUND_BRACKETS = {")": "("}
ALL_BRACKETS = {")": "(", "]": "[", "}": "{"}

MIDDLE_DOT = "\u00b7"


def count_atoms(formula: str) -> dict[str, int]:
    """Return the number of atoms of each element. Only () can form groups."""
    return _scan_from_right(formula, ROUND_BRACKETS)


def count_of_atoms(formula: str) -> str:
    """Return the counts as one string, such as "H2MgO2" for "Mg(OH)2"."""
    return format_counts(count_atoms(formula))


def format_counts(counts: dict[str, int]) -> str:
    """Join the names in sorted order and write only the counts above 1."""
    return "".join(
        name + (str(counts[name]) if counts[name] > 1 else "")
        for name in sorted(counts)
    )


def _scan_from_right(formula: str, brackets: dict[str, str]) -> dict[str, int]:
    """Count atoms in one right-to-left scan.

    A count stands to the right of the thing that it multiplies. Reading from
    the right therefore shows every multiplier before the atoms it applies to.
    """
    if not formula:
        raise ValueError("the formula is empty")
    openers = frozenset(brackets.values())
    counts: dict[str, int] = {}
    # One entry per open group: the opening bracket that must end the group,
    # and the product of the counts of this group and all groups around it.
    groups: list[tuple[str, int]] = [("", 1)]
    end = len(formula)  # formula[end:] has been read
    while end > 0:
        # Read the optional count. Afterwards it is formula[start:end].
        start = end
        while start > 0 and formula[start - 1] in DIGITS:
            start -= 1
        if start == 0:
            raise ValueError("the number at index 0 has nothing before it")
        has_count = start < end
        if has_count and formula[start] == "0":
            raise ValueError(f"the count at index {start} starts with zero")
        count = int(formula[start:end]) if has_count else 1

        # Read the unit, or the opening bracket, that ends just before start.
        here = start - 1
        char = formula[here]
        if char in brackets:
            groups.append((brackets[char], groups[-1][1] * count))
        elif char in openers:
            if has_count:
                raise ValueError(f"the number at index {start} follows a bracket")
            if groups[-1][0] != char:
                raise ValueError(f"unmatched {char!r} at index {here}")
            if formula[start] in brackets:
                raise ValueError(f"empty group at index {here}")
            groups.pop()
        else:
            while here >= 0 and formula[here] in LOWER:
                here -= 1
            if here < 0 or formula[here] not in UPPER:
                raise ValueError(f"expected an uppercase letter before index {here + 1}")
            name = formula[here:start]
            counts[name] = counts.get(name, 0) + groups[-1][1] * count
        end = here
    if len(groups) > 1:
        raise ValueError(f"{len(groups) - 1} closing bracket(s) have no partner")
    return counts


def count_atoms_stack(formula: str) -> dict[str, int]:
    """Return the same counts as count_atoms with a stack of count maps.

    This is the method that the source hints at. It reads from the left, and
    it merges a finished group into the group around it.
    """
    if not formula:
        raise ValueError("the formula is empty")
    maps: list[dict[str, int]] = [{}]
    index = 0
    while index < len(formula):
        char = formula[index]
        if char == "(":
            maps.append({})
            index += 1
        elif char == ")":
            if len(maps) == 1:
                raise ValueError(f"unmatched ')' at index {index}")
            group = maps.pop()
            if not group:
                raise ValueError(f"empty group ends at index {index}")
            count, index = _read_count(formula, index + 1)
            outer = maps[-1]
            for name, amount in group.items():
                outer[name] = outer.get(name, 0) + amount * count
        elif char in UPPER:
            start = index
            index += 1
            while index < len(formula) and formula[index] in LOWER:
                index += 1
            name = formula[start:index]
            count, index = _read_count(formula, index)
            maps[-1][name] = maps[-1].get(name, 0) + count
        else:
            raise ValueError(f"unexpected {char!r} at index {index}")
    if len(maps) > 1:
        raise ValueError(f"{len(maps) - 1} opening bracket(s) have no partner")
    return maps[0]


def _read_count(text: str, index: int) -> tuple[int, int]:
    """Read an optional count at index. Return it with the index after it."""
    start = index
    while index < len(text) and text[index] in DIGITS:
        index += 1
    if start == index:
        return 1, index
    if text[start] == "0":
        raise ValueError(f"the number at index {start} starts with zero")
    return int(text[start:index]), index


def count_atoms_mixed_brackets(formula: str) -> dict[str, int]:
    """Variant 1: groups can use (), [] or {}, and the kinds must match."""
    return _scan_from_right(formula, ALL_BRACKETS)


def count_atoms_hydrate(formula: str) -> dict[str, int]:
    """Variant 2: parts joined by a middle dot, each with a coefficient."""
    totals: dict[str, int] = {}
    for part in formula.split(MIDDLE_DOT):
        _add_term(totals, part)
    return totals


def _add_term(totals: dict[str, int], term: str) -> None:
    """Add the atoms of a term such as "5H2O" to totals."""
    coefficient, start = _read_count(term, 0)
    for name, amount in count_atoms(term[start:]).items():
        totals[name] = totals.get(name, 0) + coefficient * amount


def is_balanced(equation: str) -> bool:
    """Variant 3: say whether both sides of an equation hold the same atoms."""
    sides = equation.split("=")
    if len(sides) != 2:
        raise ValueError("an equation needs exactly one '='")
    totals: list[dict[str, int]] = []
    for side in sides:
        side_total: dict[str, int] = {}
        for term in side.split("+"):
            _add_term(side_total, term.strip(" "))
        totals.append(side_total)
    return totals[0] == totals[1]
