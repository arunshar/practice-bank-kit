# w019: Solution

**Clarifying questions:**

1. Does a removed node take its whole subtree with it, or do its children move up? The report says that the whole subtree goes.
2. Is matching case-sensitive, and is the query plain text? I assume yes to both.
3. What should an empty query do? By definition it matches every value, so the tree becomes empty. A search box should treat an empty box as "no filter".
4. May I change the input tree? I return a new tree, because the interface needs the original when the query changes.
5. How deep can the tree be? A depth of $10^5$ rules out plain recursion in Python.
6. For the interface, which framework should I use, and do you want expand and collapse?

**Brute force:** For each node, walk up to the root and test every value on that path. Keep the node when no value matches. With $n$ nodes, height $h$ and values of length at most $L$, this makes up to $n \cdot h$ substring tests. On a chain that is $\Theta(n^2)$ tests. It repeats the same test on an ancestor once for each of its descendants.

**Optimal approach:** Walk down from the root and stop at each match. The key insight is that a node survives exactly when its parent survives and its own value does not match. When the walk reaches a node, the parent has already survived, so one test decides the node. When the test matches, the walk skips the node and never sees its descendants.

The filter works in these steps:

1. Return `None` when the tree is empty or the root matches.
2. Copy the root, and put the pair (original, copy) on a stack.
3. Pop a pair and look at the original's children in order. For each child that does not match, append a copy to the parent copy and push the new pair.

Sibling order is fixed at the moment of the append, so the order in which pairs leave the stack does not matter.

The display step is a separate walk with a stack of (node, depth) pairs. Here the order does matter. It pushes children in reverse, so the first child is popped first and the rows come out in preorder. Both the text and the HTML output use these rows.

**Why it is optimal:** Consider any correct algorithm and any input with a non-empty query. It must look at the value of each node that survives, because that value is part of the output. It must also look at each matching node whose parent survives. If it skipped that node, an adversary could change the value to one that does not match, and the correct answer would change. The root counts here as a node whose parent survives. The walk tests exactly these nodes, once each, so no correct algorithm examines fewer values. An empty query needs no walk at all, because every node goes away, and the code stops at the root.

**Complexity:** Let $m \le n$ be the number of nodes tested, which are the surviving nodes plus the removed nodes whose parent survives.

- The filter makes $m$ substring tests. One test costs at most $O(L \cdot |q|)$ character steps with a simple matcher, and $O(L + |q|)$ with a linear one such as Knuth-Morris-Pratt. With both lengths at most 100, the test cost is bounded, and the filter is $O(n)$.
- The copy and the stack take $O(n)$ extra space.
- `tree_rows` is $O(n)$ time over all rows. Its stack holds at most $O(n)$ entries.
- The text output has size $\sum_v (2 \cdot depth(v) + |v|)$. This sum can be quadratic in $n$, as follow-up 5 shows.
- `parse_json` reads the input once. Its extra stack grows with the nesting depth.

**Variants:**

- **Return the tree:** `prune_tree` does this part alone.
- **Indented text:** `render_text` joins the lines. If only the text is needed, one walk can filter and print together. I keep two functions because the two parts of the question ask for two results, and each part is easier to test alone.
- **Deep JSON:** The input format hides a second depth problem. A chain of $10^5$ nodes nests $2 \cdot 10^5$ JSON brackets. On Python 3.14.6 on this machine, `json.loads` read a chain of 20,000 nodes and raised `RecursionError` on 100,000. `parse_json` keeps its own stack of open containers, so depth is limited only by memory. In an interview I would call `json.loads`, mention this limit, and write the reader only if asked.
- **Real interface:** The code below is plain JavaScript. It draws one flat row per node and indents with padding, so the page does not nest elements as deeply as the tree. It sets `textContent`, which shows a value such as `<b>` literally and blocks script injection. I ran this code in Node against a small stand-in for the DOM, and I did not run it in a browser.

```javascript
function pruneTree(root, query) {
  if (!root || root.value.includes(query)) return null;
  const result = { value: root.value, children: [] };
  const pending = [[root, result]];
  while (pending.length > 0) {
    const [original, copy] = pending.pop();
    for (const child of original.children ?? []) {
      if (child.value.includes(query)) continue;
      const childCopy = { value: child.value, children: [] };
      copy.children.push(childCopy);
      pending.push([child, childCopy]);
    }
  }
  return result;
}

function toRows(root) {
  const rows = [];
  const stack = root ? [[root, 0]] : [];
  while (stack.length > 0) {
    const [node, depth] = stack.pop();
    rows.push({ depth, value: node.value });
    const children = node.children ?? [];
    for (let i = children.length - 1; i >= 0; i--) {
      stack.push([children[i], depth + 1]);
    }
  }
  return rows;
}

function renderTree(container, root, query) {
  // An empty search box means "no filter" in the interface.
  const visible = query === "" ? root : pruneTree(root, query);
  container.setAttribute("role", "tree");
  const fragment = document.createDocumentFragment();
  for (const { depth, value } of toRows(visible)) {
    const row = document.createElement("div");
    row.setAttribute("role", "treeitem");
    row.setAttribute("aria-level", String(depth + 1));
    row.style.paddingLeft = `${2 * depth}ch`;
    row.style.whiteSpace = "pre";
    row.textContent = value;
    fragment.append(row);
  }
  container.replaceChildren(fragment);
}
```

The same report says that a later round expected Angular. This is the same view as an Angular component. I did not compile or run it.

```typescript
@Component({
  selector: "app-tree",
  template: `
    <input aria-label="Hide nodes that contain" [value]="query()"
           (input)="query.set($any($event.target).value)" />
    <div role="tree">
      @for (row of rows(); track $index) {
        <div role="treeitem" [attr.aria-level]="row.depth + 1"
             [style.padding-left.ch]="2 * row.depth">{{ row.value }}</div>
      } @empty {
        <p>No nodes to show.</p>
      }
    </div>`,
})
export class TreeComponent {
  readonly root = input<TreeNode | null>(null);
  readonly query = signal("");
  readonly rows = computed(() =>
    toRows(this.query() === "" ? this.root() : pruneTree(this.root(), this.query())));
}
```

**Follow-ups:**

1. **Live query:** Keep the original tree and the query as state, and derive the rows from them. Do not store the filtered tree as separate state, because it can fall out of step. Filter from the original tree each time, because a changed query can bring removed nodes back. When the user adds characters to the query, the new query matches a subset of the old matches, so nodes can come back. Deleting a character can make the query match more values and remove more nodes. An empty search box is the exception, because it shows every node again. A debounce of about 100 to 200 ms limits the work on a large tree, and a small tree does not need one.
2. **Many rows:** Filter and flatten once, then draw only the rows near the visible part of the scroll area. With a fixed row height $H$, the first visible row is $\lfloor scrollTop / H \rfloor$. A spacer element with the full height keeps the scroll bar correct. The flat list of rows makes this simple, because row $i$ is an array lookup. If the filter itself is slow, move it to a web worker and drop answers that belong to an older query.
3. **Keep matches and their ancestors:** A node now depends on its descendants, so the decision moves to the way back up. Compute the preorder list with parent indices. Then scan it backward, mark each match, and pass each mark to the parent. Every child comes after its parent in preorder, so one backward scan is enough. A second forward pass builds the marked nodes. The total is still $O(n)$ tests, but no branch can be skipped early. I would ask whether the descendants of a match should stay as well.
4. **Expand and collapse:** Give each node a stable id and store the set of collapsed ids. The flatten step skips the children of a collapsed node, so the drawing code does not change. The value is a poor id because two nodes can share it. For accessibility, a row with children sets `aria-expanded`, one row at a time can take focus, the up and down arrows move between rows, and the left and right arrows close and open a node.
5. **Very deep chain:** Level $d$ needs $2d$ spaces, so a chain of $n$ nodes needs $n(n-1)$ spaces in total. For $n = 10^5$ that is about $10^{10}$ characters, or roughly 10 GB. The filter is still linear, but the output size alone makes the text quadratic. `main` writes line by line to avoid holding it all in memory. A page should cap the indentation or show the depth as a number, and `tree_rows` stays linear because it returns the depth as an integer.

**Pitfalls:**

- Moving the children of a removed node up a level gives a wrong tree. The whole subtree must go.
- Deleting from `children` while looping over it skips the next sibling. Two matching siblings in a row reveal this bug.
- Pushing children onto the stack in their normal order prints siblings backward.
- Recursion fails on a deep chain, and Python's default recursion limit is 1000. The JSON reader can fail for the same reason.
- `innerHTML` with a raw value breaks the display and lets a value run as code.
- HTML collapses repeated spaces, so spaces in the text do not indent a page. Use padding, and use `white-space: pre` when spaces inside a value matter.
- Building a regular expression from the query gives `.` and `*` a special meaning.
- The root needs its own test, because it has no parent loop that checks it.

**How to say it in the interview:**

1. "I want to confirm the rule first. When a value contains the query, that node and everything below it disappear. The match is case-sensitive, and the root can disappear too."
2. "The simple way checks every ancestor of every node, which is quadratic on a chain. If I go top down, the parent is already known to survive, so one check per node is enough."
3. "I will write the filter as a pure function that returns a new tree. The interface keeps the original and can apply a new query at any time."
4. "I use my own stack because the depth can reach one hundred thousand. For display, I flatten the tree into rows of depth and value, and I push children in reverse to keep their order."
5. "I test the given example, a matching root, two matching siblings in a row, a different case, an empty tree and an empty query."
6. "The filter is linear in the number of nodes. The interface draws one row per node with padding and sets the text safely. If the tree gets large, I draw only the visible rows."
