# g025: Binary tree level-order traversal with a trie follow-up

**Metadata:** kind coding | topic trees, tries and linked lists | roles engineering | level not stated | round 2 of a four-round onsite (coding) | reported Jan to Mar 2026 | mentions 1

Source: a reported Google interview (Mar 2026). The reporter passed the loop. The same onsite also had a damaged-node tree problem (g003), a Googlyness round and an ML domain round (g089). The reporter's code was called not optimal, but the dry runs, the complexity analysis and the trie answer went well.

## Problem

You receive the root of a binary tree. Return the node values grouped by depth. The first inner list holds the root, the second holds the root's children, and so on. Inside each inner list, the values appear from left to right.

The practice input format is a level-order array. An integer is a node value, and `null` (Python `None`) marks a missing child. Trailing `null` entries may be omitted. The output is a list of lists with one inner list per level.

## Examples

| Input array | Output |
|---|---|
| `[3, 9, 20, null, null, 15, 7]` | `[[3], [9, 20], [15, 7]]` |
| `[1]` | `[[1]]` |
| `[]` | `[]` |

## Constraints

- The tree has between 0 and 2000 nodes.
- Each node value lies in the range from -1000 to 1000.

## Variants

These are the standard level-order variants an interviewer can swap in. The report did not name one, so practice all of them.

1. **Bottom-up order:** return the levels from the deepest level up to the root.
2. **Zigzag order:** alternate the direction inside each level, starting left to right at the root.
3. **Right side view:** return the last value of each level, which is what you see standing to the right of the tree.
4. **Level averages:** return the mean value of each level as a float.
5. **Recursive version:** produce the same output with a depth-first recursion that passes the current depth. The reporter used this form.

## Follow-ups

The interviewer asked a conceptual question about tries, and the report did not record its exact content. The likely follow-ups are below.

1. What is a trie, and how do insert, exact search and prefix search work? State their costs.
2. A trie is a tree. How would you traverse a trie level by level, and what does that order give you? (It lists the stored words from shortest to longest.)
3. How would you return every stored word that starts with a given prefix, for autocomplete?
4. When would you pick a trie over a hash set of strings, and what does a trie cost in memory?
5. Your recursive solution was called "not optimal." Is it worse than the queue-based version, and why might an interviewer say so?

## Assumptions:

- The trie follow-up content is unknown, so this entry assumes the five common questions listed above.
- The input to the core function is a tree root built from the level-order array. A helper builds the tree from the array.
- Node values are integers, and duplicates are allowed. Duplicates do not change the grouping.
- An empty tree returns an empty list, and every variant returns an empty list for an empty tree.
- The trie stores lowercase or general Unicode strings. A dictionary of children per node handles any alphabet.
- Trie level-order output lists words by length first and then alphabetically inside one length, so the output is deterministic.
- Autocomplete returns words in alphabetical order.
