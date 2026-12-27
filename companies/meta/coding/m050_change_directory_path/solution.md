# m050 solution: Resolve the path after a cd command

**Clarifying questions:**

- Is `cwd` already clean, or can it hold `..` and double slashes? I assume it is only absolute, so I clean it too.
- What should an empty argument do? I assume that the directory does not change.
- Do I need to check the disk or follow symbolic links? I assume no, so this is a text problem.
- Are `~` and `-` special, as in a real shell? I assume no in the base problem.
- Is `...` an ordinary name? The rules say yes, because only `.` and `..` are special.

**Brute force:** Join the two paths into one text. Then rewrite the text until nothing changes: turn `//` into `/`, turn `/./` into `/`, delete a leading `/..`, and delete a name together with the `..` right after it. Each rewrite shortens the text by at least one character and costs $O(L)$, where $L$ is the total input length. The time is therefore $O(L^2)$ and the space is $O(L)$. The test file uses this version as its reference.

**Optimal approach:** Keep a list of the directory names from the root down to where you are now. The key insight is that `..` can only remove the deepest name that is still present. That name is the last one added, so the list behaves as a stack.

1. Start with an empty stack, which stands for the root.
2. If `path` is relative, feed the components of `cwd` through the rules below. If `path` is absolute, skip `cwd`.
3. Split `path` on `/` and handle each component in order. Skip an empty component or `.`. Pop for `..` if the stack is not empty. Push anything else.
4. Return `/` followed by the names joined with `/`. An empty stack gives `/` with no special case.

The source example runs like this:

| Component | Stack after it |
|---|---|
| (after `cwd`) | `home`, `user`, `projects` |
| `..` | `home`, `user` |
| `..` | `home` |
| `docs` | `home`, `docs` |
| `.` | `home`, `docs` |
| `api` | `home`, `docs`, `api` |

**Why it is optimal:** Take an absolute `path` made of one slash and one name, with total length $n$. The answer is the same $n$ characters, so writing it takes $\Omega(n)$ time. The algorithm runs in $O(L)$, so no algorithm has a better worst case beyond a constant factor.

**Complexity:** The time is $O(L)$. Splitting reads each character once, each name is pushed and popped at most once, and the join writes at most $L + 1$ characters. The space is $O(L)$ for the components and the stack.

**Variants:**

1. **One path only:** `simplify_path` is the base problem with the root as `cwd`.
2. **A run of commands:** `run_cd_commands` keeps the current and the previous directory. The argument `-` swaps them. For `~/x`, the code resolves `./x` from `home`. Removing only the `~` would leave `/x`, which is absolute and therefore wrong. Each command costs time linear in the current path plus the argument.

**Follow-ups:**

1. **Less memory:** Read the components from right to left and count the `..` that have not been used. A name is dropped if the count is above zero, and the count then falls by one. Otherwise the name belongs to the answer. This works because each `..` cancels the nearest earlier name that is not already cancelled. Any count left at the front would climb above the root, so it is dropped. `resolve_cd_low_memory` stores only the answer and a few integers, and it still takes $O(L)$ time. For `cwd` `/` and `path` `a/b/../..`, it stores no names.
2. **Symbolic links:** Text rules are not enough, because the parent of a link's target may differ from the parent of the link. `resolve_cd_with_links` visits one component at a time and keeps a real path that has no links. When the next step lands on a link, the target's components go in front of the remaining work. A limit of 40 links stops loops, and Linux uses the same limit. The code builds the full path text for each lookup, so a deep path costs $O(D)$ per name for path length $D$. A tree of directory nodes would avoid that cost. The POSIX `cd` command treats `..` as text by default, and its `-P` option follows links first. The base problem therefore matches the default.
3. **Real file system:** A real `cd` checks that the target exists, that it is a directory, and that the user has search permission on each directory along the way. It also checks the intermediate names. For example, `cd missing/..` fails in many shells, while this function returns the starting directory. The state can also change between the check and the use, so the code should make the system call and handle its error.
4. **Many calls:** Keep the stack between commands and do not rebuild it from text. A relative command then costs time linear in its argument, and the full text is built only when someone asks for it. If old directories must stay available, store each directory as a node with a name and a parent pointer. Then `..` follows one pointer and older positions stay valid.

**Pitfalls:**

- Popping from an empty stack crashes on `cd ..` at the root.
- Loading `cwd` before checking for an absolute argument gives `/a/etc` where `/etc` is right.
- Testing `component.startswith(".")` breaks names such as `.git`, `...` and `..a`.
- Joining as `"/" + name` for each name returns an empty string at the root.
- Adding to a string and cutting it at the last slash copies the text at each step. That can reach $O(L^2)$ at $2 \times 10^5$ characters.
- `posixpath.normpath` keeps a leading `//`, so it does not match rule 5. An interviewer will also want to see the logic written out.

**How to say it in the interview:**

1. "I will treat this as text only, with no disk access. Let me confirm how you want an empty argument and `..` at the root to behave."
2. "The parent step always removes the deepest directory I still have, so I will keep the names on a stack."
3. "If the argument is absolute, I start empty. If not, I run `cwd` through the same loop first, which also cleans it."
4. "I skip empty parts and single dots, pop on two dots if I can, and push everything else."
5. "Let me trace the example: two pops leave `home`, then I push `docs` and `api`, which gives `/home/docs/api`. I will also check the root, a trailing slash and a name with three dots."
6. "Time and space are linear in the input length. If memory matters, I can scan from the right with a counter. If links matter, I need to resolve one component at a time."
