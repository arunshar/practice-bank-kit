# o039 solution: Implement a cd command

**Clarifying questions:**

- Should the result keep link names, as `pwd` does by default, or show the real directory, as `cd -P` does? I assume the real directory.
- Does a `..` after a link go to the parent of the link's target, or is `..` removed from the text first? I assume the parent of the target.
- What should happen for a loop of links? I raise an error, and I stop after 40 links as Linux does.
- Is `~bob` special? I assume that it is an ordinary name.
- What does an empty destination do? I assume that the directory does not change.
- Must I check that directories exist? I assume no, so this is a text problem.

**Brute force:** For parts 1 and 2, join the starting directory and the destination into one text. Then rewrite the text until nothing changes: turn `//` into `/`, turn `/./` into `/`, delete a leading `/..`, and delete a name together with the `..` right after it. Each rewrite removes at least one character and costs $O(L)$, where $L$ is the total input length. The time is $O(L^2)$ and the space is $O(L)$. The tests use this version as a reference.

**Optimal approach:** Choose the starting text first, and then walk through the components with a list of directory names. The key insight is that `..` removes the deepest name that is still present. That name is the last one added, so the list behaves as a stack.

1. Pick what to walk. For `~`, walk `home` and then the rest. For a leading `/`, walk only the destination. In every other case, walk `cwd` and then the destination.
2. Skip an empty component or `.`. Pop for `..` if the stack is not empty. Push anything else.
3. Return `/` followed by the names joined with `/`. An empty stack gives `/` with no special case.

Part 3 changes one step. After pushing a name, look up the full path in `links`. If it is a link, pop the name and place the target's components in front of the components that still wait. Clear the stack first when the target is absolute. The stack then never contains a link, so a later `..` goes to the real parent. The waiting components are kept in reverse order, because adding to the end of a Python list is cheap.

For `link/deep/e` from `/a` with the links in question.md, the walk runs like this:

| Component | Action | Real path after it |
|---|---|---|
| `a` | push | `/a` |
| `link` | link to `/x/y`, so clear the stack and wait on `x`, `y` | `/` |
| `x`, `y` | push twice | `/x/y` |
| `deep` | link to `/z`, so clear the stack and wait on `z` | `/` |
| `z`, `e` | push twice | `/z/e` |

**Why it is optimal:** Take a destination made of one slash and one name, with total length $n$. The answer is the same $n$ characters, so writing it takes $\Omega(n)$ time. Parts 1 and 2 run in $O(L)$, so their worst case is the best possible up to a constant factor. I do not claim that part 3 is optimal, because it builds the path text again for each lookup.

**Complexity:**

- **Parts 1 and 2:** The time is $O(L)$ and the space is $O(L)$. Each name is pushed and popped at most once.
- **Part 3:** Let $C$ be the number of components visited, including those from link targets, and let $D$ be the longest path text that is built. The time is $O(C \cdot D)$ on average with hashing, plus the time to check `links`. The limit of 40 links keeps $C$ at no more than the input components plus 40 targets. The space is $O(L + T)$, where $T$ is the total length of the targets that are followed.

**Variants:**

1. **Clean the text before the links:** `cd_text_first` cleans the path and then tries each prefix that ends at a whole name, from the longest to the shortest. It replaces the first match, cleans again and repeats. Two cases show the difference from the main answer. For `link/..`, the text rule cancels `link` before anyone looks at it, so the result is `/a` and not `/x`. With links at both `/a` and `/a/b`, the text rule replaces `/a/b` first. A real file system reaches `/a` first, so it never sees the link at `/a/b`. Each round costs $O(D^2)$ in the worst case, because there can be $O(D)$ prefixes of length $O(D)$.
2. **A run of commands:** `run_cd_commands` keeps the current and the previous directory. The argument `-` swaps them. Each command costs one call to `cd`.

**Follow-ups:**

1. **Less memory:** Read the components from right to left and count the `..` that have not been used. If the count is above zero, the next name is dropped and the count falls by one. Otherwise the name belongs to the answer. This works because each `..` cancels the nearest earlier name that is not already cancelled. Any count left at the front would climb above the root, so it is dropped. `cd_low_memory` stores the answer, a few integers and, for `~`, one copy of the destination text. It still takes $O(L)$ time.
2. **Long chains and true loops:** `cd_any_chain` puts a marker right after the components of each target. A link is open until its marker is reached. Meeting an open link again is a true loop, because the walk from a link depends only on that link, so the same steps would repeat forever. Without such a repeat, the open links are all different, so the nesting is finite and the walk ends. When a marker is reached, the code saves the real directory of that link. Each target is therefore read at most once. Without the saved results, 60 links of the form `n1/../n1` would take about $2^{60}$ steps. Remembering only "this link was seen before" would be wrong, because a path may use the same link twice without a loop.
3. **Real file system:** A real `cd` checks that each directory on the way exists, that it is a directory, and that the user has search permission on it. For example, `cd missing/..` fails in many shells, while this function returns the starting directory. The state can also change between a check and its use, so the code should make the system call and handle its error.
4. **Many calls:** Keep the stack between commands and do not rebuild it from text. A relative command without links then costs time linear in its argument, and the full text is built only when someone asks for it. If older directories must stay available, store each directory as a node with a name and a parent pointer. Then `..` follows one pointer. Links can live on the same tree of nodes, which also removes the repeated path building in part 3.

**Pitfalls:**

- Popping from an empty stack crashes on `cd ..` at the root.
- Replacing `~` with nothing turns `~/x` into `/x`, which is the wrong directory.
- Expanding every `~` in the text breaks `b/~` and `~bob`.
- Loading `cwd` before checking for an absolute destination gives `/a/etc` where `/etc` is right.
- Testing `component.startswith(".")` breaks names such as `.git`, `...` and `..a`.
- Matching a link with a plain text prefix makes a link at `/a` change `/ab`.
- Starting a relative target from the link itself is wrong. It starts from the directory that holds the link.
- Detecting loops by repeated full paths misses a link such as `/p` to `p/x`, because the path grows each time.
- `posixpath.normpath` keeps a leading `//`, and it knows nothing about `~` or links.

**How to say it in the interview:**

1. "I will treat this as text only. Let me confirm the empty destination, `..` at the root, and whether the answer should keep link names."
2. "The parent step removes the deepest directory I still have, so I keep the names on a stack."
3. "The three kinds of destination differ only in where I start: `cwd`, the root or home. I will put that choice in one helper, so part 2 is a small change."
4. "For links, I check each name as I push it. If it is a link, I put its target in front of the remaining components, so `..` works on the real path."
5. "A limit of 40 links stops loops. If you want long chains to work, I can mark the links that are still open and report only a true loop."
6. "Let me test the root, a trailing slash, `~bob`, `link/..`, a relative target and a loop of two links. Parts 1 and 2 are linear in the input length."
