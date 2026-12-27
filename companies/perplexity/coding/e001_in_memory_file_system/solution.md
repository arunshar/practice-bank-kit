# e001: In-memory Unix-style file system, solution

**Clarifying questions:**

1. Does `mkdir` make missing parents, or only the last directory? Reports exist for both rules, so this is the first question to ask.
2. What do `touch`, `mkdir` and `ls` do on a bad path? I propose Python's built-in file errors, while `rm` and `rmdir` return `False`.
3. What does `mkdir` do when the directory exists?
4. Will relative paths and `cd` come later? The answer shapes the path code from the start.
5. How do `.` and `..` behave, also at the root and after a missing name?
6. May `rmdir` remove the current directory?

**Brute force:** Keep one flat dictionary from each full path to its type. `touch`, `rm` and lookups are short to write. `ls` and the empty check in `rmdir` must scan all $N$ entries, so with the longest path $L$ they cost up to $O(N \cdot L)$. Moving a directory would rewrite every path below it. The randomized test uses this model as its reference.

**Optimal approach:** Use a tree. A directory node holds a dictionary from name to child, and a file node holds its text. Both know their name and their parent. The key insight is that every command does the same first step: it turns a path into a place in the tree. Put that step in one helper, `_locate`, and each command becomes a few lines.

`_locate(path)` works in three steps:

1. It picks the start node. That is the root for a path that starts with `/`, and the current directory for any other path.
2. It splits the path on `/` and drops empty pieces. This handles repeated and trailing slashes.
3. It walks through all names except the last. A missing name or a file on the way raises an error. It returns the directory reached, the last name, and the target node or `None`.

The commands then differ only in what they do with the target:

| Command | Target missing | Target is a file | Target is a directory |
|---|---|---|---|
| `touch` | add a file | do nothing | error |
| `mkdir`, last name only | add a directory | error | error |
| `ls` | error | return its name | return sorted names |
| `rm` | `False` | remove it | `False` |
| `rmdir` | `False` | `False` | remove it if it is empty and allowed |
| `cd` | error | error | move there |

The recursive `mkdir` walks as far as the tree exists. It checks the remaining names before it adds the first node, so an error leaves nothing half made. After the first missing name, every later node is new, so no later name can meet a file.

The parent link gives `..` in one step, and `pwd` climbs the links to the root. The root is its own parent, so `..` at the root needs no special case.

Some listing titles call this a trie-based file system. The same structure is meant. It is a trie whose keys are whole names. A trie over single characters would make `ls` harder and would gain nothing here.

**Why it is optimal:** Let $L$ be the length of the path text. Take a correct `ls` on an absolute path to a file `x` with a long name. If the code skips one character of the last name, change that character. The answer must change, and the code cannot notice. So $\Omega(L)$ reads are needed in the worst case, and the walk matches this in expectation. An `ls` of a directory with $k$ entries must also return $k$ names, so it needs $\Omega(k)$ work. The sort adds a $\log k$ factor on top of that. Follow-up 5 shows how to move that cost to the writes, so I do not claim that the sort is the only good choice.

**Complexity:** Let $L$ be the path length, $k$ the entries in the listed directory, and $d$ the depth of the current directory.

| Operation | Time | Note |
|---|---|---|
| `touch`, `mkdir`, `rm`, `rmdir`, `cd` | $O(L)$ expected | Dictionary lookups are constant time on average. |
| `ls` of a directory | $O(L + k \log k)$ expected | This counts one name comparison as one step. |
| `ls` of a file | $O(L)$ expected | |
| `pwd` | $O(d)$ plus the length of the result | |

Memory is linear in the number of entries plus the length of all names and file texts.

**Variants:**

1. **Non-recursive `mkdir`:** `_locate` already checks that everything before the last name exists. If the target exists, raise `FileExistsError`. Otherwise add one node. This version is shorter than the recursive one.
2. **Command lines:** `CommandShell` splits the line with `shlex.split`, which handles quotes. A table maps each command name to its argument limits and its method. A new command is then one new row. Errors become text at this one place, so the file system itself knows nothing about output.
3. **Read and write:** `write_file` shares a helper with `touch`, because both must find or make a file. `touch` ignores the returned node, and `write_file` replaces its text.
4. **Project mode:** Spend the first minutes on the layout, the test command and the test names. Run the tests once before writing code. If an execution function is required, make it a thin layer like `CommandShell.execute`.
5. **Five parts:** The fifth part is unknown. Reading and writing, `mv`, `rm -r` and `find` are natural guesses, and each one reuses `_locate`.
6. **Many validation rules:** List every rule before you write code, and turn each one into an explicit check and a test. The table of commands and targets above serves as that list.

**Follow-ups:**

1. **Adding `cd`:** Only `_parse` knows where a path starts. For Part 3 it returns the current directory when the path does not start with `/`. No command changes, and the tests for Parts 1 and 2 still pass because absolute paths follow the same route as before. The one new rule in an old command is that `rmdir` refuses the current directory.
2. **Explaining in the middle:** Give the purpose, the reason and the contract in three short sentences. For example: "This helper turns a path into the directory above, the last name and the target. It is separate so that every command follows the same path rules. It raises an error if anything before the last name is missing." Then continue to code.
3. **`mv`:** Find the source node and the destination directory. Refuse to move the root, and refuse a destination inside the source. To check that, climb from the destination directory to the root and look for the source node. Then take the node out of the old dictionary, change its name and parent, and put it into the new one. The subtree itself is untouched, so the cost is $O(L + d)$, where $d$ is the depth of the destination.
4. **`rm -r`:** Removing one dictionary entry cuts off the whole subtree, so the edit itself takes constant time on average. Python frees the memory later. The nodes point to their parents, so they form cycles, and the garbage collector must free them. If the current directory is inside the removed part, I refuse, in line with `rmdir`. The check climbs from the current directory to the root. A real system may allow it and leave the process in a directory without a name.
5. **Large directory:** Cache the sorted list in the directory node and drop it when an entry is added or removed. Repeated `ls` calls then only copy $k$ names. If writes and lists alternate, keep the names in a balanced tree or a skip list, which costs $O(\log k)$ comparisons for each change. An API with pages would also help, since few callers want a million names at once.
6. **Threads:** Start with one lock around each public method. A check and the change after it must sit under the same lock, or two threads could both see that a name is missing. The current directory should belong to a session object for each user, because one shared `cd` would confuse the others. If the single lock becomes slow, use a read-write lock next. Locks on each directory come last, because `mv` then needs two locks in a fixed order.

**Pitfalls:**

- Code that rejects relative paths in Part 1 must be reworked in Part 3. Late bugs appear in that rework.
- `split("/")` returns empty strings for `/a//b/`. Without the filter, `ls("/")` looks for an entry with an empty name.
- A walk that does not check for a file on the way crashes on `/f/x`, because a file has no children.
- `ls` on a file must return the name only, and not the full path.
- A recursive `mkdir` that adds nodes while it walks can leave directories behind when a later name fails.
- `rm` must return `False` for a directory, and `rmdir` must return `False` for a file.
- Text cleanup with a function such as `posixpath.normpath` turns `/no/..` into `/`, so it hides a missing directory.
- A failed `cd` must leave the current directory as it was.
- A recursive walk fails on deep paths, because Python's default recursion limit is 1000. The code here uses loops.

**How to say it in the interview:**

1. "First I want to fix the rules. Does `mkdir` create parents, and what should happen on a missing path or a path through a file?" Write each rule down as a check or a test.
2. "I will use directory nodes with a dictionary of children, and file nodes. One helper will resolve every path, because I expect relative paths later."
3. Write the nodes and the helper. Say in one sentence what the helper returns and when it raises.
4. Write `touch`, `mkdir` and `ls`, and run the Part 1 tests at once. Then add `rm` and `rmdir`, and run both sets.
5. For Part 3, say: "Only the start node changes." Add `cd` and `pwd`, then test `..` at the root, `cd` into a file, and a relative path in every old command.
6. Close with the cost: "Each command is linear in the path length, and `ls` adds a sort of the names." Keep a few minutes for the final test run. The source says that some interviewers allow debugging past the scheduled end, but do not count on that.
