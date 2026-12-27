# g015: Expression tree single-leaf mutation

**Metadata:** kind coding, topic trees, tries and linked lists, roles SWE, level L4, round onsite coding (45 minutes), source a reported Google interview (Sep 2026), mentions 1, difficulty medium.

## Problem

You are given the root of a boolean expression tree. Every internal node is an operator. AND, OR and XOR nodes have exactly two children, and a NOT node has exactly one child. Every leaf stores a single boolean value.

The value of the tree is found bottom-up. A leaf evaluates to its own value, and an operator node applies its operator to the values of its children.

Walk the leaves from left to right. For each leaf, flip its value for this one step only, and record the value of the root after the flip. Then put the leaf back to its original value before you move to the next leaf. Return the list of recorded root values, with one entry per leaf in left to right order.

## Examples

**Example 1:** The tree is `XOR(OR(False, True), AND(True, NOT(True)))`.

The original root value is True, because OR(False, True) is True, NOT(True) is False, AND(True, False) is False, and XOR(True, False) is True.

The four leaves, from left to right, are False, True, True and the True under the NOT.

| Flipped leaf | Change along the path | Root after flip |
|---|---|---|
| Leaf 0 (False to True) | OR(True, True) stays True | True |
| Leaf 1 (True to False) | OR becomes False, so XOR(False, False) is False | False |
| Leaf 2 (True to False) | AND(False, False) stays False | True |
| Leaf 3 (True to False) | NOT becomes True, AND becomes True, XOR(True, True) is False | False |

The expected output is `[True, False, True, False]`.

**Example 2:** A single leaf `True` gives `[False]`.

**Example 3:** `AND(False, False)` gives `[False, False]`, because neither single flip can make the AND true.

## Variants

**No parent pointer:** The node interface in the onsite had no parent pointer. You must build a parent map, or save the root-to-leaf paths, during your first evaluation pass.

**Expression-shaped input:** A harder version only shows the tree as an expression such as `XOR(OR(False, True), AND(True, NOT(True)))`. Full parsing may be out of scope, but you must still define a sensible TreeNode class for this form. The solution here also includes a small parser.

## Follow-ups

1. Avoid re-evaluating the whole tree for every leaf. Cache subtree values and recompute only the path from the flipped leaf up to the root.
2. Stop the upward walk early. Once a parent's value does not change, nothing above it can change, so the root keeps its old value.
3. **Extra practice (not in the report):** Can you get all answers in O(n) total time, even on a skewed tree where paths are long?
4. **Extra practice (not in the report):** What changes if the flips are permanent, so each query sees all earlier flips?
5. How do you store the temporary update state so that restoring a leaf is cheap and safe?

## Assumptions

- The tree is always valid. AND, OR and XOR have exactly two children, NOT has exactly one child, and the code still checks this and raises an error on a bad tree.
- XOR is strictly binary. It is not an n-ary parity gate.
- A NOT node stores its only child in the left slot.
- Left to right order of leaves is the order in which a normal left-first depth-first walk meets them.
- An empty tree returns an empty list, and a single leaf returns the negation of its value.
- Flips are temporary in the base problem. Every query starts from the original tree.
- The tree can be deep, so the code avoids recursion.
- In the expression form, names are case-insensitive, and leaves may be written as True/False, T/F or 1/0.
- The source preparation list was incomplete. Nothing in this entry depends on the missing part.
