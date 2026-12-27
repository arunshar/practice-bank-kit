# s023 AI review card, answer key

Do not read this file before your timed attempt. The candidate has 3 planted bugs. The existing tests catch two of them, and one is silent.

In the inputs below, every node is written as its id, and `a>b` is an edge.

**Bug 1:** `build_attack_path`, line 130.

- **What is wrong:** The function returns the path as soon as the walk ends. It never checks that the walk reached every node. A path plus a separate cycle has the right number of edges, and it has no fork and no join, so it passes all the earlier checks. The function then drops the cycle and reports a shorter path as valid.
- **Minimal input:** The nodes are 0, 1, 2 and the edges are `1>2, 2>1`. Node 0 stands alone beside a cycle of two nodes.
- **Wrong output:** The function returns a path that holds only node 0. The severity also ignores nodes 1 and 2.
- **Right output:** The function returns `None`.
- **Caught by:** `TestBuild.test_invalid_shapes`, `TestBuild.test_every_small_graph` and `TestBuild.test_random_against_brute_force`.
- **Fix:**

```diff
         path_nodes.append(node_by_id[current])
 
+    if len(path_nodes) != len(nodes):
+        return None
     return AttackPath(tuple(path_nodes), tuple(path_edges), _max_severity(path_nodes, path_edges))
```

- **Why an LLM makes this mistake:** The count of $n - 1$ edges together with the degree checks sounds like a full proof that the graph is one path. That argument is true only for a connected graph. The `AttackPath` constructor also checks its input, which gives false comfort, because the shorter path is in correct order.

**Bug 2:** `find_attack_path`, line 193.

- **What is wrong:** The search visits the neighbors in the order in which their edges arrived. The statement says that ties between shortest paths go to the smallest list of node ids. The starts are sorted, but the neighbors are not, so the rule holds only for the first node.
- **Minimal input:** Node 1 is a virtual machine with internet connectivity, nodes 2 and 3 are plain nodes, and node 4 is a database with sensitive data. The edges arrive as `1>3, 1>2, 3>4, 2>4`.
- **Wrong output:** The path is 1, 3, 4.
- **Right output:** The path is 1, 2, 4.
- **Caught by:** `TestFind.test_middle_node_tie_uses_the_smallest_id`. The random search test does not reach this case with its seed, so it passes.
- **Fix:**

```diff
-        for next_id, edge in neighbors[current].items():
+        for next_id, edge in sorted(neighbors[current].items()):
```

The ids in one neighbor map are distinct, so the sort never has to compare two edges.

- **Why an LLM makes this mistake:** The usual breadth-first search loops over the neighbors in any order, because most problems accept any shortest path. The model remembers the tie rule at the starts, where it is easy to see, and then it writes the standard loop.

**Bug 3:** `_trace_path`, line 210, which `find_attack_path` calls.

- **What is wrong:** Every node after the first comes from `edge.target`. The statement says that nodes are matched by id and that the result holds the nodes from the `nodes` argument. An edge can hold an older copy of a node, and then the path contains that copy. The severity is also computed from the old criticality.
- **Minimal input:** The nodes are `VirtualMachine(1, "web", 2, True)` and `Database(2, "db", 5, True)`. The only edge is `Edge(Node(1, "old web", 0), Node(2, "old db", 0), 3)`.
- **Wrong output:** The last node of the path is `Node(2, "old db", 0)`, and the severity is 3.
- **Right output:** The last node is the `Database` from the argument, and the severity is 5.
- **Caught by:** silent: no existing test catches it. The test with copied nodes covers only `build_attack_path`, and every search test builds its edges so that the copies never show in the result.
- **Fix:**

```diff
-    path_nodes = [node_by_id[current]] + [edge.target for edge in path_edges]
+    path_nodes = [node_by_id[current]] + [node_by_id[edge.target.id] for edge in path_edges]
```

- **Why an LLM makes this mistake:** The edge already holds a node object, so reading it directly looks shorter and cleaner. In most examples the edge and the list share the same objects, and then both versions give the same answer.
- **Test that catches it:** Add the method to `TestFind`. The file already has the imports it needs.

```python
def test_search_returns_the_nodes_from_the_argument(self):
    web = VirtualMachine(1, "web", 2, True)
    db = Database(2, "db", 5, True)
    stale = Edge(Node(1, "old web", 0), Node(2, "old db", 0), 3)
    path = find_attack_path([web, db], [stale])
    self.assertIs(path.nodes[0], web)
    self.assertIs(path.nodes[1], db)
    self.assertEqual(path.severity, 5)
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- **Find and prove (1 point):** The candidate names the faulty line and gives a concrete input with the wrong and the right result.
- **Fix (1 point):** The change is correct and small, and it breaks no other test. For Bug 3, a fix that corrects only the severity and leaves the old node in the path earns half a point.
- **Explain and test (1 point):** The candidate says why the code is wrong and names a test that would catch it.

| Points | Reading |
|---|---|
| 8 to 9 | Strong. The silent bug was found and proved. |
| 5 to 7 | Good. Both bugs that the tests catch were handled well. |
| 3 to 4 | Mixed. The candidate leaned on the failing tests and explained little. |
| 0 to 2 | Practice again after you review `solution.md`. |

Take away 1 point for each correct piece of code that is reported as a bug without a failing input. A likely false alarm is the walk in `build_attack_path`, which keeps no set of visited nodes. It always ends, because the start has no incoming edge and every other node has at most one.
