# p147: solution

The twist, the first pitfall below and the advice to write two versions come from the source. The report says that the candidate finished quickly with an iterative depth-first search. The source also advises three kinds of test: values that are not numbers, such as strings with their own order, then repeated values, and a tree with one node. The examples, the limits and Variants 2 to 4 are mine. Entry a125 of the Amazon bank asks for the largest sum of a search subtree. That is a harder relative, and its code assumes integers, so this entry was written new.

**Clarifying questions:**

- What does the comparison function return: a sign, or only yes and no?
- Are equal values allowed, and on which side?
- Does an empty tree count as valid?
- Can a value be null?
- How deep can the tree be?

**Brute force:** For each node, compare it with every node in its left subtree and every node in its right subtree. Each node is compared with all of its ancestors, so a tree of height $h$ needs $O(nh)$ comparisons. On a chain this is $O(n^2)$.

**Optimal approach:** Going down the tree, each node must stay between two limits. The lower limit is the nearest ancestor that has the node on its right side. The upper limit is the nearest ancestor that has the node on its left side.

1. Start with the root and no limits.
2. Take a node with its two limits. Compare the lower limit with the node, and the node with the upper limit. Return `False` unless both comparisons are strictly negative. Skip a limit that does not exist.
3. Give the left child the same lower limit, and make the current node its upper limit.
4. Give the right child the same upper limit, and make the current node its lower limit.
5. Return `True` when no node is left.

The code stores the ancestor node as the limit, and `None` means that there is no limit. It cannot use plus or minus infinity, because the type is unknown. It also does not store the bare value, because `None` could be a real value.

The nearest ancestors are enough. All ancestors that have the node on their right side form an increasing chain toward the node once each of them has passed its own check. The nearest one is therefore the largest. The upper side works the same way.

**Why it is optimal:** In a valid tree with two or more nodes, any node could break the rule. An algorithm that skips one value cannot tell, so it must look at all $n$ values. The time $O(n)$ matches that. The number of comparison calls is a separate question, and follow-up 1 answers it.

**Complexity:** Let $c$ be the cost of one comparison and $h$ the height of the tree. The time is $O(n \cdot c)$, because each node takes at most two comparisons. The list of waiting nodes holds at most one right child per level, so the extra memory is $O(h)$. On a chain, where every node has one child, it stays at one entry.

**Variants:**

1. **Write it both ways:** `is_search_tree_shallow` passes the two limits as arguments of a recursive function. It makes the same comparisons and uses $O(h)$ call frames. Python stops at a depth of about 1000 calls by default, so the question limits it to 500 levels. The version with its own loop has no such limit.
2. **Yes or no comparison:** Both checks only ask whether one value comes strictly before another. So `less(low, value)` and `less(value, high)` are enough, with no extra calls. The adapter returns -1 for yes and 0 for no.
3. **Equal values on one side:** Only the lower check changes. It now fails when the limit comes strictly after the value, and equal is fine. The upper check stays strict, because an equal value on the left is still an error.
4. **Costly comparison:** Read the tree in inorder: the left subtree, the node, and then the right subtree. The tree is valid exactly when this sequence is strictly increasing. Comparing each node with the previous one takes at most $n-1$ calls. The time is $O(n \cdot c)$ and the memory is $O(h)$.

**Follow-ups:**

1. **Number of calls:** On a valid tree with $n \ge 1$, the base method makes $2n - L - R$ calls. Here $L$ and $R$ are the numbers of nodes on the left edge and the right edge of the tree, and both counts include the root. Nodes on an edge lack one limit. The inorder method makes $n-1$ calls. No correct method can use fewer on a valid tree. Suppose two inorder neighbors are never compared with each other. Make the second one equal to the first. Every other comparison keeps its result, so the method still says valid, but the tree is now invalid. There are $n-1$ such pairs, and each call covers only one of them.
2. **Only the children:** In tree C of `question.md`, every node fits its own children. The value 4 is still wrong, because it lies in the right subtree of 5. A node must respect limits that were set higher up.
3. **The comparison function:** It must describe one strict total order. Swapping the arguments must flip the sign, and if `a` comes before `b` and `b` before `c`, then `a` must come before `c`. Without that, the two methods in this entry may disagree. Floating-point NaN is the usual trap. A function such as `(a > b) - (a < b)` returns 0 for NaN and any number, so it calls them equal.
4. **Java or C++:** The limits are references to nodes, and null means no limit. The C++ version below was compiled as C++17 and passed five small checks. The Java version was not run.

```cpp
template <typename T>
struct Node {
    T val;
    Node* left = nullptr;
    Node* right = nullptr;
};

template <typename T, typename Compare>
bool isSearchTree(const Node<T>* root, Compare compare) {
    struct Item { const Node<T>* node; const Node<T>* low; const Node<T>* high; };
    std::stack<Item> todo;
    if (root) todo.push({root, nullptr, nullptr});
    while (!todo.empty()) {
        Item item = todo.top();
        todo.pop();
        if (item.low && compare(item.low->val, item.node->val) >= 0) return false;
        if (item.high && compare(item.node->val, item.high->val) >= 0) return false;
        if (item.node->right) todo.push({item.node->right, item.node, item.high});
        if (item.node->left) todo.push({item.node->left, item.low, item.node});
    }
    return true;
}
```

```java
// Not run.
static <T> boolean isSearchTree(Node<T> node, Node<T> low, Node<T> high, Comparator<? super T> order) {
    if (node == null) return true;
    if (low != null && order.compare(low.val, node.val) >= 0) return false;
    if (high != null && order.compare(node.val, high.val) >= 0) return false;
    return isSearchTree(node.left, low, node, order) && isSearchTree(node.right, node, high, order);
}
```

   In Java, a comparison function written as `a - b` can overflow. `Integer.compare(a, b)` is safe. In C++, the standard library usually passes a strict `less`, which is Variant 2.
5. **Where the tree is wrong:** Return the node and the limit that it broke, in place of `False`. The cost stays the same. If someone swapped exactly two values in a valid tree, the inorder sequence drops in one or two places. Those places show which two values to swap back.

**Pitfalls:**

- Using infinity as a limit assumes numbers. The source warns about this one.
- Using a value such as `None` to mean "no limit" fails when that value is in the tree.
- Testing `if compare(a, b) == -1` is wrong, because only the sign of the result is promised.
- Calling `compare` with swapped arguments in one of the two checks turns that check around.
- Writing `a == b` on the values breaks the rule of the task, even if it happens to work for strings.
- Comparing each node only with its children accepts tree C.

**How to say it in the interview:**

1. "I will assume that the function returns a negative, zero or positive number, and that equal values are not allowed. Is that right?"
2. "Each node has to lie between two ancestors. I pass those two limits down."
3. "The type is unknown, so I cannot use infinity. I keep a reference to the limiting node, and null means no limit."
4. "I use my own list of waiting nodes, so a deep tree does not exhaust the call stack."
5. "Each node needs at most two comparisons, so the time is $O(n)$ and the memory is $O(h)$."
6. "I will test an empty tree, one node, equal values, a deep violation and strings with a custom order."
