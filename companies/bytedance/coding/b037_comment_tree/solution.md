# b037 solution: Nest a flat list of comments

**Clarifying questions:**

1. The sample output prints `parent_id` 1 for comment 4 but places it under comment 2, and the input says 2. Is the input right? I assume yes.
2. Can a reply come before its parent in the list? I assume yes, and the solution does not depend on the order.
3. Should a comment without replies have an empty `children` list or no `children` field? I assume no field, and I can switch with one option.
4. What order do you want for roots and siblings? I assume input order.
5. May I change the input records? I assume no, so I copy them.
6. Can the data contain missing parents, repeated ids or cycles? I raise an error for them unless you prefer to skip them.

**Brute force:** For each comment, scan the whole list for the records that name it as their parent, and repeat this for each reply. There are $n$ comments and each scan reads $n$ records, so this takes $O(n^2)$ time. The test file uses this method as its oracle.

**Optimal approach:** Use a hash map from `id` to a copy of the comment, and make two passes.

1. Copy every record into the map.
2. For each copy, add it to the root list when `parent_id` is `None`. Otherwise, look up the parent in the map and append the copy to the `children` list of that parent.

The key insight is that the map and the tree share the same objects. When comment 5 is appended under comment 3, it does not matter whether comment 3 is already under comment 1. Comment 3 is one object, so its replies are visible from every place that points to it. The code therefore needs no recursion and no sorting by depth.

This is the short form for the interview. It assumes valid links:

```python
def build_comment_tree(comments):
    nodes = {c["id"]: dict(c) for c in comments}
    roots = []
    for node in nodes.values():
        if node["parent_id"] is None:
            roots.append(node)
        else:
            nodes[node["parent_id"]].setdefault("children", []).append(node)
    return roots
```

This is the trace of the second pass for `(5,3) (4,1) (3,1) (1,null)`, where every reply comes first:

| comment | action | state after the step |
|---|---|---|
| 5 | append to 3 | `3 -> [5]` |
| 4 | append to 1 | `1 -> [4]` |
| 3 | append to 1 | `1 -> [4, 3 -> [5]]` |
| 1 | add to the roots | the roots are `[1]` |

The version in `solution.py` also checks the record shape and the links. It finds cycles with a walk from the roots. When the walk meets fewer than $n$ comments, some comments are not connected to a root, and the function raises an error.

**The same solution in JavaScript:** The role was full-stack, so I would be ready to write it in JavaScript too. I ran this code in Node on the source example, a shuffled list, each kind of bad link and a chain of 100,000 comments.

```javascript
function buildCommentTree(comments) {
  const nodes = new Map();
  for (const comment of comments) {
    if (nodes.has(comment.id)) throw new Error(`repeated id ${comment.id}`);
    nodes.set(comment.id, { ...comment });
  }

  const roots = [];
  for (const node of nodes.values()) {
    if (node.parent_id === null) {
      roots.push(node);
      continue;
    }
    const parent = nodes.get(node.parent_id);
    if (!parent) throw new Error(`missing parent ${node.parent_id}`);
    (parent.children ??= []).push(node);
  }

  let reached = 0;
  const stack = [...roots];
  while (stack.length > 0) {
    const node = stack.pop();
    reached += 1;
    for (const child of node.children ?? []) stack.push(child);
  }
  if (reached !== nodes.size) throw new Error("cycle");
  return roots;
}
```

A `Map` is the right choice here. A plain object turns its keys into strings and lists small non-negative integer keys in ascending order, so a loop over it can lose the input order.

**Why it is optimal:** The output holds one new object for each of the $n$ comments. Creating $n$ objects takes $\Omega(n)$ time, so no algorithm for this output can grow more slowly than $n$. The two passes match this bound in expected time. The output also takes $\Theta(n)$ space, so the map does not change the growth of the total space.

**Complexity:** Here $n$ is the number of comments, and each record has a fixed number of fields.

| Function | Time | Space |
|---|---|---|
| `build_comment_tree` | expected $O(n)$ | $O(n)$ |
| `build_partial_forest` | expected $O(n)$ | $O(n)$ |
| `flatten_comment_tree` | $O(n)$ | $O(n)$ |
| `tree_to_json` | linear in the length of the JSON text | linear in the length of the JSON text |

The word "expected" is there because hash operations take $O(1)$ time on average and can be slower when many keys collide.

**Variants:**

1. **A list on every comment:** After the build, give an empty list to each comment that has no `children` field. This is one more pass, so the growth stays linear.

2. **Records you cannot trust:** Build the same map, but keep only the first record for each id. Attach the comments whose parent exists, and then walk down from the roots. Every record that is a repeat or that the walk does not meet goes into `unplaced`.

   The walk is correct for this reason. Each comment names at most one parent, so there is one path upward from it. The path has three possible ends. It ends at a root, it ends at a missing parent, or it repeats a comment, because the list is finite. The walk down from the roots meets exactly the comments whose path ends at a root. The other two cases are the orphans, the cycles and everything below them.

   This version does not turn orphans into roots, because that would show a reply without its context. Some products prefer that choice, so I would ask.

3. **The other direction:** Use a stack of `(depth, comment)` pairs, and push the replies in reverse order so that the first reply is popped first. If the result goes back into the builder, it gives the same forest. The JSON writer uses the same idea, and its stack also holds the closing brackets that are still to be written.

**Follow-ups:**

1. **The wrong expected output:** I say it before I write code. "Comment 4 sits under comment 2 here, but its `parent_id` is printed as 1, and the input says 2. I think the input is right. Do you agree?" Then I code to the agreed rule. I do not add a special case that reproduces the mistake.
2. **One pass or two:** Two passes are the simplest correct form, because the first pass guarantees that every parent object exists. One pass over the input also works if I store the replies by parent id in a second map, even before the parent arrives. That version must still link each list to its parent, and it can report missing parents only at the end. Its growth is the same, so I prefer two passes.
3. **Bad links:** For data from a database with a foreign key on `parent_id`, a missing parent points to a bug, so I raise an error. A foreign key does not prevent a cycle. For a page that must still load, I return the good part and send the unplaced records to a log. The rule should be explicit, because the short form loses a cycle without any error.
4. **A chain of 100,000 comments:** My builder uses loops, so it works, and a test covers it. The risk moves to the code that reads the result. In my run with Python 3.14, `json.dumps`, `repr` and `==` all raised `RecursionError` on this chain, and the iterative writer worked. In a real product I would also cap the depth that the page shows.
5. **Newest first:** I sort the records once by time in descending order before the build. The second pass keeps the order that it receives, so every sibling list comes out sorted. This costs $O(n \log n)$ time. If replies need a different order from roots, I sort each list after the build. The sibling lists have $n$ comments in total, so the bound stays the same.
6. **A million comments:** The server should not send the whole tree. It sends one page of top-level comments, a few replies for each one, and a reply count. The client asks for more replies when the user opens a thread. An index on `(post_id, parent_id, created_at, id)` serves both queries, and the last `(created_at, id)` pair works as the cursor for the next page.
7. **React:** I keep the comments in state as a flat map from id to comment, plus a list of child ids for each parent. A `Comment` component renders its text and then one `Comment` for each child, with the comment id as the `key`. The array index is a poor key, because it changes when a new reply is added at the top. To add a reply, I create a new map entry and a new child list for one parent, and the other entries keep their identity. With `React.memo`, comments whose props did not change can skip their render. For a long page I render the flat `(depth, comment)` rows in a virtual list, so only the visible rows are in the DOM.
8. **A deleted comment with replies:** I keep the record and mark it as deleted, and the server clears its text. The replies then still have a parent, and the page shows a placeholder. Once a deleted comment has no replies, a cleanup job can remove it. If the row is removed at once, its replies become orphans.
9. **Tests to write:** I would test the given example, a list where replies come first, several roots, sibling order, an empty list, and a check that the input did not change. If bad data is possible, I would add a missing parent, a repeated id, a self-link and a two-comment cycle next to a valid root.

**Related problem:** The source links this task to building a binary tree from a list of descriptions, which is LeetCode 2196. The map from id to node is the same idea. The match is loose, because a comment can have any number of replies and their order matters.

**Pitfalls:**

- A single pass that looks up the parent at once fails when a reply comes before its parent.
- The test `if not parent_id` treats id 0 as a missing value. Compare with `None`.
- A cycle has no root, so the short form drops it without any error. A count of the reached comments finds it, even when the list also has valid roots.
- The copies are shallow. If a flat record already has a `children` list, `append` changes the caller's own list. The code rejects such a record.
- The call `setdefault("children", [])` belongs on the parent only. If it runs for every comment, each leaf gets an empty list, and the agreed output may not allow that.
- The code raises a separate error for a missing parent. The count of reached comments would also catch that case, but its message would be less useful.
- Two valid builders can differ on leaves, so a test against the wrong form fails for a correct tree. Agree on the form first.

**How to say it in the interview:**

1. "Before I start, comment 4 has `parent_id` 2 in the input and 1 in the expected output. I will follow the input, if you agree."
2. "I will keep input order, leave `children` out for leaves, and copy the records. I will also ask what you want for bad links."
3. "The slow way scans the list for the replies of each comment, and that takes quadratic time."
4. "I will use a map from id to a copy of each comment. The second pass appends each comment to its parent, so a reply can come before its parent."
5. "Now I will trace a list where every reply comes first. The map and the tree share the same objects, so the nesting comes out right."
6. "This takes expected linear time and linear space. For bad data, I walk from the roots and compare the count, which also finds cycles."
