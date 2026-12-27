# u042: In-memory file system with wildcard cd, solution

**Clarifying questions:**

1. Can `*` stand for zero levels, or does it need at least one? I default to at least one, and a setting allows zero.
2. What happens when several directories fit? I default to an error, and a setting picks the first match in a fixed order.
3. What does `..` do at the root? I stay at the root.
4. Are repeated slashes and a trailing slash fine? I ignore them.
5. Does `mkdir` take one name or a whole path, and what happens when the name exists? I take one name and report an error for a duplicate.
6. Can `*` be part of a name, as in `lo*`? I treat it as a wildcard only when it is the whole component, and I reject the mixed form.
7. Should an error be an exception or a return value? I raise exceptions in Python. In Java I would agree on a checked exception or a boolean result.

**Brute force:**

Resolve the path with a plain recursive search. At a `*`, try every descendant as the end of the wildcard, and continue with the rest of the path from there. This gives the right answer, but it reaches the same directory through many different splits and repeats the remaining work each time.

A chain shows the cost. Take $h$ nested directories that are all named `a`, and a path that repeats `*/a` $s$ times and ends in a missing name. The search tries $\binom{h-s}{s}$ ways to place the matches. For $h = 60$ and $s = 20$ that is about $1.4 \times 10^{11}$.

**Optimal approach:**

The key insight is that the rest of the search depends only on two facts: the directory you are in, and which path component comes next. How you got there does not matter. So I read the path one component at a time and keep a set of all directories that fit so far. A set holds each directory once, so repeated routes merge.

1. **Model:** Each directory holds its name, a parent pointer, and a dictionary from child name to child. The root is its own parent, which removes the special case for `..`.
2. **Parse:** A separate function turns the text into an absolute flag and a list of components. It drops empty components and `.`, and it rejects bad text. It never looks at the tree.
3. **Resolve:** The set starts with the root or the current directory. Each component maps the set to a new set:
   - A name replaces each directory with its child of that name, if there is one.
   - `..` replaces each directory with its parent.
   - `*` replaces the set with all directories below any member. One traversal with a visited set handles all members together.
4. **Decide:** An empty set is a "not found" error. A set with several members is an ambiguity error, or the fixed order picks one.
5. **Move:** `cd` assigns the current directory in one line at the very end, so a failed call cannot leave a half-done move.

`mkdir` checks the name and adds one dictionary entry. `pwd` climbs the parent pointers and reverses the names.

One detail in the `*` step needs care. A member of the set can sit below another member. With the "at least one level" rule, it belongs in the result only because of the member above it. The code therefore keeps two sets: `expanded` for directories whose children are read, and `reached` for the result.

**Why it is optimal:**

The answer is correct by induction on the number of components. After each component, the set holds exactly the directories that fit the part of the path read so far.

With only child dictionaries and no extra index, some calls must read the whole subtree. Suppose `cd("a/*/c")` finds nothing, and the method skipped one directory at least one level below `a`. That directory could have held a child `c`, and the method would have given the same wrong answer. So a failed search takes time at least linear in the size of that subtree, and one wildcard step matches this bound.

I do not claim that the factor for the number of components is the best possible. It is an upper bound that rules out the combinatorial growth of the brute force. The product can still be large. A path of $10^4$ characters that repeats `*/..` has about 4,000 components, so with $10^5$ directories it can need about $4 \cdot 10^8$ set steps, which is slow in Python.

**Complexity:**

Let $n$ be the number of directories, $p$ the number of components, $L$ the length of the path text, $h$ the depth of the tree, and $k$ the number of matches. Dictionary and set operations count as expected constant time.

| Operation | Time | Extra space |
|---|---|---|
| `mkdir` | $O(\text{name length})$ | one directory |
| `pwd` | $O(\text{output length})$ | $O(\text{output length})$ |
| `cd` without `*` | $O(L)$ | $O(L)$ |
| `cd` with `*` | $O(L + p \cdot n)$ | $O(L + n)$ |
| picking the first match | $O(k \cdot h)$ more name steps in the worst case | $O(1)$ |
| `matches` | the cost of `cd`, plus building and sorting $k$ paths | the output |

**Variants:**

1. **Zero levels:** The `*` step also adds the members it started from. This is one line. A side effect is that a plain `cd("*")` is ambiguous as soon as there is any child, because the current directory fits too.
2. **Pick one match:** I compare depth first and then the names from the root. To compare two directories, I climb both until they meet and remember the last pair of names. A shallower directory waits at the root, whose name is the empty string, so it wins without a separate depth check. This avoids building every full path. Sorting full path strings would be wrong, because a character such as `-` sorts before `/`.
3. **List the matches:** `matches` uses the same resolver and sorts tuples of names. It is useful for tests and for showing the user the choices after an ambiguity error.

**Follow-ups:**

1. **Adding the wildcard later:** Ordinary `cd` is the same loop with a set of size one. I write the parser and the resolver as separate functions first. The wildcard then adds one branch to the resolver, and `mkdir`, `pwd` and `cd` keep their signatures.
2. **Faster `*/name`:** I keep an index from each name to the directories with that name, and `mkdir` updates it. For `a/*/c` I look up `c` and test whether each hit lies below `a` by climbing parents. This costs $O(m \cdot h)$ for $m$ hits, so it helps when the name is rare. If the tree seldom changes, entry and exit numbers from one traversal make each ancestor test $O(1)$. The price is more memory and more work on every change. I would first measure how often wildcard calls happen.
3. **`*` and `**`, and `lo*`:** The parser would return typed components: name, parent, one level, many levels, and name pattern. One level takes the union of the children. Many levels is the present `*` step. A name pattern scans the child names and keeps those that match the pattern. The loop over components stays the same. This changes the meaning of `*` in the prompt, so I would agree on it first.
4. **`rmdir` and move:** `rmdir` deletes one dictionary entry. I would refuse to remove a directory that has children, the root, or the current directory. A move changes the parent pointer and two dictionaries. It must refuse a name clash, and it must refuse to move a directory below itself, which I check by climbing from the destination. No directory stores its depth or full path, so nothing below the moved directory needs an update.
5. **Threads and users:** I would split the class in two. The tree is shared, and each user gets a session that holds only the current directory. A read-write lock protects the tree, so many `cd` calls can run together and `mkdir` runs alone. The resolver must hold the read lock for the whole call. If another user can remove your current directory, the session needs a clear error for that case.
6. **Symbolic links:** The tree becomes a graph that may have cycles. The visited set already makes one `*` step finish. I would not follow links inside `*` by default, because a link can lead out of the subtree. For a chain of links in ordinary components I would limit the number followed. I would also ask whether `..` after a link means the parent of the real directory.

**Pitfalls:**

- **Greedy choice:** Taking the first `m` in `*/m/t` fails when the matching `t` sits under another `m`. Keep every candidate until the end.
- **Early stop:** Stopping at the first full match hides the ambiguity. Collect all matches before you apply the rule.
- **Moving too early:** Changing the current directory while walking leaves the user halfway after an error.
- **Counting routes:** Two routes to one directory are one match. `cd("*/..")` from the root reaches the root when the children of the root are all empty, however many there are.
- **Text-only cleaning:** Cancelling `nope/..` as text hides a missing directory. It is also wrong after `*`, because `a/*/..` is not the same as `a`.
- **Nested starts:** A visited set that begins with the starting directories can lose a start that lies below another start. Keep the result set separate.
- **Recursion:** Python stops near 1000 nested calls, and this tree can be deeper. The code uses an explicit stack.

**How to say it in the interview:**

1. "I will settle the open rules first: whether `*` can be zero levels, what several matches mean, and what `..` does at the root."
2. "Each directory has a parent pointer and a map of children. I will write `mkdir`, `pwd` and ordinary `cd` first, with parsing separate from resolving."
3. "For the wildcard, the future depends only on the directory and the next component. So I carry a set of candidates through the path."
4. "A star expands the set to all descendants in one traversal. Each directory is expanded once per component, so the cost is at most components times directories."
5. "I collect all matches, apply the rule we agreed on, and only then change the current directory. A failed call changes nothing."
6. "I will test the root, `..`, a missing path, a match at two depths, two matches, and one directory reached in two ways."

**Reading the source example:** The source says that `a/*/c` may match a `c` below more than one level in between. It gives no tree or output, so there is nothing to contradict. It agrees with both settings of `star_min_levels`.
