# f026 solution: Deep copy a linked list with random pointers

**Clarifying questions:**

1. Can a random link be null, or lead to its own node? I assume yes to both.
2. Does every random link stay inside the list, and does the list end at null? I assume yes to both.
3. Can values repeat? I assume that they can, so I match nodes by identity.
4. Do I get the head node, or the array form? I assume the head node. The array form is only for tests.
5. May I change the original for a short time if I restore it? I assume yes, but only when nobody else uses the list during the call.
6. Does an O(1) space limit exclude the new nodes? I assume that it does.

**Brute force:** Copy the chain of `next` links first. Then handle each random link by walking from both heads in step until the original pointer reaches the random target. The other pointer is then at the matching copy. This takes $O(n^2)$ time and $O(1)$ extra space. It never writes to the original, so it also answers the read-only variant.

**Baseline with a map:** This is `copy_list` in the code. The tags on the source page name a hash map, so write this answer first.

1. The first pass creates one copy per node and stores `original -> copy` in a hash map.
2. The second pass sets both links of each copy by looking up the original targets.

The second pass is there because a random link can lead forward to a node that has no copy yet. One pass also works if you create a missing copy when a link first needs it. I prefer two passes because they are easier to explain and check. The time is $O(n)$ expected and the extra space is $O(n)$.

**Optimal approach:** The map answers one question: where is the copy of node $x$? The key insight is that the list itself can hold the answer. If each copy sits right after its original, then the copy of $x$ is `x.next`, and no map is needed.

1. **Interleave:** Insert each copy after its original. Three nodes give A, A', B, B', C, C'.
2. **Set random links:** For each original `x` with a random target, set `x.next.random = x.random.next`. A null random link stays null.
3. **Separate:** For each original, read `copy = x.next` and `following = copy.next`. Set `x.next = following`. Set `copy.next` to `following.next`, or to null when `following` is null.

Trace for A and B, where A targets B and B targets A:

| Moment | Chain from A | Chain from A' | Random links of the copies |
|---|---|---|---|
| Start | A, B | none | none |
| After step 1 | A, A', B, B' | A', B, B' | null, null |
| After step 2 | A, A', B, B' | A', B, B' | A' to B', B' to A' |
| Step 3, after A | A, B, B' | A', B' | the same |
| Step 3, after B | A, B | A', B' | the same |

In the row "after A", the last original B still leads to B'. The last turn of the loop repairs it.

**Why it is optimal:** The output holds $n$ new nodes, and creating each one takes at least constant time. Any correct algorithm therefore needs $\Omega(n)$ time. This method makes three passes, so it matches that bound. Its extra space is a fixed number of pointers, and constant is the smallest order of growth. The map version already meets the time bound in expectation, so this method improves only the space.

**Complexity:**

| Function | Time | Extra space | Writes to the original |
|---|---|---|---|
| `copy_list` | $O(n)$ expected | $O(n)$ | never |
| `copy_list_small_memory` | $O(n)$ | $O(1)$ | during the call, then restored |
| `copy_list_read_only` | $O(n^2)$ worst case | $O(1)$ | never |
| `copy_any_shape` | $O(m)$ expected for $m$ reachable nodes | $O(m)$ | never |

**Variants:**

- **Small memory:** This is the optimal approach above.
- **Read-only original:** Use the brute force. The worst case is every random link leading to the last node. At $n = 1000$ that is about one million steps, which is fine for the stated limit.
- **Any shape:** Treat the list as a graph in which each node has two outgoing links. Keep a map from original to copy and a stack of nodes whose links are not set. Create a copy when a node is first seen, so each node is copied once and cycles end. The explicit stack also avoids Python's default recursion limit of 1000.

**Follow-ups:**

1. **Can the extra space be O(1)?** Yes. Put each copy after its original, so that `x.next` replaces the map lookup. The price is that the original changes for a short time.
2. **How is the original restored?** Before the loop reaches an original node `x`, the chain from `x` is still fully interleaved. So `x.next` is its copy, and `x.next.next` is the next original or null. I save both before I write. Then I set `x.next` to the next original, which is its first value. I set the copy's `next` to the copy after that, or to null.
   - The loop visits every original once, so every `next` link is repaired. The random links of the originals were never written.
   - The last `next` link must be null in both lists. After the interleaving, the last original leads to its own copy, and that copy leads to null. My loop also runs for the last original and gives it that null.
   - The mistake is to stop the loop one node early. The copy then looks perfect, but the original has an extra node at its end.
3. **How do you test the copy and the original?** Before the call, record each node with its value and its two targets, by identity. After the call, compare all of them. Then check that the copy ends after exactly $n$ nodes and that it shares no node with the original. A comparison of the array forms alone would accept a function that returns `head`.
4. **Other threads read the list:** The small-memory version is unsafe, because a reader could step into a copy. Use the map version when the list is only read, since it never writes to the original. If other threads also write, take a lock or copy from an immutable snapshot.
5. **Creating a node fails halfway:** The original would stay partly interleaved. Catch the error, walk the finished part and set `x.next = x.next.next` for each original there. Then raise the error again. The map version does not have this problem. The code here does not include this recovery step.
6. **Can you use `copy.deepcopy`?** It gives a correct copy of a short list, because it keeps its own map of copied objects. It follows the links recursively, so a long list exceeds Python's default recursion limit of 1000. I ran it on both sizes: 100 nodes worked, and 1000 nodes raised `RecursionError`. An interviewer will expect you to write the map yourself.

**Pitfalls:**

- Steps 2 and 3 cannot be merged into one loop. Once A is separated, `A.next` is B. A later node that targets A would then get B as its copy's random target.
- `x.random.next` fails when `x.random` is null, so check for null first.
- A map keyed by value breaks on repeated values. Key it by node identity.
- In Python, a dataclass node gets an `__eq__` that compares contents, and by default it is then not hashable. Use a plain class or `eq=False`.
- A random link that leaves the list gives a wrong result in the small-memory version, and no error is raised. Ask about it first.
- A recursive copy can pass Python's recursion limit near the stated maximum of 1000 nodes.
- In the array form, -2 is a valid Python index. Check the range before you index.

**Source examples:** Both source examples are correct, and all four copy functions reproduce them.

**How to say it in the interview:**

1. "Random links can be null or lead to the node itself, and values can repeat. Is that right? May I change the original if I restore it?"
2. "My first version maps each original node to its copy. One pass creates the copies, and a second pass sets the links. It takes linear time and linear space." Write it and run one small case.
3. "To remove the map, I store each copy right after its original. The copy of any node is then its next node." Draw A, A', B, B'.
4. "I use three separate passes: interleave, set the random links, separate. The random links must all be done before I separate anything."
5. "Now I trace the separation on the last node. Its next link is its own copy, and the loop sets it back to null." Say this without waiting for a question.
6. "I test the copy, and I also compare every original node with a record from before the call. It takes linear time and constant extra space."
