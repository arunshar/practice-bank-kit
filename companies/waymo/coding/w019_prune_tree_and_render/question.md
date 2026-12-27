# w019: Prune an n-ary tree and render it

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** Frontend SWE | **Level:** senior | **Round:** phone screen with two linked parts | **Reported month:** Jul 2026 (the interview was in Apr to Jun 2026) | **Mentions:** 1

**Source:** a reported Waymo interview (Jul 2026). The candidate gave a short summary from memory and did not recall every detail. The input format, the limits and the text output come from a written practice version of the same problem.

## Problem

You have a tree in which a node can have any number of children. Each node holds a string `value` and an ordered list `children`. You also have a string `query`.

**Part 1:** Filter the tree. When the value of a node contains `query` as a substring, that node goes away together with everything below it. Matching is case-sensitive. Return the tree that is left. The result is empty when the root itself goes away.

**Part 2:** Show the tree that is left. Every node appears on its own line and is indented by its level, and its text must match its value. In the interview this was a real user interface.

The written version replaces the interface with text output. It reads one JSON object from standard input with the keys `"query"` and `"tree"`. It prints each remaining node before its children, one node per line, with two spaces for each level. It prints nothing when no node is left.

The functions to write are:

- `prune_tree(tree, query)` returns the filtered tree, or `None` when nothing is left.
- `tree_rows(tree)` yields `(depth, value)` pairs in display order.
- `text_lines(tree)` and `render_text(tree)` produce the text output.
- `render_html(tree)` returns the HTML output as one string, which stands in for the interface.
- `parse_json(text)` returns the same value as `json.loads(text)` at any nesting depth. It raises `ValueError` for invalid JSON.
- `parse_request(text)` returns the pair `(tree, query)`, where a missing or `null` tree becomes `None`.
- `solve(text)` returns the text output for one JSON input. `main()` reads standard input and writes the same text.

**HTML format:** This format was chosen for this bank, and the tests compare it exactly. The wrapper is `<div role="tree">...</div>`, and an empty tree gives the empty wrapper. Each node adds the element below inside the wrapper, in display order and with nothing between two elements. `L` is the depth plus 1, `P` is twice the depth, and `VALUE` is escaped as `html.escape` does it. The root has depth 0.

```html
<div role="treeitem" aria-level="L" style="padding-left:Pch">VALUE</div>
```

## Examples

**Example 1 (from the source):**

```
Input:  {"query":"bad","tree":{"value":"root","children":[{"value":"keep","children":[]},{"value":"bad-node","children":[{"value":"child","children":[]}]}]}}
Output:
root
  keep
```

The node `child` does not match, but it goes away because its parent does.

**Example 2 (written for this bank):** The root matches, so the output is empty.

```
Input:  {"query":"oo","tree":{"value":"root","children":[{"value":"keep","children":[]}]}}
Output: (nothing)
```

**Example 3 (written for this bank):** Case matters, so only one child goes away.

```
Input:  {"query":"bad","tree":{"value":"a","children":[{"value":"Bad","children":[{"value":"c","children":[]}]},{"value":"bad","children":[]},{"value":"d","children":[]}]}}
Output:
a
  Bad
    c
  d
```

## Constraints

- The tree has 0 to $10^5$ nodes.
- The tree can be up to $10^5$ levels deep.
- Each value and the query have at most 100 characters.

## Variants

The source lists Binary Tree Pruning as a related known problem. That one removes subtrees of a binary tree by a different rule.

- **Return the tree (reported):** The interview asked for the filtered tree as a data structure.
- **Real interface (reported):** The interview asked for a rendered page with correct indentation. `render_html` is the testable stand-in, and solution.md holds the browser code.
- **Indented text (written version):** The program prints lines with two spaces for each level.

## Follow-ups

The source reports no follow-ups. These five are written for this bank as practice.

1. The user types the query in a search box. How do you update the view on each key press?
2. How do you show a tree with $10^5$ visible rows without freezing the page?
3. The rule flips: keep each matching node and its ancestors, as a file search does. What changes?
4. How would you add expand and collapse, and what does a keyboard or screen reader user need?
5. What happens to the text output when the tree is a chain with $10^5$ levels?

## Assumptions

- **Empty query:** The source does not discuss it. Every string contains the empty string, so an empty query removes every node. A search box should skip the filter when the box is empty, and that choice belongs to the interface.
- **Empty tree:** A missing tree, `null` and `{}` all mean a tree with no nodes, and the output is empty.
- **Result shape:** The written version speaks of a filtered forest. Removing whole subtrees leaves one tree or nothing, so the function returns one tree or `None`.
- **Matching:** The query is literal text and not a pattern. Two strings match only when their code points match, so there is no Unicode normalization.
- **Exact match:** A value equal to the query contains it, so the node goes away.
- **Order and copying:** Children keep their order. The function returns a new tree and leaves the input unchanged. The copy holds only `value` and `children`.
- **Missing children:** A node without the key `children` is a leaf.
- **Malformed input:** A node that is not an object, a value that is not a string, and a `children` that is not a list raise `ValueError`. A missing query raises it too. Nodes below a removed node are not checked.
- **Empty value:** A node with an empty value stays, unless the query is empty. Its line holds only the indentation. The text output for a lone root with an empty value therefore looks like the output for an empty tree, while `tree_rows` tells them apart.
- **Line breaks:** A value that contains `\n` or `\r` would break the rule of one line per node, so the text output raises `ValueError`.
- **End of output:** There is no line break after the last line.
- **Length limits:** The code does not enforce the limits on size and length.
