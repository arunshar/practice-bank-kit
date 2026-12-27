# f025: Throne inheritance, solution

The source summary states the order directly: it is a preorder walk from the king that visits older children first and skips the dead. The rest follows the standard form of the problem.

**Clarifying questions:**

- Can the king die, and is he then skipped like anyone else? We assume yes.
- Can a child be recorded under a parent who has died? We reject it, as the standard form promises a living parent.
- Are names unique for all time, including the names of the dead? We assume yes, so a name can serve as a key.
- How often is the order requested compared with births and deaths? The standard form has at most 10 order requests, so a full walk per request is fine.
- How deep can the family be? A chain of $10^5$ people rules out plain recursion in Python.

**Brute force:** Keep only a list of (parent, child) births. To build the order, start at the king and repeat one step. Take the oldest child of the current person who is not placed yet, or move up to the parent if there is none. Each step scans all $n$ births, and checking a name against the placed list costs up to $O(n)$ more. One order request can therefore cost $O(n^3)$ if it is written carelessly, and $O(n^2)$ with a set for the placed names. The random test uses the careless version on small trees, because it follows the inheritance rule word for word.

**Optimal approach:** Store the tree itself. A dictionary maps each name to a list of children, and a set holds the dead.

1. `birth` appends the child to the parent's list. Births arrive in age order, so the list is sorted from oldest to youngest without any work.
2. `death` adds the name to the set. The node stays, because the descendants still need their place in the tree.
3. `getInheritanceOrder` walks the tree in preorder and collects the names that are not in the dead set.

The key insight is that the two order rules define preorder. A person comes before the descendants, and the whole branch of an older child comes before the next child. Death changes only who is printed, so it never needs to change the tree.

The walk uses a stack of its own. It pushes the children in reverse, so the oldest child is popped first.

**Why it is optimal:** `birth` and `death` take $O(1)$ expected time, and no method can do better than a constant. An order request must write every living name, so it needs at least as many steps as there are living people. Our walk visits all $n$ people ever born. It therefore matches the lower bound up to a constant when a fixed share of the people are alive. It does extra work when almost everyone is dead, and that is the honest gap in this design.

**Complexity:** Let $n$ be the number of people ever recorded, including the dead.

| Operation | Time | Extra space |
|---|---|---|
| `birth`, `death` | $O(1)$ expected | $O(1)$ |
| `getInheritanceOrder` | $O(n)$ | $O(n)$ for the stack and the answer |
| `firstHeirs(limit)` | $O(v)$, where $v$ is the number of people visited, dead ones included | $O(\text{limit})$ |
| `nextAfter(name)` | $O(n)$ in the worst case | $O(1)$ |

The class stores $O(n)$ data in total. These bounds treat a name as a constant-size key.

**Variants:** The source shows no variants. The most likely change is to allow births under a dead parent. Remove the dead-parent check in `birth`, and nothing else changes, because dead people are still in the tree.

**Follow-ups:** All five are ours.

1. **Only the front of the line:** `firstHeirs` steps through the tree one person at a time and stops at the limit. Each step goes to the first child if there is one. Otherwise it climbs until someone has a younger sibling. Storing each person's parent and index among the siblings makes this possible without a stack. The walk climbs each tree edge at most once, so the total cost is $O(v)$. Dead people at the front still cost a visit.
2. **Next in line:** `nextAfter` uses the same step and skips the dead. It can climb a long chain or pass many dead people, so its worst case is $O(n)$. It works from a dead person too, because that person still has a place in the tree.
3. **Many reads:** `ReadHeavyThroneInheritance` saves the last answer and drops it after a successful birth or death. With $r$ requests and $c$ changes, it walks the tree at most $\min(r, c + 1)$ times. Each request still copies the answer, which costs time in the number of living people, but the copy is much cheaper than a walk. It does not help when every request follows a change.
4. **Position in line:** One option is to store the number of living people in each subtree. A birth or death then updates every ancestor. The position of a living person is 1, plus the living ancestors, plus the living counts of all older siblings of the person and of each ancestor. A prefix-sum structure over siblings avoids adding them one by one. This suits shallow trees, because every operation costs at least the depth. For deep trees, keep an entry mark and an exit mark for each person in one balanced tree that is ordered by the walk. A birth inserts the child's two marks just before the parent's exit mark. The position is then the count of living entry marks up to that person, and each operation takes $O(\log n)$.
5. **Many threads:** A birth updates several maps, so a reader could see half of it. The simple fix is one lock around every public method. When reads dominate, use a read-write lock. Another choice is to publish an immutable saved order after each change, so readers never wait, but each publication costs a full $O(n)$ rebuild.

**Pitfalls:**

- Removing a dead person from the tree loses or misplaces the descendants.
- A level-by-level walk is wrong. In example 1 it would place `ben` before `cal`.
- Pushing children on the stack without reversing them visits the youngest first.
- Recursion fails on a long chain, because Python's default recursion limit is 1000.
- Returning the saved list itself lets a caller damage later answers.
- Checking the arguments after changing a map can leave a half-recorded child.

**How to say it in the interview:**

1. "Let me confirm two rules. The king can die and is skipped, and a dead person's children keep their places."
2. "The two order rules describe a preorder walk with older children first, so I will store the family as a tree."
3. "A dictionary maps each name to a list of children. Births arrive in age order, so appending keeps the list sorted."
4. "A death only adds the name to a set. I keep the node, because its descendants still need their position."
5. "For the order I use an explicit stack and push the children in reverse, so a very deep family does not hit the recursion limit."
6. "Births and deaths are constant time, and one order request is linear in everyone ever born. If reads dominate, I would save the answer until the next change. Now I will run a small family where a parent dies, and then the king."
