# l033 solution: Services affected by deleted paths

The source gives the three parts and one example manifest, with no expected output. The exact rules come from the Assumptions in `question.md`.

**Clarifying questions:**

- Does a write to a deleted path count, or only a read?
- Can a deleted path be a directory? Does deleting it remove everything below it?
- If a service reads a whole directory and one file inside it is deleted, is the service affected?
- Does each key hold one path or a list of paths?
- Does part 3 want one combined answer or one list per deleted path? What does the order mean?
- When a service is affected, are all of its outputs bad?
- Can services depend on each other in a cycle?
- Are the paths already in a normal form, with no `..` and no doubled slashes?

**Brute force:** Compare every listed path with every deleted path. For the chain, go over all pairs of services again and again until no new service is found. Let $S$ be the number of services, $P$ the number of listed paths, $K$ the number of deleted paths, and $L$ the longest path in parts.

- Parts 1 and 2 take $O(P K L)$ time.
- The chain can need $S$ rounds, and each round compares written paths with read paths. That is $O(S P^2 L)$ time.

**Optimal approach:** The three parts build on each other.

1. **Exact match:** Put the deleted paths into a hash set, and keep each service with a path in the set.
2. **Directory tree:** Store the listed paths in a trie, which is a tree with one node per path part. Each node keeps the services that list exactly that path. A deleted path leads to one node, and the services at and below that node are the answer.
3. **Service chain:** Run breadth-first search (BFS) over services. The start set is the answer of part 2. For each service taken from the queue, look up its written paths in a trie of the read paths. Every new reader joins the queue.

4. **One ordered list per deleted path:** Run step 3 with that path alone. Then apply Kahn's topological sort to the affected services. It counts how many writer outputs each service still waits for, and it repeatedly takes a service that waits for none. A heap holds the ready services, so ties are broken by name.

The source suggests an edge from $u$ to $v$ when the path that $u$ writes equals or is a prefix of the path that $v$ reads. The code uses that rule and compares whole path parts. A raw string prefix test would be wrong.

The key insight is that a bad output behaves like a deleted path for its readers. One lookup therefore serves both the deletion and the chain, and the graph between services never has to be built.

That matters for the combined answer, because the graph can be huge. If 10,000 services all write `/hub` and all read below `/hub`, the graph has about $10^8$ edges. The code avoids this by cutting a subtree out of the trie after its first scan. All of its services are already known, so a second scan cannot find anything new.

The code keeps reads and writes in two tries. A deletion looks in both, and a bad output looks only in the read trie.

For part 2 alone there is a shorter answer. Put the deleted paths into a set, and test every prefix of every listed path. I would write that first if the interviewer has not mentioned the chain yet.

**Why it is optimal:** This argument covers the combined answers of parts 1 to 3. It does not cover the ordered lists. Suppose that an algorithm reports a service as safe without looking at one of its listed paths. That path could be equal to a deleted path, and the algorithm would give the same answer and be wrong. So every correct algorithm must look at all listed paths of every safe service. When all services are safe, that is all $P$ paths. The same argument covers the $K$ deleted paths when there is at least one listed path. The time is therefore at least $\Omega(P + K)$. The solution reads each path a constant number of times, so for paths of bounded length it matches this bound, apart from sorting names.

**Complexity:** Let $T$ be the total number of path parts in the manifest and the deleted list, and let $A$ be the number of affected services. Hash operations count as $O(1)$ expected time.

- Part 1 takes $O(T + S + A \log A)$ time.
- Part 2 takes $O(T + S + A \log A)$ time.
- The combined answer of part 3 takes $O(T + S + (P + S) \log S)$ time. Each lookup sorts the readers that it finds, and all lookups together return at most one service per listed read path. Each affected service leaves the queue once, so each written path is looked up once. Each trie node is scanned at most once.
- Parts 2 and 3 take $O(T + S)$ space.
- `impact_per_path` repeats part 3 and the ordering step for each of the $K$ distinct deleted paths. The ordering step is described under follow-up 2. It counts up to $O(WS)$ writer, output and reader combinations for $W$ written paths, and the heap adds $O(S \log S)$. Trie scans of nested output paths add to this.

**Variants:**

1. **Tree picture:** Collect every prefix of every listed path as a tuple of parts, and sort the tuples. A parent sorts directly before its children, so the sorted order is the printing order. A node is deleted when its own path is in the deleted set or when its parent is deleted. The output has indentation that grows with depth, so one very deep path gives quadratic output.
2. **Readers of a parent directory:** The walk from the root to a deleted path passes every directory above it. With `either_direction=True`, the code also collects the services on that walk and then empties those nodes. The time bound does not change. The flag can only add services. I would ask which rule the interviewer wants, because a backup job probably survives one missing file while a job that needs a complete directory does not.

**Follow-ups:**

1. **Why is it affected:** Store, for each service, the service that led to it. Following these links back gives the chain. BFS finds services in order of distance, so each chain is a shortest one. The stored links take $O(S)$ space, while writing out all chains can take $O(S^2)$ for one long line of services.
2. **Repair order:** This is the ordering step of `impact_per_path`, run once on the combined affected set. Use topological sort on the affected services only. A service can run when all affected producers of its inputs are done. The code keeps the ready services in a heap, so the order is the same on each run. This step counts every combination of a writer, one of its output paths and a reader. With $W$ written paths that can be $O(W S)$ combinations, so it costs more than part 3. Writers of the same path share one stored reader set, which keeps the memory small when many services write one directory. Each distinct output path scans its own subtree of the read trie, so nested output paths scan some nodes more than once. If some services never become ready, a cycle exists, and the code raises an error that lists the blocked services. A team could then merge the cycle into one unit or choose a starting point by hand.
3. **Many requests:** Build the tries once and never cut them. Each request keeps its own set of scanned nodes, so it still scans each node at most once. One request then costs only what it touches. When a service changes its manifest entry, remove its old paths and add the new ones.
4. **Two producers:** It depends on whether the producers write separate parts or full copies. With separate parts, the reader is affected, and this is the rule in the code. With full copies, the path goes bad only when all of its producers are affected. That needs a counter per path that starts at the number of producers and drops by one for each affected producer. The path turns bad at zero.
5. **A safe tool:** Make it a read-only check that prints the affected services, their owners and the chain from `impact_chains`. Run it in the review of each deletion request, and block the request when the list is not empty. Then rename the path for a waiting period before the real deletion, so that a missed reader fails while recovery is still easy.
6. **Wrong manifest:** Compare the manifest with storage access logs. A read in the logs that the manifest does not list is a missing dependency. A listed path with no access for a long time is probably stale. The answer of this code is only as good as the manifest, and I would say that in the tool's output.

**Pitfalls:**

- Testing with `startswith` on raw strings. Then `/data/log` looks like the parent of `/data/logs`. Compare whole parts.
- Forgetting services that only write to a deleted path.
- Treating other writers of a bad path as affected. The chain goes from writer to reader.
- Following the chain by recursion. A chain of 3,000 services passes Python's default recursion limit of 1000.
- Using topological sort to find the affected set. It fails on a cycle, while BFS with a visited set handles one. Sort only after the set is known, and say what happens on a cycle.
- Reading the words about a shared parent prefix as "siblings are affected". Confirm the rule first. The sibling reading would make `svcC` affected by the loss of `/data/raw/orders`.
- Looping over a single path string as if it were a list.
- Counting a service that reads its own output as a cycle in the repair order. A job that keeps a state file does this.
- Passing one string where a list of paths belongs. Python would read it letter by letter, so the code rejects it.
- Loading JSON with a repeated service name. Python keeps only the last copy, so `parse_manifest` rejects it.

**Tests:** All functions agree with a brute force on seeded random cases, 3,000 for the queries and 500 for the tree picture. These cases include cycles, the root path, trailing slashes and single path strings. Larger tests cover a chain of 3,000 services, a path with 5,000 parts and the case of 10,000 services that share one directory.

**The AI-assisted round:** The source reports that the editor has a built-in assistant and that both sides often lose the first few minutes to it. It calls tool speed the main cost of the round. It also advises against over-building part 1, and it says that the same trie with values at each node helps in a typeahead design round. Load the manifest into the assistant's context first. State the three parts and your rules, then ask it for the trie and the sort. Read what it writes, dry-run example 1, and ask it to add tests for `log` against `logs`, a cycle and two overlapping deletions. The source also advises practicing Kahn's sort until you can write it in under 5 minutes.

**How to say it in the interview:**

1. "I want to fix the rules first. Does a write count, does deleting a directory delete its content, can there be cycles, and do you want one list per deleted path?"
2. "For exact matches, I put the deleted paths into a set and scan the manifest once."
3. "For directories, I store the listed paths in a trie by path part. A deleted path is one node, and everything below it is gone. Working with parts avoids the `log` and `logs` mistake."
4. "For the chain, a bad output acts like a deleted path for its readers. So I run BFS over services and use the same trie lookup."
5. "I cut out each subtree after I scan it. The total work is then linear in the manifest size plus the sort, even if the service graph is dense."
6. "For the list per deleted path, I run that search for one path and then sort the result with Kahn's method. I would test a shared name prefix, a writer-only service, a cycle and the root."
