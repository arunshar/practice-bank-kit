# d014 solution: Load balancer driven by add, remove and route commands

**Clarifying questions:**

1. Does the round-robin counter move when the pool is empty? The written rule and the source's code disagree. I use the code's behavior by default.
2. Where does a server go when it is removed and then added again? I put it at the end.
3. Which server wins when two servers share a hash? The smaller id wins, and a key on the exact hash counts as a hit.
4. How many servers are live at once, and how often do they change? The answer decides whether plain lists are good enough.
5. Should a bad command raise an error or be ignored? I raise `ValueError`.

**Brute force:** Keep the servers in a list in the order of addition. `RR` indexes the list, and `REMOVE` calls `list.remove`. `GET` sorts all servers by `(H, id)` and takes the first one at or after the key. With $N$ live servers, `ADD` and `RR` take $O(1)$, `REMOVE` takes $O(N)$ and `GET` takes $O(N \log N)$. The source's code does this. In my timing, one sort of 100,000 servers took about 0.04 seconds, so 100,000 `GET` commands at that size would take about an hour.

**A good first version:** Keep a second list sorted by `(H, id)`. Update it with `insort` and `bisect_left`, and let `GET` do one binary search. This is short and suits a 60-minute round.

```python
def get(self, key):
    if not self.ring:
        return None
    i = bisect_left(self.ring, (ascii_sum(key),))   # (h,) sorts before (h, id)
    return self.ring[i % len(self.ring)][1]
```

Its weak point is `list.remove`, which compares strings one by one. A script with 100,000 adds and then 100,000 removals in random order took about 22 seconds with this version. The final code took about 0.5 seconds on the same script and machine.

**Optimal approach:** The two routing rules need two different orders, so the code keeps two structures over the same set of servers.

- **Round robin:** The question is "which live server has exactly $k$ live servers before it?", with $k = p \bmod N$. Give every added server the next slot number and mark a removed slot as dead. A Fenwick tree (an array that stores counts of blocks of slots) holds the number of live slots in each block. To find the server, start with the largest block and skip it when it holds at most $k$ live slots. Subtract its count from $k$, halve the block size and repeat. When more than about half of the slots are dead, the code rebuilds the slots, so memory follows the live count.
- **Hash ring:** The key insight is that only the smallest id at each hash value can ever answer a `GET`. The code keeps a sorted list of the distinct hash values in use, and a min-heap of ids for each value. `GET` finds the hash value by binary search and reads the top of its heap. `REMOVE` uses lazy deletion, which means that a dead id stays in the heap until it reaches the top.

The distinct hash values are few. Codes run from 33 to 126 and ids have at most 100 characters, so every hash lies between 33 and 12,600. The sorted list of values therefore holds at most 12,568 entries, whatever $N$ is.

**Why it is optimal:** The program must read its input, so the hashing cost of $O(L)$ per token of length $L$ is needed. The logarithm for the ring is also needed if ids are only compared with each other. Take $n$ ids with the same hash, and add them all. Then repeat $n$ times: `GET` a key with a small hash, and `REMOVE` the answer. The answers come out in sorted order, so these $3n$ commands sort $n$ ids. Comparison sorting needs $\Omega(n \log n)$ comparisons in the worst case, so the average command needs $\Omega(\log n)$. This argument covers the comparison model only. I do not claim a matching lower bound for the round-robin part.

**Complexity:** Let $N$ be the number of live servers, $L$ the token length and $P$ the number of distinct hash values, with $P \le \min(N, 12568)$.

| Command | Round-robin part | Ring part |
|---|---|---|
| `ADD` | $O(\log N)$ | $O(L + \log N)$, plus an $O(P)$ list shift for a new hash value |
| `REMOVE` | $O(\log N)$ amortized | $O(L + \log N)$ amortized, plus an $O(P)$ shift when a hash value disappears |
| `RR` | $O(\log N)$ | none |
| `GET` | none | $O(L + \log P)$ |

The heap bounds count one id comparison as one step, and such a comparison can read up to $L$ characters. The list shift is a single block move of at most 12,568 references, so it is a bounded cost here. Space is $O(N)$ references plus the id text.

**Variants:**

- **V1, the ring alone:** Use `HashRingBalancer`.
- **V2, two separate balancers:** Use `RoundRobinBalancer` and `HashRingBalancer`. `LoadBalancer` only joins the two, so each one can be tested alone.
- **V3, the debugging form:** See d002. The likely mistakes in this area are listed under Pitfalls.
- **V4, counter on an empty pool:** Pass `advance_when_empty=True`. After one empty `RR` and then `ADD a`, `ADD b`, the next `RR` gives `b` with the flag and `a` without it.

**Follow-ups:**

1. **Production design:** Give each server many points, often called virtual nodes, and keep them in an ordered structure. One point per server gives arcs of very different lengths, and many points average those lengths out. The tests check this with 10 servers and 5,000 keys: with 200 points each, the busiest server gets less than 1.5 times the mean. `ProductionBalancer` keeps a sorted array, so a lookup takes $O(\log(NV))$ for $V$ points per server. Its membership change costs $O(NV)$ or a little more, which is fine when changes are rare. A balanced tree makes a change cost $O(V \log(NV))$ when they are frequent.
2. **The hash:** The ASCII sum is a poor hash. Anagrams collide, and short ids fall into a narrow band, so one server can receive most keys. I would use a well-mixed 64-bit hash. Python's built-in `hash` for strings changes between processes by default, so different routers would disagree. The code uses BLAKE2b from the standard library, and a fast non-cryptographic hash also works when clients cannot choose hostile keys.
3. **Keys that move:** When a server joins, a key either keeps its owner or moves to the new server. When a server leaves, only its own keys move, and with one point they all go to the next server on the ring. Many points spread those keys over several servers. The tests check both properties. With `hash(key) % N`, most keys would move when $N$ changes.
4. **Fairness after a removal:** The rule is fair while membership is stable. A change of length makes `p % N` jump, so one server may be picked twice in a row or miss a turn. For example, with order `a, b, c` and `p = 4`, removing `b` makes `a` the next pick, although `a` was also the last pick. A cursor that points at the next server avoids the jump, but it is a different contract, so I would ask first.
5. **Threads:** `RR` reads and writes the counter, so two threads could receive the same turn. One lock around each command is the simplest correct answer. If reads dominate, publish an immutable snapshot of the server list and the ring. A writer builds a new snapshot and swaps one reference, while readers take turns from an atomic counter. Several router processes would each hold their own counter, which gives fairness per router and only approximate fairness overall.
6. **Capacity and hot keys:** Give a server points in proportion to its weight, and use weighted round robin for the other rule. More points do not help with one hot key, because a key has one owner. Cap the load of each server and pass the overflow to the next server on the ring, or copy the hot key to several servers. Unhealthy servers should be skipped after failed health checks, with a delay before they return, so that the ring does not change back and forth.

**Pitfalls:**

- The source's sample output has six lines, but seven commands print. The seventh line is `b`, because `b` is the only server left. I did not change the code to match the short list.
- `bisect_right` or a strict comparison breaks the rule that an equal hash is a hit.
- Forgetting the wrap leaves an index equal to the length and raises `IndexError`.
- Resetting `p` after a membership change breaks the counter rule.
- Taking `p % 0` on an empty pool raises `ZeroDivisionError`.
- With lazy deletion, a dead id can sit under the top of a heap. Check the top after every removal.
- Updating only one of the two structures on `REMOVE` lets a dead server receive traffic.
- `str.isdigit` accepts characters such as `²`, so the header check compares against the ten ASCII digits.

**How to say it in the interview:**

1. "I will restate the two rules and settle three points first: the counter on an empty pool, the position of a returning server, and ties on equal hashes."
2. "Round robin needs the order of addition, and hashing needs the order by hash and id. I will keep two structures behind one add and one remove."
3. "I will start with a list and a sorted ring with binary search, and run the sample. The sample has seven printing commands, so I expect seven lines."
4. "The slow step is removal from the list. If the pool is large and changes often, I will replace the list with a Fenwick tree and find the k-th live server in logarithmic time."
5. "I will test an equal hash, a wrap, a collision, an empty pool and a removal in the middle, and then compare with a brute force on random commands."
6. "For production I would change the hash, add many points per server, protect the counter, and add health checks."
