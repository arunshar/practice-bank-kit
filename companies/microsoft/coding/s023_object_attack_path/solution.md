# Solution s023: Attack-path classes with a function that validates or builds a path

**Clarifying questions:**

- Must the path use every given node and edge, or do I search for a path inside a larger graph? I assume that it uses all of them.
- Are the inputs already in path order? I assume that they are not.
- What does an invalid input return? I return `None`, and I raise `ValueError` only for bad field values.
- How is severity computed? I assume the largest criticality over nodes and edges, and I keep the rule in one function.
- Is one node a path? I assume yes, and I treat an empty input as invalid.

**Class design:**

- `Node` is a concrete class, because the input has a plain `node` type. `VirtualMachine` and `Database` each add one field.
- `Edge` holds real node references. The JSON reader turns ids into nodes once, at the border of the program.
- All classes are frozen data classes. Two paths can share one node safely, because no caller can change it.
- `AttackPath` checks its own order in its constructor. Every `AttackPath` made through the constructor is therefore a real path.
- The JSON code sits outside the classes, so a new input format does not touch the model.

**Brute force:** Try every order of the $n$ nodes. For each order, compare its $n - 1$ consecutive pairs with the given edges. This costs about $O(n! \cdot n)$ time with hashed pairs, so it only works for a few nodes. The tests use this idea as the reference answer.

**Optimal approach:** On a path, each node has at most one edge going out and at most one edge coming in. The function checks that property first, and then it walks the path once.

1. Map each id to its node. Reject an empty input and a repeated id.
2. Require exactly $n - 1$ edges.
3. Read each edge. Reject an unknown endpoint, a self-loop, a second edge out of a node, and a second edge into a node. A repeated edge fails the same check.
4. Start at the node that has no incoming edge. The $n - 1$ edges have $n - 1$ different targets, so exactly one such node is left.
5. Follow the outgoing edges and collect nodes and edges.
6. Accept only when the walk collected all $n$ nodes.

The last step is the key point. The edges `0>1, 2>3, 3>2` on four nodes pass every check in steps 1 to 3. The walk from node 0 stops at node 1, so the count shows that two nodes were never reached.

The walk ends without a visited set. Suppose that it came back to a node. The first repeated node would be the start, which has no incoming edge, or a node with two incoming edges. Step 3 excludes both cases.

**Why it is optimal:** For a valid path, the function must read the criticality of every node and every edge. If it skipped one, that value could be the largest, and the severity would be wrong. So $\Omega(V + E)$ time is needed in the worst case, and the method matches that bound.

**Complexity:** `build_attack_path` takes $O(V + E)$ expected time, because it uses hash maps, and $O(V + E)$ extra space. The walk is a loop, so a path of 100,000 nodes does not reach Python's recursion limit.

**Variants:**

- **Validate only:** `is_ordered_path` checks that the ids are distinct and that edge $i$ joins node $i$ to node $i + 1$. It takes $O(V)$ expected time, because it returns at once when the edge count is wrong.
- **Source to target:** `is_path_between` builds the path and compares its two ends. The cost is the same as for the base problem.
- **Search a larger graph:** `find_attack_path` runs one breadth-first search that starts from every internet-connected virtual machine together. The first sensitive database that leaves the queue is at the smallest distance. The starts and the neighbors are visited in ascending id order, so each layer comes out in the order of its smallest id list. This settles ties. The search takes $O(V + E)$ expected time plus sorting, which adds at most $O((V + E) \log V)$.
- **Other systems in the round:** The same steps apply. Name the objects, state the rules that must hold, write the interface, and then code one real operation.
- **Verbal variant:** These short answers cover the topics.
  - **Abstract class against interface:** An abstract class can hold shared fields and code, and a class usually extends only one. An interface states what an object can do, and a class can implement several.
  - **Polymorphism:** The caller uses a base type, and the program picks the method of the actual object at run time. New types then work without changes to the caller.
  - **Vtable cost:** In a typical C++ compiler, each object with virtual methods stores one pointer to a table of function addresses. A virtual call adds an indirect jump, and it often prevents inlining.
  - **Idempotency:** An operation is idempotent when running it twice has the same effect as running it once. A service often gets this by storing a request key with the first result.

**Follow-ups:**

1. **Class, abstract class or interface:** `Node` stays concrete because plain nodes exist. The severity rule is the part that may vary, so I would give it an interface once a second formula appears. In Python this is a function type, and in C# it would be an `ISeverityRule` with one method. I would make `Node` abstract only if every resource had to have a specific type.
2. **Inheritance or composition:** A virtual machine is a node in every place that uses nodes, and the tree has only two levels, so inheritance fits. I would switch to composition when traits start to mix. For example, a database can also be reachable from the internet. Then a `Node` would hold a list of traits, such as `InternetExposure` and `SensitiveData`.
3. **New severity formula:** The formula already sits in one function, `_max_severity`. I would add a `severity_rule` argument to `build_attack_path`, with that function as its default. The rule receives the ordered nodes and edges, so it can weigh the last node more or add the values. The path code does not change.
4. **Status transitions:** I would keep the status outside the frozen path, in an `AttackPathCase` object that owns it. An enum with a table of allowed moves is enough for three states without special behavior. I would use state objects with a `transition()` method when each state has its own actions. Either way, one method makes the change, and it rejects a move that is not allowed.
5. **Reason for rejection:** I would return a result object with either a path or an error code, such as `DUPLICATE_ID`, `UNKNOWN_ENDPOINT`, `FORK` or `DISCONNECTED`. An error should also name the node or edge. I would keep exceptions for bad data, because a graph that is not a path is a normal answer.
6. **New resource type:** I add a `StorageBucket` subclass and one case in the JSON reader. The build function reads only `id` and `criticality`, so it stays the same. When many types arrive, a table from type name to constructor replaces the `if` chain. The search checks two concrete types, so I would move "is an entry point" and "is a target" into methods on `Node`.
7. **As a service:** One component collects resources and permissions and writes them to a graph store, split by tenant. A second component searches for paths when the graph changes, and it starts from the nodes near the change. A third component stores findings and serves them to users. Each finding gets a stable key from its tenant and its node ids, so a repeated run updates the finding and does not create a copy. I would limit the path length, because the number of simple paths can grow exponentially.

**Pitfalls:**

- The degree checks alone accept a path plus a separate cycle. The final count is needed.
- An edge count of $n - 1$ alone accepts a fork, a join, and a self-loop.
- Without the check for a second incoming edge, the walk can enter a cycle and never end. The input `0>1, 1>2, 2>1` on four nodes shows this.
- A dictionary silently overwrites a repeated id or a fork. The final count still rejects both cases, and it rejects a self-loop too. I keep the early checks because each rule is then visible, and each one can report its own reason.
- In the JSON form, an edge with an unknown endpoint must make the input invalid. If you skip that edge, a wrong input can look valid.
- In Python, `True` and `1.0` both match the key `1` in a dictionary, so check the type of an id before the lookup.
- A recursive walk fails on a long path in Python.
- Deep class trees use up the time that you need for Part 2.

**Advice from the round guide:**

- **What is judged:** The interviewer looks at the boundaries between types, at inheritance against composition, and at how well the design takes a new requirement. Apply the SOLID ideas, such as one responsibility per class, without naming them.
- **Working code:** Diagrams are not enough, and Senior and Principal loops can include this round too. At Principal level the interviewer may stay positive even when the code has small bugs. Say your design, your invariants and your test plan without waiting to be corrected.
- **Common mistakes:** Candidates build deep class trees, share mutable state that nobody owns, or list concrete classes without any interface.
- **Language:** The guide finds Java, Kotlin, C# and TypeScript easier here than Python or Go, because their interface support is stronger.
- **Service boundaries:** The talk can turn into system design, so a class boundary should also make sense as a service boundary.
- **Practice:** Write the class skeletons for a parking lot, a vending machine, a snake game and a library in 20 minutes each. Then write these classes in 10 minutes and code the path check. Rehearse the difference between an abstract class and an interface, and keep a state pattern with a `transition()` method ready.

**How to say it in the interview:**

1. "I will confirm the rules first. All nodes and edges must form one directed path, the order of the input is arbitrary, and I return nothing when it is invalid."
2. "Here are the classes. `Node` is the base, two subclasses add one field each, and `Edge` holds node references. I make them immutable so that paths can share nodes."
3. "On a path, each node has at most one edge in and one edge out, and there are $n - 1$ edges. I check that while I read the edges."
4. "Then one node has no incoming edge. I start there and walk. If I do not reach every node, a separate cycle exists, so I reject the input."
5. "This is linear in nodes and edges. Severity needs every criticality, so I cannot do better than linear in the worst case."
6. "I will test a single node, an empty input, a fork, a join, a full cycle, and a path plus a cycle. For a new requirement, the severity rule is one function that I can turn into a parameter, and a search over a larger graph would reuse the same classes."
