# p147: Check a binary search tree when values can only be compared through a given function

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE (the report names an ASE opening) | **Level:** not stated | **Round:** first of two phone screens, 45 minutes | **Difficulty:** easy | **Reported frequency:** single report | **Reported:** Nov 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Nov 2026). The page names the task as LeetCode 98 with a twist and states the twist in two rules. It adds pitfalls and advice for practice. It shows no examples, no limits and no follow-up. The basic tree rules below are the standard form of that problem number.

**Round context:** The usual behavioral questions came first. Java and C++ are the daily languages of this team, and the interviewers still accepted Python. In the second phone screen, the same candidate used a language that he or she knew less well, and it cost time. Use your strongest language if they allow it.

## Problem

You are given the root of a binary tree. Decide whether it is a valid binary search tree. In a valid tree, both rules hold for every node:

- Every value in the left subtree is smaller than the value of the node.
- Every value in the right subtree is larger than the value of the node.

The twist has two parts. Nobody tells you which type `node.val` has, so you may not assume integers. You also receive a function that compares two values, and every decision about order must go through that function.

For practice, a node is `TreeNode(val, left, right)`, and a missing child is `None`. Write `is_search_tree(root, compare) -> bool`. The call `compare(a, b)` returns a negative number when `a` comes before `b`, zero when they are equal, and a positive number when `a` comes after `b`.

## Examples

The source shows no examples. All of these are mine. Trees A to D use the usual order of integers.

```text
A:    2        B:    5          C:    5          D:    2
     / \            / \              / \              / \
    1   3          1   8            3   8            2   3
                      / \              / \
                     6   9            4   9
```

| Tree | Comparison | Result | Reason |
|---|---|---|---|
| A | integers | `True` | Both children are on the correct side. |
| B | integers | `True` | 6 lies between 5 and 8. |
| C | integers | `False` | 4 sits in the right subtree of 5. |
| D | integers | `False` | The value 2 repeats, and equal values are not allowed. |
| `"fig"` with children `"kiwi"` and `"apple"` | alphabetical | `False` | `"kiwi"` comes after `"fig"`. |
| `"kiwi"` with children `"fig"` and `"apple"` | by length, then alphabetical | `True` | The lengths are 3, 4 and 5. |
| empty tree | any | `True` | No node breaks a rule. |

## Constraints

- The source gives no limits.
- **My working target:** The tree has up to 100,000 nodes, and it may be one long chain.
- Use only the given function to compare values. Do not use `<`, `>`, `==`, `min`, `max` or `sorted` on them.

## Variants

Variant 1 comes from the practice advice in the source. The others are my own additions.

1. **Write it both ways:** The source advises you to practice the check once with your own explicit loop and once with recursion. Write the recursive one as `is_search_tree_shallow(root, compare)`. It only has to work for trees with at most 500 levels.
2. **Yes or no comparison:** The given function is now `less(a, b)`, which returns `True` only when `a` comes before `b`. Write `is_search_tree_from_less(root, less)`.
3. **Equal values on one side:** An equal value may now appear in the right subtree, but still not in the left one. Write `is_search_tree_with_repeats(root, compare)`.
4. **Costly comparison:** One comparison is very slow, for example because it calls a service. Call it at most `n - 1` times for `n` nodes, where `n` is at least 1. Write `is_search_tree_few_compares(root, compare)`.

## Follow-ups

The source shows no follow-up. These are my own practice questions.

1. How many times does your code call the comparison function? Can any correct method use fewer calls?
2. Why is it not enough to compare each node with its two children?
3. What must be true of the comparison function for your answer to mean anything?
4. How would you write this in Java or C++ with a generic value type?
5. How would you also report where the tree is wrong?

## Assumptions

- **Equal values:** They make the tree invalid, which is the usual rule for this problem number. The source suggests a test with duplicates but does not state the rule.
- **Empty tree:** It is valid.
- **Any value is allowed:** `None` can be a real node value, if the comparison function accepts it.
- **Return value of the function:** Only the sign matters. The function may return -7 or 250.
- **Consistent order:** The function describes one strict total order. My code does not check this.
- **Errors:** An error raised by the comparison function reaches the caller.
- **Valid tree links:** No node has two parents, and there is no cycle. The code does not check this.
- **Read-only tree:** The functions do not change the tree.
