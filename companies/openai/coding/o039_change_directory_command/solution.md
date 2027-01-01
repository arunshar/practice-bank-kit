# o039 solution: Implement a cd command

**Clarifying questions:**

- Is this only work on text, or must I check that directories exist? The source says that it is only text until part 4.
- What should `~bob` do? The source rejects it, and it advises you to confirm this.
- Should the result keep link names, or show the real directory? Part 3 wants the real directory, as `cd -P` gives.
- Does a `..` after a link go to the parent of the link's target? Yes, in part 3.
- Where does a relative link target start? I assume the directory that holds the link, as on Linux.
- May a path use the same link twice when there is no loop? I assume yes.
- What does an empty destination do? I assume that the directory does not change.

**Brute force:** For parts 1 and 2, join the starting directory and the destination into one text. Then rewrite the text until nothing changes: turn `//` into `/`, turn `/./` into `/`, delete a leading `/..`, and delete a name together with the `..` right after it. Each rewrite removes at least one character and costs $O(L)$, where $L$ is the total input length. The time is $O(L^2)$ and the space is $O(L)$. The tests use this version as a reference.

**Optimal approach:** Choose the starting text first, and then walk through the components with a list of directory names. The key insight is that `..` removes the deepest name that is still present. That name is the last one added, so the list behaves as a stack.

1. Pick what to walk. For `~` and `~/...`, walk `home_dir` and then the rest. Reject any other leading `~`. For a leading `/`, walk only the destination. In every other case, walk `current_dir` and then the destination.
2. Skip an empty component or `.`. Pop for `..` if the stack is not empty. Push anything else.
3. Return `/` followed by the names joined with `/`. An empty stack gives `/` with no special case.

Part 3 changes one step. After pushing a name, look up the full path in `symlinks`. If it is a link, pop the name and place the target's components in front of the components that still wait. Clear the stack first when the target is absolute. The stack then never contains a link, so a later `..` goes to the real parent. The waiting components are kept in reverse order, because adding to the end of a Python list is cheap.

For `latest/logs/../config` from `/home/alice`, the walk runs like this:

| Component | Action | Real path after it |
|---|---|---|
| `home`, `alice` | push twice | `/home/alice` |
| `latest` | link, so clear the stack and wait on `mnt`, `releases`, `2026-03-01` | `/` |
| `mnt`, `releases`, `2026-03-01` | push three times | `/mnt/releases/2026-03-01` |
| `logs` | push | `/mnt/releases/2026-03-01/logs` |
| `..` | pop | `/mnt/releases/2026-03-01` |
| `config` | push | `/mnt/releases/2026-03-01/config` |

**Loops of links:** Write the simple guard first. Keep a set of the links met so far, and raise an error when a link comes up again. This is `cd_each_link_once`, and it always stops. It also rejects a good path that uses one link twice, such as `a/back/a` with `/a` linked to `/b` and `/b/back` linked to `/`. Say this aloud, and then offer the exact version.

The exact version puts a marker right after the components of each target. A link is open until its marker is reached. Meeting an open link again is a true loop, because the walk from a link depends only on that link, so the same steps would repeat forever. Without such a repeat, the open links are all different, so the nesting is finite and the walk ends. When a marker is reached, the code saves the real directory of that link, so each target is read at most once. Without the saved results, 60 links of the form `n1/../n1` would take about $2^{60}$ steps.

**Why it is optimal:** Take a destination made of one slash and one name, with total length $n$. The answer is the same $n$ characters, so writing it takes $\Omega(n)$ time. Parts 1 and 2 run in $O(L)$, so their worst case is the best possible up to a constant factor. I do not claim that part 3 is optimal, because it builds the path text again for each lookup.

**Complexity:**

- **Parts 1 and 2:** The time is $O(L)$ and the space is $O(L)$. Each name is pushed and popped at most once.
- **Part 3:** Let $C$ be the number of components visited, including those from link targets, and let $D$ be the longest path text that is built. Let $E$ be the total length of the targets that are read, let $M$ be the number of different links that are followed, and let $S$ be the total length of all text in `symlinks`. The time is $O(S + C \cdot D)$ on average with hashing, where $S$ pays for checking the mapping. Each target is read at most once, so $C$ is $O(L + E)$. The space is $O(L + E + M \cdot D)$, because one real directory is saved for each followed link.
- **`cd_each_link_once`:** The time has the same form. It saves $M$ link locations and no directories, so the space bound is the same.
- **`cd_hop_limit`:** At most 40 targets are read, and the same target may be read several times. The time is $O(S + C \cdot D)$, and the space is $O(L + E)$ when $E$ counts a target once for each time it is read.

**Variants:**

1. **Meet each link once:** This is the simple guard above. It accepts chains of any length, and it raises an error for every true loop.
2. **A hop limit:** `cd_hop_limit` counts the links that it follows and stops after 40. Linux also gives up after 40 links in one path lookup and reports `ELOOP`. The count needs no memory for visited links. It also rejects a chain of 41 links that does end.
3. **Clean the text before the links:** `cd_text_first` cleans the path and then tries each prefix that ends at a whole name, from the longest to the shortest. It replaces the first match, cleans again and repeats. Two cases show the difference from the main answer. For `link/..`, the text rule cancels `link` before anyone looks at it, so the result is `/a` and not `/x`. With links at both `/a` and `/a/b`, the text rule replaces `/a/b` first. A real file system reaches `/a` first, so it never sees the link at `/a/b`. Each round costs $O(P^2)$ in the worst case for a path text of length $P$, because there can be $O(P)$ prefixes of length $O(P)$.
4. **A run of commands:** `run_cd_commands` keeps the current and the previous directory. The argument `-` swaps them. Each other command costs one call to `cd`.

**Part 4, how a real shell runs cd:**

- **Why it is built in:** The working directory belongs to a process. A separate program would run in a child process, so it would change only the child's directory. The shell would still be in the old place after the child ends. The shell must therefore make the change in its own process.
- **The steps:** The shell splits the line into words and handles `~`, variables and quotes. It then decides whether to treat `..` as text or to leave it to the kernel. Next it calls `chdir` with the path. If the call succeeds, it copies `PWD` into `OLDPWD` and stores the new directory in `PWD`. If the call fails, it prints the error, keeps both variables and returns a non-zero status.
- **How Linux resolves the path:** On disk, a directory is a table from names to inode numbers. The inode describes the file itself: who owns it, who may use it, how large it is, when it changed and where its data blocks are. The name is missing there, because the parent directory holds it. That is why one file can have several hard links. The kernel starts at the root for an absolute path and at the process's working directory for a relative path. For each component it checks search permission, looks up the name and moves to that inode. A symbolic link is a small file that holds a path, so the kernel continues with that path. It keeps recent lookups in a cache in memory, so most steps do not read the disk.

**Follow-ups:**

1. **Logical against physical paths:** With `cd -L`, the usual default, the shell removes `latest/..` as text and keeps link names in `PWD`. With `cd -P`, each link is replaced before `..` is handled. From `/home/alice`, the command `cd latest` makes `pwd` print `/home/alice/latest`, while `pwd -P` prints `/mnt/releases/2026-03-01`. The command `cd latest/../config` ends in `/home/alice/config` with `-L` and in `/mnt/releases/config` with `-P`. The two differ only when a link is on the path. In this code, `cd` without `symlinks` gives the logical path, and `cd` with `symlinks` gives the physical one.
2. **Going back:** The shell keeps both directories as variables. `cd -` goes to `OLDPWD`, swaps the two values and prints the new directory. It fails when `OLDPWD` is not set. `run_cd_commands` models this rule with two local variables.
3. **Where the operating system starts:** Joining, cleaning and expanding `~` are text work, and they cannot tell whether a directory exists. The change itself is the system call `chdir`. It fails with `ENOENT` when a part of the path is missing, with `ENOTDIR` when a part is not a directory, and with `EACCES` when the user lacks search permission on a part. Too many links give `ELOOP`. I would not check first and call later, because the disk can change in between. I would make the call and report its error.
4. **Less memory:** Read the components from right to left and count the `..` that have not been used. If the count is above zero, the next name is dropped and the count falls by one. Otherwise the name belongs to the answer. This works because each `..` cancels the nearest earlier name that is not already cancelled. Any count left at the front would climb above the root, so it is dropped. `cd_low_memory` stores the answer, a few integers and, for `~`, one copy of the destination text. It still takes $O(L)$ time.
5. **Many calls:** Keep the stack between commands and do not rebuild it from text. A relative command without links then costs time linear in its argument, and the full text is built only when someone asks for it. If older directories must stay available, store each directory as a node with a name and a parent pointer. Then `..` follows one pointer. Links can live on the same tree of nodes, which also removes the repeated path building in part 3.

**Pitfalls:**

- Keeping empty components puts `""` on the stack, and the result then starts with `//`.
- Returning `""` for the root is wrong. Build the text as `"/" + "/".join(names)`.
- Popping from an empty stack crashes on `cd ..` at the root. The same can happen after a link with a short target.
- Cleaning the whole path before part 3 gives the wrong answer for `latest/../config`.
- Checking for a link only at the end misses a link in the middle of the path.
- Matching a link with a plain text prefix makes a link at `/a` change `/ab`.
- Replacing `~` with nothing turns `~/x` into `/x`, which is the wrong directory.
- Expanding every `~` in the text breaks `b/~` and `./~bob`.
- Loading `current_dir` before checking for an absolute destination gives `/a/etc` where `/etc` is right.
- Testing `component.startswith(".")` breaks names such as `.git`, `...` and `..a`.
- Starting a relative target from the root, or from the link itself, is wrong. It starts from the directory that holds the link.
- Detecting loops by repeated full paths, with the waiting components included, misses a link such as `/p` to `p/x`, because the path grows each time.
- `posixpath.normpath` keeps a leading `//`, and it knows nothing about `~` or links.

**How to say it in the interview:**

1. "I will treat this as text only. Let me confirm the empty destination, `..` at the root, and that the result never ends with a slash."
2. "The parent step removes the deepest directory I still have, so I keep the names on a stack."
3. "The kinds of destination differ only in where I start: `current_dir`, the root or home. I will put that choice in one helper, so part 2 is a small change. I will reject `~bob`, unless you want something else."
4. "For links, I check each name as I push it. If it is a link, I put its target in front of the remaining components, so `..` works on the real path."
5. "A set of visited links stops loops. It also rejects a path that uses one link twice, and I can fix that with a marker at the end of each target."
6. "Let me test the root, a trailing slash, `~bob`, `latest/../config`, a relative target and a loop of two links. Parts 1 and 2 are linear in the input length."
7. "A real shell does this inside its own process, calls `chdir`, and then updates `PWD` and `OLDPWD`."
