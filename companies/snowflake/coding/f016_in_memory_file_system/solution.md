# Solution f016: In-memory file system

**Clarifying questions:**

- Are paths well formed? The well-known form of this problem, LC 588, assumes so. I check anyway and raise `ValueError`.
- What happens on a missing path, or when a file sits where a directory is needed? I raise a separate built-in error for each case.
- May a file and a directory share a name in one directory? I assume no.
- Does `mkdir` on an existing directory fail? No, it does nothing.
- How large do directories and files get, and is `ls` more common than creation? This decides how to keep the names sorted.
- For the follow-ups, is delete recursive, and may `mv` overwrite? I ask for an explicit flag, and I never overwrite.

**Brute force:** Keep one flat dictionary from each full path to its text, with a marker for directories. Reading a file is one lookup. `ls` must scan all $n$ paths to find those directly below the target, which costs up to $O(nL)$ time for paths of up to $L$ characters. A move of a directory must also scan all the paths and rewrite each one below the source. The randomized test uses this version as its model.

**Optimal approach:** Store the tree itself. A directory node holds a dictionary from a name to a child node, and a file node holds its text. This structure is often called a trie whose edges are path names.

The key insight is that every operation is a walk along the names of one path, plus a small local step at the end.

- One helper checks the path and splits it into names.
- A second helper walks down and raises an error at the first missing name or at a file in the middle.
- A third helper walks down and adds missing directories. `mkdir` and `addContentToFile` share it.
- `ls` sorts the names of one directory, or returns the last name of the path for a file.

A file keeps a list of text pieces. An append adds one piece and copies no old text, and a read joins the pieces. I use two node classes, so a file cannot have children by mistake. One class with an `is_file` flag also works and is quicker to type.

A failed call changes nothing. The walk can meet a file only before the first missing name, because every node after that name is new and is a directory. So the error comes before the first new directory.

**Why it is optimal:** A read must produce the whole text, so it needs time proportional to the output. It must also look at the names in the path, because one changed character can turn a stored path into a missing one. Hashing the names and joining the pieces matches both costs in expectation.

For `ls`, suppose the names can only be compared with each other. Creating $k$ names in any order and listing them once sorts them, so the creations and the listing together need $\Omega(k \log k)$ comparisons in the worst case. Sorting on read reaches this bound for one listing. It repeats the work when nothing changed between two listings, and follow-up 3 covers that case.

**Complexity:** Let $L$ be the path length in characters, $k$ the number of entries in the listed directory, $c$ the length of the added text, and $C$ the length of the whole file. Times are expected values, because Python dictionaries use hashing.

| Operation | Time |
|---|---|
| `ls` on a directory | $O(L)$ plus $O(k \log k)$ name comparisons |
| `ls` on a file | $O(L)$ |
| `mkdir` | $O(L)$ |
| `addContentToFile` | $O(L)$, amortized over list growth, because the text object is shared and not copied |
| `readContentFromFile` | $O(L + C)$ |
| `delete` | $O(L)$ to unlink, plus the time to free the removed nodes |
| `mv` | $O(L_1 + L_2)$ for the two paths, whatever the size of the moved directory |

In a language that copies the added text, an append costs $O(L + c)$. The space is $O(n + S + T)$, where $n$ is the number of entries, $S$ is the total length of their names, and $T$ is the total length of the text. Empty pieces are never stored, so the number of pieces is at most $T$.

**Variants:** The source has a bare title for a version with delete. The answer to follow-up 1 covers it.

**Follow-ups:**

1. **Delete:** Walk to the parent, check that the name exists, and refuse a directory with entries unless `recursive` is true. Then remove one dictionary entry. The whole subtree becomes unreachable at once. CPython frees its $m$ nodes inside the same call, so the call still takes $O(m)$ time in total. If that pause matters, I would hand the removed node to a background worker.
2. **Move:** Walk to the source entry and to the parent of the destination. Reject the root, a missing source, a destination below the source, a missing parent and an existing destination. Then add the node under the new parent and remove the old entry. The node keeps its children, so nothing below it is touched. The check for a destination below the source is needed, because such a move would cut the subtree off from the root and form a cycle. The check compares lists of names, since a text prefix test would wrongly treat `/ab` as part of `/a`. If the interviewer wants the shell behavior, a destination that is an existing directory becomes `destination + "/" + name` before the checks.
3. **Order of names:** A dictionary with a sort on read makes creation cheap and costs $O(k \log k)$ per listing. A balanced tree or a skip list costs $O(\log k)$ comparisons per creation and $O(k)$ per listing, so it is better when listings are far more common than changes. Python's standard library has no sorted map. `bisect.insort` on a list finds the place in $O(\log k)$ comparisons but shifts up to $k$ items. A simple middle way is to cache the sorted list in each directory and drop it when an entry is added or removed. I would write the sort on read first, because it is short and clear.
4. **Threads:** I would start with one lock around each public method, because the check and the change must happen together. If reads dominate, a read-write lock lets readers share. Locks per directory allow more parallel work. A walk then locks the child before it releases the parent. A move needs two parents, so two moves could wait on each other. The simplest safe rule is one extra lock that allows a single cross-directory move at a time, plus a fixed order for the two parent locks. If one parent lies above the other, the move must lock the upper one first. Otherwise it can block a walk that comes down from above.
5. **Restart:** I would append each successful change to a log on disk and flush it before I confirm the call. A snapshot from time to time keeps the log short. Recovery loads the last snapshot and replays the later entries. Each entry has a sequence number, because replaying an append twice would double the text.
6. **Relative paths:** I would keep the current directory as a list of names. A relative path starts from that list, `.` is skipped, and `..` removes the last name if there is one. The result is an absolute path, and the old code handles it. This text rule is enough here, because the system has no symbolic links. It does accept `/no/../a` when `/no` is missing, while a real system would reject it. I would ask which one is wanted.

**Pitfalls:**

- `ls` on a file must return the name of that file. Returning the listing of its parent is a common mistake.
- `addContentToFile` must create the missing directories above the file.
- A second `addContentToFile` appends. It must not replace the old text.
- `"/".split("/")` gives two empty strings, so the root needs its own case.
- Dropping empty names without a check makes `/a//b` and `/a/b` the same path. Agree on that rule or reject the path.
- A test such as `if not content` cannot tell a missing file from an empty one.
- A recursive walk fails on paths deeper than Python's default recursion limit of 1000. The loops here have no such limit.
- `mv` must finish every check before its first change, or a failed move can lose the entry.

**How to say it in the interview:**

1. "I will restate the four calls with one small example, and I will ask what to do with invalid paths and with files used as directories."
2. "A flat dictionary of full paths reads quickly, but `ls` would scan everything. The data is a tree, so I will store a tree."
3. "A directory has a dictionary of children, and a file has its text. I will write one function that splits the path, one that finds a node and one that creates missing directories."
4. "The four methods are then a few lines each. I sort the names when `ls` is called, and I can explain when a sorted structure is better."
5. "I will run tests now: `ls` on the empty root, `ls` on a file, two appends, `mkdir` on an existing path, and a path that goes through a file."
6. "For delete and move, I change entries in the parents only. The main risk in a move is a destination inside the source, so I check that before I change anything."
