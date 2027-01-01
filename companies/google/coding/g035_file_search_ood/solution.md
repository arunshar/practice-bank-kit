# g035: Solution notes

**Clarifying questions:**

- Which criteria must I support now, and which ones are likely to come later?
- Can criteria combine with AND, OR and NOT, or only with AND?
- Is the tree in memory, or do I call a file system API?
- Should the search recurse into subdirectories, and can directories themselves match?
- What form should the results take: paths, file objects, or a stream?
- Will the same tree serve many queries, which would justify an index?

**Brute force:**

A brute force writes one method per criterion, such as `findBySize` and `findByExtension`, and then one more method for every combination. Each call walks the tree once, so a single query costs $O(n)$ time for $n$ nodes. The real cost is in design. Every new combination needs a new method, so the method count grows with the number of criterion subsets, roughly $2^c$ for $c$ criteria. Interviewers mark this down because the code is closed to extension.

**Optimal approach:**

The key insight is that a filter is a predicate object with one method, `matches(file)`. Every criterion becomes a small class that implements this interface: `SizeFilter`, `ExtensionFilter` and `NameFilter`. The combinators `AndFilter`, `OrFilter` and `NotFilter` also implement the same interface, and they hold child filters. This is the Composite pattern with Strategy-style leaves, so any boolean expression of criteria is a tree of filter objects.

The `FileSearcher` knows nothing about the criteria. It walks the directory tree with an explicit stack and yields each file for which `filter.matches(file)` is true. A new criterion needs one new class and no edit to the searcher, which is the open/closed principle in practice. Operator overloads (`&`, `|`, `~`) make queries read naturally, as in `ExtensionFilter("txt") & SizeFilter(">", 2000)`.

**Why it is optimal:**

Any correct single query must look at every file at least once, because an unseen file could match. That gives a lower bound of $\Omega(n)$ per query with no precomputation, and the walk meets it. Each node is pushed and popped once, and each filter tree node is evaluated at most once per file. Short-circuit evaluation in AND and OR can only reduce that work. For repeated queries, the index variant beats a walk when few files match. Each binary search costs $O(\log n)$ and copying $m$ matches costs $O(m)$, but the code also sorts the matching paths, which costs $O(m \log m)$.

**Complexity:**

- Single query: $O(n \cdot q)$ time, where $q$ is the number of nodes in the filter tree. Short circuits often make it smaller. The stack holds the unvisited siblings along the current path, so it uses $O(d \cdot b)$ space for depth $d$ and branching factor $b$. The cycle guard can grow to the number of directories, so extra space is $O(n)$ in the worst case. These bounds treat each path as one unit. The code builds a full path string for every node it pushes, so the time also grows with the total length of those paths, and the space also grows with the length of the paths that are still on the stack.
- Top k: $O(n \cdot q + n \log k)$ time and $O(k)$ space for the heap.
- Index build: $O(n \log n)$ time and $O(n)$ space. A query on $e$ extensions and a size range costs $O(e \log n + m \log m)$, including sorting the $m$ output paths. A range count costs $O(\log n)$.

**Variants:**

- **Filter spec:** `build_filter(spec)` turns a nested dictionary into the same filter tree with one recursive function. Each key maps to one filter class, so the parser stays small. This variant matters when the query comes from a UI or an API.
- **Depth limit:** The stack stores the depth of each node, and the walk stops expanding directories at `max_depth`. A non-recursive search is depth 1.
- **Top k:** The walk feeds a min-heap of size $k$. A new file replaces the heap top only when it is larger. The cost is $O(n \log k)$, which beats a full sort when $k$ is small.
- **Repeated queries:** `FileIndex` hashes files by extension into buckets. Each bucket and one global list are sorted by size. A size range then costs two calls to `bisect`, and the count of files in a range is the difference of two indices. This plays the role of a prefix sum over a sorted array, which matches the topic of arrays, hashing and prefix sums.
- **Directories in results:** The flag `include_dirs` tests directories against the filter as well. Size and extension filters rarely match a directory, so name filters are the usual case.

**Follow-ups:**

1. **New criterion:** Add one class that implements `matches`, such as `ModifiedAfterFilter(timestamp)`. The searcher, the combinators and the existing filters stay unchanged. If the spec parser is in use, add one key to it.
2. **Millions of files on disk:** Use `os.scandir` so each directory read returns names and cached metadata together. Read only the metadata that the filter needs. Put cheap name and extension checks before `stat` calls, because `stat` hits the disk. For repeated queries, keep a persistent index and update it from file system change events, which is how desktop search tools work. Directory walks can run in parallel across a thread pool because the work is bound by I/O.
3. **Symlink cycles:** Either do not follow symlinks by default, or keep a visited set keyed by the real identity of each directory (device and inode on Unix). The code keys the set by object identity, which models the same idea. One side effect is that a directory reachable by two paths is listed only once, under the first path the walk reaches. A cycle then costs one extra lookup and no infinite loop.
4. **Streaming:** `iter_search` is a generator, so the caller receives each match as soon as the walk finds it. The caller can stop early, for example after the first match, and the walk stops with it. `search` is a thin wrapper that collects the stream into a list.
5. **Cheap child first:** Give each filter an estimated cost, and let `AndFilter` sort its children by cost so cheap checks run first. The code in `solution.py` keeps the caller's order and does not implement this sort. For AND, the best order also uses selectivity: run the child that rejects the most files per unit of cost first. A name check is cheap, and a content search inside the file is expensive.
6. **Testing:** Unit test each filter, including extension edge cases such as `.bashrc` and `x.tar.gz`. Test the combinators against truth tables. Test the walk on empty, single-file, very deep and cyclic trees. Finally, run a seeded randomized test that builds random trees and random filter expressions and compares the searcher with a simple recursive reference. The test file does all of these.

**Pitfalls:**

- Treating `.bashrc` as having the extension `bashrc`, or forgetting that `NOTES.TXT` should match `txt`.
- Allowing a filter to match a directory by accident, for example a size filter `< 100` on a directory whose size field is 0.
- Recursion on a deep tree. Python's default recursion limit is about 1000, so a chain of 5000 directories crashes a recursive walk. The code uses an explicit stack.
- Pushing children onto the stack in their given order, which reverses the output order. Push them reversed to keep pre-order.
- An empty OR. It should either be rejected or match nothing, and the choice must be stated. This code rejects it.
- Size comparison with the wrong boundary, such as `>` when the interviewer meant "at least".
- Putting the walk logic inside each filter. That couples traversal to criteria and breaks the design.

**How to say it in the interview:**

1. Ask the clarifying questions, then state the assumptions on extensions, recursion and the output format.
2. Name the two abstractions: a `File` tree node and a `Filter` interface with one method, `matches(file)`.
3. Implement two leaf filters (size and extension) and one combinator (AND), then show that OR and NOT follow the same shape.
4. Implement `FileSearcher.search` as an iterative DFS that yields paths, and walk through the example tree for `txt AND size > 2000`.
5. Give the complexity, $O(n)$ per query, and argue that no single query can do better without an index.
6. Close with extension points: a new criterion is one class, streaming comes from the generator, and an index handles repeated queries.
