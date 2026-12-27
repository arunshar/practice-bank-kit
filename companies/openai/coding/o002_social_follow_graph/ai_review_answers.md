# o002 AI review answers

Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `_Timeline.add`, line 46. An unfollow loses to a follow at the same time.

- **What is wrong:** `insort` compares whole `(time, is_follow)` tuples. `False` sorts before `True`, so at equal times every unfollow is placed before every follow. The follow is then always the last event, whatever the call order. The rule in `question.md` says that the later call wins.
- **Minimal input:**

```text
g = FollowGraph()
g.update("A", "B", 1)
g.unfollow("A", "B", 1)
g.check("A", "B", 1)
wrong output: True
right output: False
```

- **Caught by:** `test_same_time_later_call_wins` and `test_random_against_event_log`.
- **Fix:** Search with `(t, True)`, which is the largest possible tuple at time `t`. The new event then goes after every earlier call with the same time.

```diff
-        insort(self.events, (t, is_follow))
+        self.events.insert(bisect_right(self.events, (t, True)), (t, is_follow))
```

The `insort` import is then unused and can be removed.

- **Why an LLM makes this mistake:** `insort` on tuples is a very common pattern for event lists. It looks complete, and the second tuple field quietly becomes a tie-break that nobody chose.

**Bug 2:** `LargeSocialNetwork.follow`, lines 212 to 215. A later follow can change the follower list of an old snapshot.

- **What is wrong:** One set, `_private`, records ownership for two different maps. After the first follow by a user, that user counts as private. The next follow by the same user then skips the copy of the new followee's follower set, which the snapshot still shares. A user who was added after the snapshot causes the same leak on the first follow. `ConcurrentSocialNetwork` wraps this class, so it has the same bug.
- **Minimal input:**

```text
n = LargeSocialNetwork()
add users A, B, C
old = n.create_snapshot()
n.follow("A", "B")
n.follow("A", "C")
old.get_followers("C")
wrong output: ["A"]
right output: []
```

The snapshot also contradicts itself, because `old.is_following("A", "C")` still returns False.

- **Caught by:** `test_random_history_of_snapshots`, for `LargeSocialNetwork` first. The hand-written `test_snapshot_does_not_see_later_calls` passes, because its follows never hit this order.
- **Fix:** Track ownership of the two maps separately.

```diff
 # __init__
-        self._private: set[str] = set()
+        self._own_following: set[str] = set()
+        self._own_followers: set[str] = set()

 # add_user
-        self._private.add(user_id)
+        self._own_following.add(user_id)
+        self._own_followers.add(user_id)

 # follow
-        if follower not in self._private:
-            self._following[follower] = set(self._following[follower])
-            self._followers[followee] = set(self._followers[followee])
-            self._private.add(follower)
+        if follower not in self._own_following:
+            self._following[follower] = set(self._following[follower])
+            self._own_following.add(follower)
+        if followee not in self._own_followers:
+            self._followers[followee] = set(self._followers[followee])
+            self._own_followers.add(followee)

 # create_snapshot
-        self._private.clear()
+        self._own_following.clear()
+        self._own_followers.clear()
```

- **Why an LLM makes this mistake:** Copy-on-write is usually shown with one map. When a second map is added, the model extends the existing branch and does not ask whose set each line copies.

**Bug 3:** `FollowGraph.recommend`, lines 107 and 113. The method does quadratic work.

- **What is wrong:** `following` is the sorted list from `get_following`. The test `candidate in following` scans that list for every follow of every followee. With $F$ followees and $W$ follows to visit, this adds $O(F \cdot W)$ comparisons. The module docstring promises one visit per follow, and `solution.md` gives $O((F + W) \log H + C \log k)$. The returned values are correct.
- **Minimal input:** A follows 200 people, and each of them follows one other person. The ids count their own `==` calls, as in the test below.

```text
g.recommend("A", 1, 1)
wrong result: ["c000"] after about 40,600 id comparisons
right result: ["c000"] after about 600 id comparisons
```

The count grows about four times when the 200 is doubled, and it should grow about two times.

- **Caught by:** silent: no existing test catches it.
- **Fix:** Turn the list into a set before the loop.

```diff
-        following = self.get_following(user_id, t)
+        following = set(self.get_following(user_id, t))
```

- **Why an LLM makes this mistake:** Reusing a public method looks like good style, and `in` reads the same for a list and a set. Small examples give the right answer, so nothing shows the cost.
- **Missing test:** This test counts comparisons and does not use a clock, so a slow machine cannot change its result. Add the helper class at the top level of `test_solution.py`, and add the method to `TestFollowGraph`.

```python
class CountingId(str):
    comparisons = 0
    __hash__ = str.__hash__

    def __eq__(self, other):
        CountingId.comparisons += 1
        return str.__eq__(self, other)

def test_recommend_work_is_linear(self):
    n = 200
    g = FollowGraph()
    for i in range(n):
        g.update("A", CountingId(f"m{i:03d}"), 1)
        g.update(CountingId(f"m{i:03d}"), CountingId(f"c{i:03d}"), 1)
    CountingId.comparisons = 0
    self.assertEqual(g.recommend("A", 1, 1), ["c000"])
    self.assertLess(CountingId.comparisons, 20 * n)
```

**Scoring:** Give up to 3 points for each of the 3 bugs, for 9 points in total.

- Give 1 point for the right place and a correct explanation.
- Give 1 point for a small input with the actual and the expected output. For Bug 3, a measurement or a clear operation count earns this point.
- Give 1 point for a correct fix that breaks no other test.

A score of 8 or 9 is strong, 6 or 7 is a pass, and 5 or less means that the card should be repeated. Finding only the two bugs that the tests catch gives at most 6 points. Take away 1 point for each reported bug that is not real. Naming the missing test for Bug 3 without a prompt is the best sign of a careful reviewer.
