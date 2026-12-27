# p016: Consistent hashing ring by hand

**Metadata:** kind coding, topic binary search on index and on answer, role Infra Eng (fully remote, Kubernetes), level not tagged, round tech screen, difficulty medium, reported Oct 2026, 1 mention, reported frequency single report.

**Source:** a reported Apple interview (Oct 2026). Only a short summary was available. It asks for a consistent hashing ring built by hand, with nodes placed on the ring, a lookup of the next node clockwise from a key, and support for adding and removing nodes. The interface, the examples, the limits and the variants below are mine.

**Round context:** This was the first of three parts in one screen. The other two parts were a pod with a problem and a bug in a Terraform file, and they are in p082. The same report describes a phone screen with a union-find exercise, which is in p003. The report says that the result was decided on the spot.

## Problem

A cache is spread over several named nodes. Every client must work out on its own which node owns a key, and a change of one node must leave most keys where they are.

Picture a circle with `ring_size` positions, numbered `0` to `ring_size - 1` in clockwise order. After the last position comes position `0` again. A hash function maps each node name and each key to a position. The owner of a key is the first node met when you walk clockwise from the key's position, and the walk includes that position itself.

Write a class `HashRing` with these operations:

- `HashRing(nodes=(), *, ring_size=2**32, hash_fn=None)` creates the ring. `hash_fn` maps a string to a position, and the ring brings its own hash function when it is `None`.
- `add_node(node)` puts a node on the ring.
- `remove_node(node)` takes a node off the ring.
- `get_node(key)` returns the owner of the key, or `None` when the ring has no nodes.
- `owner_at(position)` answers the same question for a position.
- `nodes()` returns the node names in ascending order.

Also write `stable_position(text, ring_size=2**32)`, the default hash function. Two different machines must get the same answer from it.

If two nodes land on the same position, the smaller name owns it. When that node leaves, the other one takes over.

Do not use a ready-made consistent hashing library.

## Examples

The source shows no examples. All of these are mine. They use `ring_size = 100` and a fixed table of positions in place of a real hash function.

```text
node positions:  A = 10   B = 40   C = 75
```

**Example 1, lookup:**

```text
key position   0   5   10   11   40   41   75   76   99
owner          A   A   A    B    B    C    C    A    A
```

**Example 2, add:** Node D joins at position 60. The keys at 41, 50 and 60 now belong to D. The key at 40 stays on B, and the key at 61 stays on C.

**Example 3, remove:** B then leaves the ring of example 2. The keys at 11 and 40 now belong to D, and the key at 10 stays on A.

**Example 4, empty and single:** An empty ring returns `None` for every key. A ring with one node returns that node for every key.

**Example 5, shared position:** Nodes `x` and `y` are both at 7, and `z` is at 50. A key at 3 belongs to `x`, whatever the order of the `add_node` calls was. After `x` leaves, the key belongs to `y`.

## Constraints

The source states no limits. These are my choices.

- There are up to about 1,000 nodes, and lookups are far more frequent than node changes.
- Names and keys are strings. A node name is not empty and does not contain `#`.
- `ring_size` is a positive integer.
- Bad input raises `ValueError`. That covers a repeated node, an unknown node in `remove_node`, and a position outside the ring.

## Variants

The source names no variant of the ring. These four are mine.

1. **Several positions per node:** `HashRing(..., points_per_node=p)` gives each node `p` positions. The first one is `hash_fn(node)`, and the others are `hash_fn(node + "#" + str(i))` for `i` from `1` to `p - 1`. `add_node(node, weight=w)` gives the node `w * p` positions, so that a larger machine can take more keys.
2. **Copies of a key:** `get_nodes(key, count)` returns the first `count` different nodes met clockwise. With A, B and C as above, a key at 50 and `count = 2` give `["C", "A"]`.
3. **Balance report:** `owned_positions()` returns the number of positions that each node owns. The ring of example 1 gives `{"A": 35, "B": 30, "C": 35}`.
4. **Transfer plan:** `moves_if_added(node, weight=1)` lists the arcs that would change owner, as `(first, last, old_owner)` with both ends included, and it leaves the ring unchanged. For D at 60 on the ring of example 1, the answer is `[(41, 60, "C")]`.

## Follow-ups

The source shows no follow-up about the ring. These are likely ones that I wrote.

1. Why not use `hash(key) % number_of_nodes`?
2. How many keys move when a node joins or leaves?
3. How many positions should each node get?
4. How do you keep copies of a key on separate machines and separate racks?
5. One key is extremely popular. Does the ring help?
6. Many threads look keys up while a node joins. How do you make that safe?
7. Two clients disagree for a moment about which nodes are alive. What happens?
8. Which alternatives to the ring do you know, and when would you pick one?
9. Where does this appear around Kubernetes?

## Assumptions

- **Interface:** The source gives none, so the class and method names above are my choice.
- **Hash function:** The source does not name one. The default takes SHA-256 of the UTF-8 text modulo `ring_size`. Tests pass their own `hash_fn`.
- **Hash result out of range:** The ring raises `ValueError` and does not reduce the value.
- **Touching rule:** A key exactly on a node's position belongs to that node. A key one position later belongs to the next node.
- **Tie rule:** At a shared position the smaller name in Python string order wins. The losing node can own 0 positions, and it still counts as a node.
- **Same node twice on one position:** The two positions count as one.
- **Full circle:** An arc never has zero length. If a new node takes the whole circle, the arc is reported as `(p + 1, p)` with wrapping, which covers all `ring_size` positions.
- **Empty ring:** `get_node` and `owner_at` return `None`, `get_nodes` returns `[]`, `owned_positions` returns `{}`, and `moves_if_added` returns `[]`. Bad arguments still raise.
- **Count larger than the ring:** `get_nodes` returns every node once.
- **The `#` sign:** It is banned in node names because it builds the labels of the extra positions. Keys may contain it.
- **Empty key:** The empty string is a valid key.
- **Failed add:** An `add_node` call that raises leaves the ring as it was.
- **Threads:** The base class is for one thread. A follow-up covers sharing.
