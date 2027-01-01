# u044 solution: Build a directory tree and find a file by name

The source page shows a solution with parent pointers, a child map in each node and a list used as a stack. The base code here follows the same standard design. The outline, the name lookup, the input checks and the tests are the bank's own work.

Let $S$ be the total number of input characters, $C$ the number of tree nodes, $M$ the number of matches, and $L$ the total length of the matching paths.

**Clarifying questions:**

1. Can a directory have the target name, and should it be returned?
2. Does the order compare whole path strings, or one component at a time? The two orders differ for `/a-b/x` and `/a/x`.
3. Can a file appear before its parent directory, or without it?
4. Can paths contain extra slashes, `.` or `..`?
5. How deep can one path be, and how many lookups will there be?

**Brute force:** Make a node for every full path prefix, and store the complete prefix string in it. Then compare the last component of each string with the target. A path with $D$ short components needs prefixes of length $1, 2, \dots, D$, so it takes $O(D^2)$ time and memory. With $D = 500{,}000$ that is more than $10^{11}$ characters. The interviewer's question about long paths points at this cost.

**Optimal approach:** Store each name once, and rebuild a full path only when it is needed.

The key insight is that the position of a node already describes its path. If a node knows its parent, you can read the path by walking up to the root.

1. Give each node its name, its parent and a dictionary from a child name to the child node.
2. For each path, split on `/` and drop the empty parts. This handles extra slashes with no special case.
3. Start at the root and follow the child with each name. Create the child when it is missing. The order of the input paths therefore does not matter.
4. Put the root on a list used as a stack. Pop a node, check its name, and push its children.
5. For a match, walk up the parents, collect the names, reverse them and join them.
6. Sort the results.

On Example 1, the second `/a/...` path finds the existing node `a`. The traversal finds one node named `file1.txt`, and the walk up reads `file1.txt`, `c`, `a`. The reversed path is `/a/c/file1.txt`.

**Why it is optimal:** Any correct method must read the names in the input, because an unread name could be the target. It must also write $L$ characters of output. That gives a lower bound of $\Omega(S + L)$. Building and searching match it in expectation, because each character is hashed or compared a constant number of times. The sort is the only extra step, and it costs nothing when there is a single match. I do not claim that the sort is needed for every input.

**Complexity:**

- **Build:** $O(S)$ expected time, because dictionary access takes expected constant time after the name is hashed.
- **Search:** $O(S + L)$ time. Every node is visited once, and only matches pay for a full path.
- **Sort:** $O(M \log M)$ string comparisons. One comparison can read a whole path.
- **Space:** $O(S)$ for the tree and the stack, plus $O(L)$ for the output.

**Variants:**

1. **Indented tree:** `outline()` marks each node that the input listed. The stack holds a node together with the number of listed nodes above it. A listed node prints its line and raises that number for its children.
   - Children go onto the stack in reverse name order, because the last one pushed comes out first.
   - Sorting the full path strings would be wrong here. The string `/a-b` sorts between `/a` and `/a/x`, so it would separate a parent from its child.
   - The traversal costs $O(S)$ time plus the sorting of the names inside each directory.
   - The output holds full paths, but it stays linear in the input. Only listed paths are printed, once each, and an indent is never longer than its path. The output therefore has at most twice as many characters as the input.
2. **Many lookups:** `NameLookup` adds a dictionary from a name to the nodes with that name. A node enters its list once, when it is created. A lookup costs $O(|target| + L)$ expected time plus the sort of its matches. The extra space is $O(C)$.

**Follow-ups:**

1. **Very long paths:** Keep one name per node and a parent pointer. A path of $D$ short components then takes $O(D)$ memory in place of $O(D^2)$. Paths that share a beginning also share its nodes. If the same names appear many times, the nodes can share one string object per distinct name.
2. **No recursion:** Replace the call stack with a list. Python stops at a recursion depth of 1,000 by default, so a deep path would raise an error in a recursive version. The search order does not matter for the base problem, because the results are sorted at the end. The tests use a path with 500,000 components.
3. **Millions of lookups:** Use the dictionary from names to nodes in Variant 2. It pays a small cost per new node and avoids a full traversal for each lookup. If the same names are asked again and again, cache the sorted answer and drop the cache entry when a node with that name is added.
4. **Rename or move a directory:** Change the name or the parent of one node, and update the child dictionaries of the old and new parents. Everything below it follows with no change, because no node stores a full path. Check first that the new parent has no child with that name. For a move, also walk up from the new parent to make sure that it is not inside the moved directory. The name dictionary needs an update only on a rename. A cache of sorted answers must be cleared, because the paths below have changed.
5. **Output size:** The input `/x/x/.../x` with $D$ components has $D$ matches, and their lengths add up to $O(D^2)$. Any method that prints full paths has this cost. If the caller can accept it, return node handles and build each path on demand.

**Pitfalls:**

- Stopping at a match is wrong, because `/x/x` has a second match below the first one.
- A sorted traversal by component name does not give the required string order. For `/a/x` and `/a-b/x`, the traversal visits `a` first, but `/a-b/x` is the smaller string.
- A substring or prefix test would let `file` match `file1.txt`. Use equality.
- A dictionary from a name to one node loses matches, because names repeat under different parents.
- Creating a node for each empty part of the split adds nameless directories.
- Printing the joined empty result still writes one blank line. The main block prints only when there is an answer.
- Calling `strip()` on input lines damages names that start or end with a space. `solve_text` removes only the line break.

**The typo in the report:** The outline in the report contains `/a/b/c`, but its input contains `/a/c/d`. The code follows the input list, and the other six lines agree with it.

**How to say it in the interview:**

1. "I will confirm three points first: whether directories can match, how the results are ordered, and whether parents can be missing."
2. "Each node keeps its own name, a parent pointer and a dictionary of children. I do not store full paths, because that is quadratic for one long path."
3. "To insert, I split on the slash, skip empty parts, and create missing children as I walk down."
4. "To search, I use a list as a stack. When a name matches, I walk up the parents to build the path, and I keep going below it."
5. "I sort the results at the end. The build and the search are linear in the input plus the output."
6. "I will test the example, a repeated name, nested matches and a path before its parent. For many lookups I would add a dictionary from names to nodes."
