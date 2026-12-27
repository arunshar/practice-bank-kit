# Solution r012: File system directory manager

The report holds only a short summary, so the questions below matter more than usual. The code follows the assumptions in question.md.

**Clarifying questions:**

- Is this an in-memory model, or should it call the real operating system? I assume an in-memory model.
- Do the calls take a name in the current directory, or a full path? I assume a name, and only `change_directory` takes a path.
- How does the current directory change? I add `change_directory` and `working_directory`.
- What does delete do with a directory that has entries? I refuse it unless the caller passes `recursive=True`.
- Can a file and a directory share a name in one directory? I assume no.
- Do files hold content? I assume no, because the report only creates them.
- Should the listing be sorted, and should it show which entries are directories? I assume yes to both.
- For search, do you want an exact name, a prefix or any part of a name? Is search more common than change? The answers decide the index.

**Brute force:** Keep one flat dictionary from each full path to its type. Creating an entry is one lookup. Listing, deleting a directory and searching must each compare the current path with all $n$ stored paths. With paths of up to $L$ characters, each of these calls costs $O(nL)$ time. A deep chain also stores the same long prefix again and again, which can take $O(n^2)$ space. The randomized test uses this version as its model.

**Optimal approach:** Store the tree itself. Each entry has a name, a link to its parent and, if it is a directory, a dictionary from a name to a child. The manager also holds one reference to the current directory.

The key insight is that the four reported operations touch only the current directory. The tool already holds that directory, so it needs no walk from the root. Depth therefore has no effect on create or delete, except that a recursive delete must eventually free the entries it cuts off.

- Create checks the name, checks the dictionary and adds one child.
- Delete checks the name and the flag, and then removes one dictionary entry. The whole subtree is cut off at once.
- List sorts the names first and adds the `/` mark after that.
- Change directory walks from the root or from the current directory. It uses a local variable, and it moves the manager only when every part of the path worked.
- Working directory climbs the parent links and reverses the names.

The root is its own parent, so `..` at the root needs no special case. A file has `children = None`, which keeps it apart from an empty directory with `children = {}`.

**Why it is optimal:** A create or a delete must read the name, because one changed character can change the answer. That takes time proportional to the length of the name, and hashing matches it in expectation. `working_directory` takes time proportional to its output.

For listing, suppose names can only be compared with each other. Creating $k$ names in any order and listing them once sorts them, so the two steps together need $\Omega(k \log k)$ comparisons in the worst case. Sorting on each listing reaches this bound for one listing. It repeats work when nothing changed in between, and a cached sorted list per directory fixes that.

**Complexity:** Let $k$ be the number of entries in the current directory, $m$ the number of entries in a deleted subtree, and $P$ the length of a path in characters. Names count as constant length, and times are expected values because dictionaries use hashing.

| Operation | Time |
|---|---|
| `create_file`, `create_directory` | $O(1)$ |
| `delete` | $O(1)$ to cut the entry off, and $O(m)$ later to free the memory |
| `list_contents` | $O(k \log k)$ |
| `change_directory` | $O(P)$ for the given path |
| `working_directory` | $O(P)$ for the returned path |

The space is $O(n)$ entries, because each entry stores only its own name. Parent links form reference cycles in Python, so the garbage collector frees a deleted subtree at some later time.

**Variants:** The base class searches by walking the subtree of the current directory with its own stack. With only parent and child links this is the best possible in the worst case. If the search skipped an entry, that entry could have been a match.

`FastSearchDirectoryManager` keeps two more structures in step with the tree:

1. A dictionary maps each name to the set of entries with that name. `find(name)` reads one set.
2. A sorted list holds the distinct names. All names with one prefix stand next to each other in it, so `find_prefix` finds the first one by binary search and reads on until the prefix stops matching.

Both searches must then drop entries outside the current directory. The code climbs the parent links of each candidate until it meets the current directory or the root.

Let $n_s$ be the number of entries below the current directory, $c$ the number of candidates in the whole tree, $h$ the depth of the tree and $u$ the number of distinct names. The times below leave out the cost of building and sorting the result paths, which is the same in both classes.

| Call | `DirectoryManager` | `FastSearchDirectoryManager` |
|---|---|---|
| `find` | $O(n_s)$ | $O(1 + c h)$ |
| `find_prefix` | $O(n_s)$ | $O(\log u + c h)$ |
| create | $O(1)$ | $O(1)$, plus $O(\log u)$ comparisons and up to $u$ list shifts when the name is new |
| delete | $O(1)$ | $O(m)$, plus $O(u)$ when a name disappears |

The index is not better in every case. If the current directory is small and thousands of other directories hold a file called `README`, the plain walk is faster. The index also makes each delete visit the whole subtree.

**Follow-ups:**

1. **Deep nesting (from the source):** I use loops with an explicit stack, because Python's default recursion limit is 1000 and a recursive walk would fail on a deeper tree. Each entry stores its own name and a parent link. A chain of $n$ directories then takes $O(n)$ space, while stored full paths could take $O(n^2)$. The tool keeps a reference to the current directory, so create, delete and list cost the same at depth 3 and at depth 30,000. The tests run a tree of depth 30,000. Only the calls that read or return a path pay for depth.
2. **Search (from the source):** I start with the walk, because it is short and correct. If search is frequent, I add the index from a name to its entries, and I update it in the same call that changes the tree. A sorted list of names answers prefix queries. A trie or a balanced tree avoids the list shifts when there are many new names. For a match on any part of a name, I would index every group of three letters and then check each candidate. For a search limited to one subtree, I could number the entries in depth-first order, so a subtree becomes one range of numbers. That makes the subtree test $O(1)$, but inserts must renumber entries, so it suits a tree that rarely changes.
3. **Delete by path:** The target may now be the current directory or a directory above it. I climb from the current directory to the root and check whether I meet the target. If I do, I refuse the call. The other choice is to move the user to the parent of the deleted directory. Without this check, the current directory would point into a subtree that is cut off, and new files would silently be lost.
4. **Move and rename:** I unlink the entry from the old parent, link it under the new one and set its parent link. The children stay untouched, so the cost does not depend on the size of the directory. First I check that the new parent is not the entry itself or below it, because that would create a cycle. I also check that the name is free in the new parent. The name index stores entries and not paths, so a move leaves it unchanged. A rename moves one entry from one name set to another. An index that stored full paths would need an update for every entry below.
5. **Threads and sessions:** I split the class in two. One shared tree holds the entries and the index, and a small session object holds one current directory. I would begin with one lock around each public call, because the check and the change must happen together. A read-write lock helps when most calls only read. A user can now delete a directory that another user is in. I would mark every deleted entry, and each session would check the mark on its current directory before it acts.
6. **Persistence:** I would use one table with `id`, `parent_id`, `name` and `is_directory`. A unique constraint on `(parent_id, name)` enforces the one-name rule even with concurrent writers. The root is a normal row, so the other rows never have a null parent. An index on `name` supports exact search, and prefix search too if the index order fits the text comparison. A recursive query lists or deletes a subtree. Storing the full path in each row makes subtree reads simpler, but then a move rewrites every row below.

**Pitfalls:**

- Adding `/` before sorting gives the wrong order. As text, `a!` comes before `a/`, although the name `a` comes before `a!`.
- A test such as `if not entry.children` cannot tell a file from an empty directory. Compare with `None`.
- `change_directory` must not move step by step on the object itself, or a path that fails halfway leaves the user in the wrong place.
- `f/..` must fail when `f` is a file. Simplifying the path as text first would hide that error.
- A recursive delete must also remove every entry below from the search index, or `find` returns paths that no longer exist.
- Only one of several entries with the same name may be deleted, so the index needs a set of entries for each name.
- A subtree test on path text treats `/ab` as part of `/a`. Climb the parent links or compare whole names.
- A silent recursive delete loses data. Ask about it before you write the code.

**How to say it in the interview:**

1. "I will confirm the scope first. This is an in-memory tree, the calls act on the current directory, and I need a way to change it. I will also ask what delete does with a directory that is not empty."
2. "Each entry has a name, a parent and, for a directory, a dictionary of children. The manager holds a reference to the current directory, so create and delete do not depend on depth."
3. "I will write create, delete and list first, and then change directory. I will run a short example after each one."
4. "Now I will test the edges: a taken name, `..` at the root, a path through a file, and a delete of a directory with entries."
5. "For deep trees, I use loops and parent links. That avoids the recursion limit and repeated path text."
6. "For search, I start with a walk. If search is frequent, I add an index from a name to its entries, and I explain that each delete then costs more."
