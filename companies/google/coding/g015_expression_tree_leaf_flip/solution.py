"""g015: Expression tree single-leaf mutation.

A boolean expression tree has AND, OR and XOR nodes with two children, NOT
nodes with one child, and leaves that hold a bool. For each leaf in left to
right order, flip it for the moment and report the new root value.

Three solvers are given:
  flip_results_brute       re-evaluates the whole tree per flip, O(n * L).
  flip_results_path        caches subtree values, walks up from the flipped
                           leaf with a parent map and stops early when a value
                           does not change. This is the answer most
                           interviewers expect.
  flip_results             one bottom-up pass plus one top-down "sensitivity"
                           pass, O(n) total. This is the optimal answer.

Variants and follow-ups:
  parse_expression         builds a tree from text such as
                           "XOR(OR(False, True), AND(True, NOT(True)))".
  DynamicBooleanTree       keeps flips permanent and answers the root value
                           after each one, with early-stop path updates.

All traversals are iterative, so deep (skewed) trees do not hit Python's
recursion limit.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

BINARY_OPS = ("AND", "OR", "XOR")
UNARY_OPS = ("NOT",)
LEAF = "LEAF"


class Node:
    """One node of a boolean expression tree.

    op is "AND", "OR", "XOR", "NOT" or "LEAF". A NOT node keeps its only child
    in `left`. A leaf keeps its bool in `value`. There is no parent pointer,
    which matches the onsite interface.
    """

    __slots__ = ("op", "left", "right", "value")

    def __init__(
        self,
        op: str,
        left: Optional["Node"] = None,
        right: Optional["Node"] = None,
        value: bool = False,
    ) -> None:
        self.op = op.upper()
        self.left = left
        self.right = right
        self.value = bool(value)

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        if self.op == LEAF:
            return f"Leaf({self.value})"
        if self.op == "NOT":
            return f"NOT({self.left!r})"
        return f"{self.op}({self.left!r}, {self.right!r})"


# Small constructors keep tests and examples readable.
def leaf(v: bool) -> Node:
    return Node(LEAF, value=v)


def AND(a: Node, b: Node) -> Node:
    return Node("AND", a, b)


def OR(a: Node, b: Node) -> Node:
    return Node("OR", a, b)


def XOR(a: Node, b: Node) -> Node:
    return Node("XOR", a, b)


def NOT(a: Node) -> Node:
    return Node("NOT", a)


def _apply(op: str, a: bool, b: bool) -> bool:
    """Apply a binary operator, or NOT when op is "NOT" (b is ignored)."""
    if op == "AND":
        return a and b
    if op == "OR":
        return a or b
    if op == "XOR":
        return a != b
    if op == "NOT":
        return not a
    raise ValueError(f"unknown operator {op!r}")


def validate(root: Optional[Node]) -> None:
    """Raise ValueError if any node has the wrong number of children."""
    stack = [root] if root is not None else []
    while stack:
        node = stack.pop()
        if node.op == LEAF:
            if node.left is not None or node.right is not None:
                raise ValueError("a leaf must have no children")
        elif node.op in UNARY_OPS:
            if node.left is None or node.right is not None:
                raise ValueError("NOT must have exactly one child, in left")
            stack.append(node.left)
        elif node.op in BINARY_OPS:
            if node.left is None or node.right is None:
                raise ValueError(f"{node.op} must have two children")
            stack.append(node.left)
            stack.append(node.right)
        else:
            raise ValueError(f"unknown operator {node.op!r}")


def _postorder(root: Node) -> List[Node]:
    """Return nodes so that every child comes before its parent."""
    order: List[Node] = []
    stack = [root]
    while stack:
        node = stack.pop()
        order.append(node)
        if node.left is not None:
            stack.append(node.left)
        if node.right is not None:
            stack.append(node.right)
    order.reverse()  # reversed (node, right, left) preorder is a valid postorder
    return order


def _leaves_left_to_right(root: Node) -> List[Node]:
    """Return leaves in left to right order with an iterative preorder walk."""
    out: List[Node] = []
    stack = [root]
    while stack:
        node = stack.pop()
        if node.op == LEAF:
            out.append(node)
            continue
        if node.right is not None:
            stack.append(node.right)
        if node.left is not None:
            stack.append(node.left)
    return out


def _evaluate_all(root: Node) -> Dict[int, bool]:
    """Compute the value of every subtree, keyed by id(node)."""
    val: Dict[int, bool] = {}
    for node in _postorder(root):
        if node.op == LEAF:
            val[id(node)] = node.value
        elif node.op == "NOT":
            val[id(node)] = not val[id(node.left)]
        else:
            val[id(node)] = _apply(node.op, val[id(node.left)], val[id(node.right)])
    return val


def evaluate(root: Optional[Node]) -> Optional[bool]:
    """Return the root value, or None for an empty tree."""
    if root is None:
        return None
    validate(root)
    return _evaluate_all(root)[id(root)]


# ---------------------------------------------------------------------------
# Brute force: flip, re-evaluate everything, restore.
# ---------------------------------------------------------------------------
def flip_results_brute(root: Optional[Node]) -> List[bool]:
    if root is None:
        return []
    validate(root)
    out: List[bool] = []
    for lf in _leaves_left_to_right(root):
        lf.value = not lf.value
        out.append(_evaluate_all(root)[id(root)])
        lf.value = not lf.value  # restore before the next leaf
    return out


# ---------------------------------------------------------------------------
# Expected answer: cached values + parent map + early-stop path recompute.
# ---------------------------------------------------------------------------
def _parent_map(root: Node) -> Dict[int, Optional[Node]]:
    """Map id(child) to its parent. This replaces the missing parent pointer."""
    parent: Dict[int, Optional[Node]] = {id(root): None}
    stack = [root]
    while stack:
        node = stack.pop()
        for child in (node.left, node.right):
            if child is not None:
                parent[id(child)] = node
                stack.append(child)
    return parent


def _node_value(node: Node, val: Dict[int, bool], override: Dict[int, bool]) -> bool:
    """Read a cached value, preferring the temporary override layer."""
    key = id(node)
    return override[key] if key in override else val[key]


def flip_results_path(root: Optional[Node]) -> List[bool]:
    """Recompute only the leaf-to-root path, and stop once a value is unchanged.

    Temporary new values live in a small `override` dict, so restoring a leaf
    means throwing that dict away. The cache itself is never mutated.
    """
    if root is None:
        return []
    validate(root)
    val = _evaluate_all(root)
    parent = _parent_map(root)
    base = val[id(root)]
    out: List[bool] = []
    for lf in _leaves_left_to_right(root):
        override: Dict[int, bool] = {id(lf): not val[id(lf)]}
        node = lf
        changed_root = True
        while True:
            par = parent[id(node)]
            if par is None:
                break  # node is the root and its value changed
            if par.op == "NOT":
                new = not _node_value(par.left, val, override)
            else:
                new = _apply(
                    par.op,
                    _node_value(par.left, val, override),
                    _node_value(par.right, val, override),
                )
            if new == val[id(par)]:
                changed_root = False  # early stop: nothing above can change
                break
            override[id(par)] = new
            node = par
        out.append((not base) if changed_root else base)
    return out


# ---------------------------------------------------------------------------
# Optimal: one value pass plus one top-down sensitivity pass, O(n) total.
# ---------------------------------------------------------------------------
def flip_results(root: Optional[Node]) -> List[bool]:
    """Return the root value after each single-leaf flip, in O(n) total.

    Key fact: flipping one input of a gate flips its output exactly when
      AND: the other input is True,
      OR:  the other input is False,
      XOR and NOT: always.
    A leaf flip reaches the root exactly when every edge on its path passes
    the flip upward. So sens(child) = sens(parent) and passes(parent, child),
    with sens(root) = True, and the answer for a leaf is base XOR sens(leaf).
    """
    if root is None:
        return []
    validate(root)
    val = _evaluate_all(root)
    base = val[id(root)]
    out: List[bool] = []
    # Preorder with left pushed last, so leaves pop in left to right order.
    stack: List[Tuple[Node, bool]] = [(root, True)]
    while stack:
        node, sens = stack.pop()
        if node.op == LEAF:
            out.append(base != sens)
            continue
        if node.op == "NOT":
            stack.append((node.left, sens))
            continue
        lv, rv = val[id(node.left)], val[id(node.right)]
        if node.op == "AND":
            pass_left, pass_right = rv, lv
        elif node.op == "OR":
            pass_left, pass_right = not rv, not lv
        else:  # XOR
            pass_left = pass_right = True
        stack.append((node.right, sens and pass_right))
        stack.append((node.left, sens and pass_left))
    return out


# ---------------------------------------------------------------------------
# Variant: build the tree from an expression string.
# ---------------------------------------------------------------------------
_TRUE = {"TRUE", "T", "1"}
_FALSE = {"FALSE", "F", "0"}


def _tokenize(text: str) -> List[str]:
    tokens: List[str] = []
    i = 0
    while i < len(text):
        ch = text[i]
        if ch.isspace():
            i += 1
        elif ch in "(),":
            tokens.append(ch)
            i += 1
        elif ch.isalnum() or ch == "_":
            j = i
            while j < len(text) and (text[j].isalnum() or text[j] == "_"):
                j += 1
            tokens.append(text[i:j].upper())
            i = j
        else:
            raise ValueError(f"unexpected character {ch!r} at {i}")
    return tokens


def parse_expression(text: str) -> Optional[Node]:
    """Parse text like "XOR(OR(False, True), AND(True, NOT(True)))".

    Names are case-insensitive. Leaves accept True/False, T/F and 1/0.
    Returns None for blank input. Uses an explicit stack, not recursion.
    """
    tokens = _tokenize(text)
    if not tokens:
        return None
    # Each frame is [op, children_so_far]. A sentinel frame collects the root.
    frames: List[List] = [["ROOT", []]]
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok in _TRUE or tok in _FALSE:
            frames[-1][1].append(leaf(tok in _TRUE))
            i += 1
        elif tok in BINARY_OPS or tok in UNARY_OPS:
            if i + 1 >= len(tokens) or tokens[i + 1] != "(":
                raise ValueError(f"expected '(' after {tok}")
            frames.append([tok, []])
            i += 2
        elif tok == ",":
            if len(frames) == 1 or not frames[-1][1]:
                raise ValueError("misplaced ','")
            i += 1
        elif tok == ")":
            if len(frames) == 1:
                raise ValueError("unbalanced ')'")
            op, kids = frames.pop()
            need = 1 if op in UNARY_OPS else 2
            if len(kids) != need:
                raise ValueError(f"{op} needs {need} argument(s), got {len(kids)}")
            node = Node(op, kids[0], kids[1] if need == 2 else None)
            frames[-1][1].append(node)
            i += 1
        else:
            raise ValueError(f"unknown token {tok!r}")
    if len(frames) != 1:
        raise ValueError("missing ')'")
    roots = frames[0][1]
    if len(roots) != 1:
        raise ValueError("expected exactly one top-level expression")
    return roots[0]


def flip_results_from_string(text: str) -> List[bool]:
    return flip_results(parse_expression(text))


# ---------------------------------------------------------------------------
# Follow-up: permanent flips with a root query after each one.
# ---------------------------------------------------------------------------
class DynamicBooleanTree:
    """Keep flips permanent. flip(i) toggles leaf i and returns the new root.

    Each flip walks up from the leaf and stops as soon as a node's value does
    not change. The cost is O(depth) in the worst case.
    """

    def __init__(self, root: Node) -> None:
        validate(root)
        self.root = root
        self.val = _evaluate_all(root)
        self.parent = _parent_map(root)
        self.leaves = _leaves_left_to_right(root)

    def root_value(self) -> bool:
        return self.val[id(self.root)]

    def flip(self, i: int) -> bool:
        lf = self.leaves[i]
        lf.value = not lf.value
        self.val[id(lf)] = lf.value
        node = lf
        while True:
            par = self.parent[id(node)]
            if par is None:
                break
            if par.op == "NOT":
                new = not self.val[id(par.left)]
            else:
                new = _apply(par.op, self.val[id(par.left)], self.val[id(par.right)])
            if new == self.val[id(par)]:
                break
            self.val[id(par)] = new
            node = par
        return self.root_value()
