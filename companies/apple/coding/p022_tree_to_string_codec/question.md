# p022: Serialize and deserialize a tree, with a concurrent service follow-up

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** untagged | **Round:** technical phone screen | **Reported month:** Sep 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Sep 2026). The candidate's own account was three short sentences. It mentioned some opening talk about using LLMs, a core coding task, and complex concurrency under heavy reads and writes. More than ten days passed without news, and then a standard rejection came with no reason. The full statement below comes from the problem statement attached to that report, and the match between the two is not confirmed. The Assumptions section explains the mismatch.

## Problem

You are given the root of a binary tree whose nodes hold integers. Write two functions that move the tree into text and back.

- `serialize(root) -> str` turns the tree into one string.
- `deserialize(data: str) -> TreeNode | None` turns that string back into a tree.

The string must carry all the node values and the exact shape. Running `deserialize(serialize(root))` must therefore give a tree equal to the one you started with. The text has to show where a child is missing. In the interview the choice of format is yours. The tests in this bank use one fixed format, which the Constraints section defines.

## Examples

The first two examples come from the source.

1. The root is 1, and its children are 2 on the left and 3 on the right. Node 3 has children 4 and 5. One valid string is `"1,2,3,#,#,4,5,#,#,#,#"`, and reading it back restores the same tree.
2. The tree is empty, shown as `[]`. Its string is `"#"`, and reading it back gives the empty tree.

The next two examples are additions made for this bank.

3. The root is 1 and its only child is 2 on the left. The string is `"1,2,#,#,#"`.
4. The root is 1 and its only child is 2 on the right. The string is `"1,#,2,#,#"`, so the two one-child trees have different strings.

## Constraints

These limits come from the source.

- Each value is in $[-1000, 1000]$.
- The tree has at most $10^4$ nodes.
- Missing children must appear in the string.

The bank adds this output format so that the tests can compare strings.

- Tokens are separated by a comma, with no spaces.
- The tokens cover the tree level by level from the top, and left to right within a level.
- Each node gives its value. Each missing child of a node gives `#`. A missing child has no children of its own to list.

## Variants

- **N-ary tree:** A trend table lists LeetCode 428 for the same month, with only the keywords N-ary tree and serialization. No statement was available, so this version follows the standard form of that problem. Each node may have any number of children in a fixed order. Write `serialize_nary(root)` and `deserialize_nary(data)`. In the bank's format each node gives two tokens, its value and its number of children, in the same level order as above. The empty tree gives `#`. As an example made for this bank, a root 1 has children 3, 2 and 4, and node 3 has children 5 and 6. Its string is `"1,3,3,2,2,0,4,0,5,0,6,0"`.

## Follow-ups

The first follow-up comes from the source, and the source page shows no answer to it. The other three are likely extra questions added for this bank.

1. Many clients now read and write through this conversion service at the same time. How would you design the API and the storage layer? The design must be thread safe, keep good throughput, and never let a reader see data that is only partly written. The code exercise is a small in-memory `TreeStore` with `put` and `get`.
2. Could the string be shorter?
3. What changes when a tree is too large to hold in memory as one string?
4. How would you make the service safe against bad or hostile input?

## Assumptions

- **Which problem was asked:** The candidate named LeetCode 302, which is normally a grid problem about the smallest rectangle around black pixels. The attached statement is the binary tree problem, normally LeetCode 297. The trend table lists LeetCode 428. This entry takes the attached statement as the base problem and the table entry as the variant.
- **Missing parts:** The source gave no hint and no test cases, so nothing here comes from them.
- **Equal trees:** Two trees are equal when they have the same shape and the same value at each position. Object identity does not matter, and duplicate values are allowed.
- **Empty tree:** The root is `None`, and the string is exactly `#`. The empty string is invalid.
- **Trailing markers:** All `#` tokens at the end stay in the string. A string with too few or too many tokens raises `ValueError`.
- **Integer spelling:** Only the shortest ASCII form is valid. The reader rejects `+1`, `01`, `-0`, spaces, underscores and digits from other scripts with `ValueError`.
- **Value range:** Both ends, $-1000$ and $1000$, are valid. A value outside the range raises `ValueError` in both directions. A Boolean is not an integer here.
- **Node count:** The limit of $10^4$ is a promise about the input, and the code does not enforce it. A chain of $10^4$ nodes must work.
- **Tree input:** The input is a real tree with no cycle and no shared node. The code does not check this.
- **N-ary limits:** The value range is the same as in the base problem. The child count is a separate number, so it may be larger than 1000. A `None` inside a children list raises `ValueError`.
- **Store versions:** The first stored version of a key is 1, and each write adds 1. An optional expected version of 0 means that the key must not exist yet. A mismatch raises `VersionConflict` and changes nothing.
- **Store reads:** A key with no tree raises `KeyError`. A stored empty tree is a valid value and returns `None` as its root.
- **Store ownership:** The caller does not change a tree while `put` is running on it. Changes made after `put` returns do not affect the stored tree.
