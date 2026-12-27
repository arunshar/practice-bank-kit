# p040: Binary tree vertical order traversal

**Metadata:** kind coding, topic trees, tries and linked lists, roles SWE, level untagged, round phone screen and onsite coding, difficulty medium, reported month Jun 2026, mentions 1 (a single report).

**Source:** a reported Apple interview (Jun 2026). The question page gave the full base problem with two examples. It showed no variants, no follow-ups and no solution.

## Problem

You receive the root of a binary tree. Give every node a position made of a row and a column.

- The root has row 0 and column 0.
- A left child is one row lower than its parent and one column to the left, so its position is `(row + 1, col - 1)`.
- A right child is one row lower than its parent and one column to the right, so its position is `(row + 1, col + 1)`.

Write `vertical_order(root)`, which returns one list of values for each column that holds a node. The columns go from the leftmost to the rightmost. Inside a column, a node in a higher place in the tree comes before a node in a lower place. Two nodes can share both the row and the column, and then the one further to the left in the tree comes first.

**Runnable form:** `vertical_order_from_array(values)` takes the tree as a level-order array, in the same format as the examples, and returns the same result.

## Examples

Examples 1 and 2 come from the source. Examples 3 to 5 are mine. A null in the array marks a missing node.

**Example 1:** `root = [3,9,20,null,null,15,7]` gives `[[9],[3,15],[20],[7]]`.

```text
      3
     / \
    9   20
       /  \
     15    7
```

**Example 2:** `root = [3,9,8,4,0,1,7]` gives `[[4],[9],[3,0,1],[8],[7]]`. The nodes 0 and 1 share row 2 and column 0, and 0 is further to the left.

**Example 3:** `root = [1,2,3,4,6,5,7]` gives `[[4],[2],[1,6,5],[3],[7]]`. The nodes 6 and 5 share a position, and the larger value comes first because it is further to the left.

**Example 4:** `root = [1,2,3,null,4,null,null,null,5]` gives `[[2],[1,4],[3,5]]`. The node 5 lies in the left half of the tree, but its column is 1. It comes after 3 because it is in a lower row.

**Example 5:** `root = []` gives `[]`.

## Constraints

- The tree has between 0 and 100 nodes.
- Every node value lies between -100 and 100, with both ends included.

## Variants

Both variants are my additions. The source shows none.

1. **Ties by value:** Two nodes that share a row and a column are ordered by value, with the smaller value first. Everything else stays the same. Write `vertical_order_by_value(root)`. Example 3 then gives `[[4],[2],[1,5,6],[3],[7]]`.
2. **Top view:** Return only the first value of each column under the base rules, from the leftmost column to the rightmost. Write `top_view(root)`. Example 1 gives `[9,3,20,7]`.

## Follow-ups

All of these are mine. The source shows none.

1. How many columns can the tree have, and do you need to sort them?
2. What goes wrong if you visit the tree in preorder and append each value to its column? How would you repair it?
3. The tree is now a chain of a million nodes. Does your code still work?
4. How does your code change if ties must be ordered by value?
5. The tree is too large for the memory of one machine. How do you produce the same output?

## Assumptions

- **Empty tree:** A missing root returns an empty list. It does not return a list that holds an empty list.
- **Tie rule:** For two nodes in the same row and column, I find their lowest common ancestor. The node in its left subtree comes first. The values play no part in the base problem.
- **Duplicates:** Two nodes can hold the same value. Each node adds its own entry to the output.
- **Column numbers:** The output shows only the lists. It does not show the column numbers.
- **Array format:** The source does not describe the array format. I chose the compact form, where only real nodes take two child entries. Both source examples agree with it.
- **Array edges:** An empty array and an array of nulls only both mean an empty tree. Missing entries at the end count as null, and extra nulls at the end are ignored. A real value that has no parent raises `ValueError`.
- **Limits are not enforced:** The code accepts more than 100 nodes and values outside the stated range, because neither limit changes the answer. Trees much deeper than 1000 rows must also work.
- **Valid tree:** The input is a real tree, so no node has two parents and there is no cycle. The code does not check this.
- **Read-only tree:** The functions do not change the tree.
