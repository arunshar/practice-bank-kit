# d014 AI review answers

Do not read this file before you finish the review. The candidate has 3 planted bugs. Two of them make existing tests fail, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `RoundRobinBalancer.remove`, lines 83 and 84, reduces the counter when a server leaves.

- **What is wrong:** The contract says that `p` starts at 0 and never goes down. The code replaces `p` with `p % n` after a removal, where `n` is the number of servers left. The next pick is still correct while the pool keeps that size. The picks can become wrong when a later `ADD` or `REMOVE` changes the length, because `p` and `p % n` can have different remainders for the new length.
- **Minimal input:** `ADD a`, `ADD b`, `RR`, `REMOVE b`, `ADD b`, `RR`.
- **Wrong output:** `a`, `a`. The removal turns `p = 1` into `1 % 1 = 0`.
- **Right output:** `a`, `b`. The counter is still 1, and `1 % 2` picks `b`.
- **Caught by:** `test_counter_is_not_reset_by_membership_changes` and `test_matches_brute_force`.
- **Fix:** Delete the two lines. Python integers do not overflow, so the counter needs no bound.

```diff
         while slot < len(self._tree):
             self._tree[slot] -= 1
             slot += slot & -slot
-        if self._slot_of:
-            self._counter %= len(self._slot_of)
```

- **Why an LLM makes this mistake:** Many round-robin examples keep an index into the list and wrap it after a removal. The model mixes that habit with a rule that needs the full count.

**Bug 2:** `HashRingBalancer.remove`, line 160, drops at most one dead id from the top of the heap.

- **What is wrong:** A removed id that is not at the top stays inside the heap. When the top id is removed later, the next id can also be dead. The code uses `if`, so it pops once and leaves a dead server at the top. `GET` then sends keys to a server that is not registered.
- **Minimal input:** `ADD ac`, `ADD bb`, `ADD ca`, `REMOVE bb`, `REMOVE ac`, `GET A`. All three servers have hash 196.
- **Wrong output:** `bb`, which was removed.
- **Right output:** `ca`, the only live server.
- **Caught by:** `test_removing_a_hidden_server_then_the_visible_one`, `test_churn_inside_one_collision_group`, `test_server_returns_while_its_old_entry_is_hidden` and `test_matches_brute_force`.
- **Fix:** Pop until the top is live. The heap still has a live id here, because the function returns earlier when the count at the point is 0.

```diff
-        if heap[0] not in self._servers:
+        while heap[0] not in self._servers:
             heappop(heap)
```

- **Why an LLM makes this mistake:** One removal looks like it needs one pop. The model writes lazy deletion from memory but does not trace two removals in the unlucky order.

**Bug 3:** `ProductionBalancer.add`, line 262, builds the name of a virtual node without a separator.

- **What is wrong:** The text `f"{server}{i}"` is not unique. Server `a` with `i = 10` and server `a1` with `i = 0` both give `a10`, so they share a ring position. The smaller id wins every shared position. Server `a` keeps all 200 positions, and `a1` loses 100 of its 200 to `a`. The share of keys is then uneven, which breaks the limit in Follow-up 1.
- **Minimal input:** Add the 10 servers `a`, `a1`, `a11` and so on, up to `a` followed by nine `1` characters. Look up the 5,000 keys `k0` to `k4999`.
- **Wrong output:** Server `a` owns 873 keys, which is 1.746 times the mean of 500.
- **Right output:** Every server owns fewer than 750 keys. With the fix, the busiest server owns 583 keys, which is 1.166 times the mean.
- **Caught by:** silent: no existing test catches it. The fairness test uses `s0` to `s9`, and no id there is another id followed by digits.
- **Fix:** Put a separator between the id and the number. The number has only digits, so the last `#` always marks where the id ends, even when the id contains `#`.

```diff
-        self._ring.extend((_hash64(f"{server}{i}"), server) for i in range(VIRTUAL_NODES))
+        self._ring.extend((_hash64(f"{server}#{i}"), server) for i in range(VIRTUAL_NODES))
```

- **Why an LLM makes this mistake:** Joining an id and a number is a common pattern in virtual-node examples. It looks harmless with names such as `A`, `B` and `C`, and nothing crashes when two names collide.

This test method belongs in the `ProductionTests` class. It fails on the candidate and passes on the reference.

```python
    def test_fair_share_when_ids_extend_each_other(self):
        balancer = ProductionBalancer()
        for i in range(10):
            balancer.add("a" + "1" * i)
        counts = {}
        for i in range(5000):
            owner = balancer.server_for(f"k{i}")
            counts[owner] = counts.get(owner, 0) + 1
        self.assertLess(max(counts.values()), 750)  # 1.5 times the mean of 500.
```

**What each fix changes:** Fixing Bug 1 alone leaves the four tests listed under Bug 2 red. Fixing Bug 2 alone leaves the two tests listed under Bug 1 red. Fixing Bug 3 alone changes no existing test result. Fixing Bug 1 and Bug 2 makes all 29 tests green while Bug 3 is still there.

**Scoring:** There are 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the problem and its location.
- Give 1 point for a failing input with the correct expected output.
- Give 1 point for a correct fix that breaks nothing else.
- **8 to 9 points:** This is a strong result. The candidate found the silent bug and did not stop when the tests turned green.
- **5 to 7 points:** This is a passing result. The candidate usually fixed both visible bugs and missed the silent one, or found it without a proof.
- **0 to 4 points:** This needs more practice. Read the contract line by line and compare each rule with the code.
- Take 1 point off for each false alarm that the candidate insists on after a test disproves it.
