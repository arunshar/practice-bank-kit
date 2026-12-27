# b026: Reverse a linked list in place, solution

**Clarifying questions:**

1. Is the list singly linked, and should I return the new head? The report does not say, so I assume both.
2. Does "in place" mean that I must reuse the nodes, and may I swap values? I change only the links and leave the values alone.
3. Can the list be empty or contain a cycle? I handle an empty list, and I assume that there is no cycle.
4. Does the editor give me the node class? If not, I write a four-line `ListNode` first.

**Brute force:** Put every node into a Python list, and then link the nodes again from last to first. This takes $O(n)$ time and $O(n)$ extra space. It creates no new node, but it stores $n$ references that the better method does not need.

**Optimal approach:** Keep two pointers. The pointer `prev` is the head of the part that is already reversed, and `node` is the head of the part that is not yet visited. They start at `None` and at the head. Repeat these steps until `node` is `None`:

1. Save `node.next` in `following`.
2. Point `node.next` at `prev`.
3. Move `prev` to `node`, and move `node` to `following`.

At the end, `prev` is the new head.

The key insight is that each node needs only one new link, and its target is the node visited just before it. One saved pointer is therefore enough memory. The save must come first, because `node.next` is the only link to the rest of the list.

Here is a trace on 1, 2, 3:

| After step | Reversed part (`prev`) | Unvisited part (`node`) |
|---|---|---|
| start | empty | 1, 2, 3 |
| 1 | 1 | 2, 3 |
| 2 | 2, 1 | 3 |
| 3 | 3, 2, 1 | empty |

**Why it is correct:** Before each step, `prev` heads the visited nodes in reverse order, and `node` heads the other nodes in their original order. This holds at the start, because no node has been visited. One step moves the first unvisited node to the front of the reversed part, so the statement still holds. The unvisited part loses one node per step, so the loop ends after $n$ steps with every node in the reversed part.

**Why it is optimal:** Let $n \ge 2$, and assume that values stay in their nodes. The first node pointed to the second one, and it must now point to `None`. The last node pointed to `None`, and it must now point to the node before it. Each middle node pointed to the node after it, and it must now point to the node before it. These two nodes are different, because the list has no cycle. All $n$ links must therefore change, so any method needs at least $n$ writes. The loop makes exactly $n$ writes to `next` fields. Its extra space is already constant, so only that constant could improve.

**Complexity:** Let $n$ be the number of nodes.

| Function | Time | Extra space |
|---|---|---|
| `reverse_list` | $O(n)$ | $O(1)$ |
| `reverse_list_recursive` | $O(n)$ | $O(n)$ on the call stack |
| `reverse_between` | $O(\text{right})$ | $O(1)$ |
| `reverse_doubly` | $O(n)$ | $O(1)$ |
| `from_list` and `to_list` | $O(n)$ | $O(n)$ |

**Variants:**

1. **Recursive form:** Reverse everything after the head first. The node `head.next` is then the last node of that reversed rest, so set `head.next.next = head` and `head.next = None`. Each node uses one stack frame. A list of about 1000 nodes reaches Python's default limit and raises `RecursionError`. The links change only on the way back up, so the failed call leaves the list as it was.
2. **Part of the list:** Walk to position `right`, and remember the node at position `left - 1` on the way. The walk also proves that `right` is inside the list before any link changes. Then run the base loop on the range, but start `prev` at the node after the range. The old first node of the range is then linked to the rest without extra code. Finally, link the node before the range to the new first node. When `left` is 1 there is no such node, and the new first node is the new head. Many solutions avoid this case with a dummy node, but a strict interviewer could count that as a new node.
3. **Doubly linked list:** Swap `prev` and `next` in every node. After the swap, the old next node is in `node.prev`, so the loop moves along `prev`. The last node visited is the new head.

**Follow-ups:**

1. **Proof that the nodes are the same:** Keep the nodes in a Python list before the call, and compare object identities afterwards with `is`. Equal values are not enough, because a copy also has equal values. A second check is to reverse twice and confirm that the original order returns.
2. **The old head:** The variable still points to the same node, which is now the last one. A caller who walks from it sees one node. The caller must therefore write `head = reverse_list(head)`.
3. **A cycle:** The loop still ends, and it returns the original head. It walks the stem and goes around the ring once. It then meets the node where the stem joins the ring, and it walks back along the reversed stem to the head. This second walk restores the links of the stem, so only the ring ends up reversed. The result is not a useful reversal. If cycles are possible, I first check with a slow and a fast pointer, which takes $O(n)$ time and $O(1)$ space. The returned head also gives a hint: for two or more nodes, getting the old head back means that there is a cycle.
4. **Keeping the original:** Walk the list and put a new node with each value in front of a result list. This needs $n$ new nodes and $O(n)$ space, so it breaks the rule of this problem. If the caller only needs to read the values backward, a stack of references is enough and the list stays unchanged.
5. **C++ with ownership:** Each assignment must move the pointer, because a `std::unique_ptr` cannot be copied. The three steps stay the same:

```cpp
#include <memory>
#include <utility>

struct Node {
    int val;
    std::unique_ptr<Node> next;
};

std::unique_ptr<Node> reverseList(std::unique_ptr<Node> node) {
    std::unique_ptr<Node> prev;
    while (node) {
        std::unique_ptr<Node> following = std::move(node->next);
        node->next = std::move(prev);
        prev = std::move(node);
        node = std::move(following);
    }
    return prev;
}
```

The default destructor of such a list frees the nodes recursively, so a very long list can overflow the stack when it is destroyed. A loop that detaches one node at a time avoids this. With raw pointers, the code matches the Python version line by line, and nothing is allocated or freed.

**Pitfalls:**

- Overwriting `node.next` before saving it loses the rest of the list.
- Returning `head` returns the last node, and returning `node` returns `None`. The answer is `prev`.
- Stopping the loop at `node.next is None` leaves the last node out, and it fails on an empty list.
- Forgetting `head.next = None` in the recursive form leaves a cycle between the first two nodes.
- In Python, the one-line form `node.next, prev, node = prev, node, node.next` works, because the right side is read first. The order `node, node.next = node.next, prev` is wrong, because `node` has already moved when its field is written.
- Changing links in `reverse_between` before checking `right` leaves a damaged list when the position is out of range.

**How to say it in the interview:** The report gives only 10 minutes of coding, so keep the talk short.

1. "I assume a singly linked list, and I return the new head. I will reuse the nodes and change only the links."
2. "Storing all nodes in an array works in linear time, but it needs linear space. Two pointers need constant space."
3. "My invariant is that `prev` heads the reversed part and `node` heads the unvisited part." Write the loop while you say this.
4. "I save the next node first, because the following line overwrites the only link to it."
5. Trace the lists with zero, one and three nodes aloud, and name the value of `prev` at the end of each one.
6. "Each node is visited once, so this is linear time and constant space. For two or more nodes, all $n$ links must change, so a method that moves links needs at least $n$ writes. Recursion also works, but it uses one stack frame per node."
