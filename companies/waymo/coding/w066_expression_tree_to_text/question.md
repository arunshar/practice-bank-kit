# w066: Write an arithmetic expression tree as text with the fewest parentheses

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE (the report is from a simulation team) | **Level:** not stated | **Round:** onsite coding, 45 minutes | **Reported:** Apr 2026 (last asked 27 Apr 2026) | **Mentions:** 1 (frequency label: single report) | **Difficulty:** hard

**Source:** a reported Waymo interview (Apr 2026). The source gives the rules, several short examples and solving notes. It gives no limits and no fixed signature.

## Problem

An expression is stored as a binary tree. Each leaf is a variable. Each inner node is one of the operators `+`, `-`, `*` and `/`, and it has exactly two children.

Write the tree as ordinary text, with each operator between its two operands. A reader will parse the text with the usual rules. `*` and `/` bind tighter than `+` and `-`, and operators of the same strength group from the left.

The text must have the same value as the tree for all values of the variables. It does not have to parse back to a tree of the same shape. Use as few pairs of parentheses as possible.

The class `Node(value, left=None, right=None)` is given. Write `to_infix(root) -> str`.

## Examples

The first five rows and the two rows marked with a star come from the source. The other rows are mine. The left column shows the tree in a fully grouped form.

| Tree | `to_infix` | Reason |
|---|---|---|
| `((a + b) * c)` | `(a + b) * c` | `+` binds more loosely than `*`. |
| `(a - (b - c))` | `a - (b - c)` | Without the pair, the text would mean `(a - b) - c`. |
| `((a - b) - c)` | `a - b - c` | The usual grouping already gives this tree. |
| `(a / (b * c))` | `a / (b * c)` | Without the pair, `c` would multiply. |
| `(a / (b / c))` | `a / (b / c)` | Without the pair, `c` would divide. |
| `(a + (b + c))` * | `a + b + c` | The value is the same with either grouping. |
| `(a * (b / c))` * | `a * b / c` | The value is the same with either grouping. |
| `(a + (b * c))` | `a + b * c` | `*` already binds tighter. |
| `(a * (b - (c + d)))` | `a * (b - (c + d))` | Both pairs change the value. |
| `speed` | `speed` | A single leaf needs no pair. |

## Constraints

The source states no limits. I chose these.

- The tree has between 1 and 200000 nodes.
- The tree can be as deep as it has operators, for example a chain that leans to one side.

## Variants

Variant 1 comes from the source. The source names the two operators of variant 2 as follow-ups in senior loops, and it recommends the check behind variant 3. The signatures are mine.

1. **Same tree back:** The text must parse back to exactly the same tree. This matters for integer division, where `2 * (3 / 2)` and `2 * 3 / 2` differ. Write `to_infix_exact(root)`. The tree `(a + (b + c))` now gives `a + (b + c)`.
2. **Power and unary minus:** Add the operator `^`, which groups from the right, and a minus with one operand. Write `to_infix_extended(root)`, which must also give the same tree back. Examples of mine are `(a ^ b) ^ c`, `a ^ b ^ c` for a tree that leans right, `(-a) ^ b`, `-a ^ b` for the negative of a power, and `a ^ -b`.
3. **Read the text back:** Write `parse_infix(text)`, which returns the tree for text with all of these operators and with parentheses. You can then check your own writer.

## Follow-ups

The source mentions the topics of the first two. The others are likely ones that I chose.

1. Which result do you give when the division is an integer division, and why?
2. How do you check the writer without an answer key?
3. Can you prove that each pair is needed? Is the number of pairs really the smallest one?
4. What happens when the tree is very deep?
5. Do your texts still have the same value when the numbers are floating-point numbers?
6. How do you add a new operator, such as a comparison?

## Assumptions

- **Exact numbers:** `to_infix` assumes exact real or rational arithmetic. A value that is undefined because of a division by zero is undefined in both forms.
- **What may move:** The leaves and operators keep their left-to-right order, and no operator changes. Each pair goes around one whole subtree of the input. "Fewest" means the fewest among the texts of this kind. Follow-up 3 discusses a wider reading.
- **No algebra:** Two leaves with the same name count as unrelated, so the code does not simplify `a - (b - b)`.
- **Leaves:** The source has only variables. I also accept whole numbers. A leaf is an ASCII letter or underscore followed by letters, digits or underscores, or it is a run of the digits 0 to 9. A negative number is not a leaf.
- **Spaces:** One space stands on each side of an operator with two operands. The text has no other spaces.
- **Unary minus:** The source tells you to ask about it and does not say how tightly it binds. In variants 2 and 3 it is `Node("-", None, operand)`. It binds tighter than `*` and looser than `^`, as in Python. The base problem and variant 1 reject it.
- **Two minus signs:** The negative of a negative is written `--a`. This small language has no decrement operator.
- **Invalid trees:** A missing child, an unknown operator or a bad leaf raises `ValueError`.
- **Invalid text:** `parse_infix` allows spaces and tabs between parts. It raises `ValueError` for empty text and for text that is not one complete expression.
- **Input:** No function changes the tree.
