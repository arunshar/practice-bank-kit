# m008 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. The unfixed candidate passes 27 of the 30 tests. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `recommend_from_pairs`, lines 164 and 166, counts a repeated friend pair more than once.

- **What is wrong:** The second pass adds 1 to a count for every pair it reads. The statement says that the same pair may appear more than once and that repeats have no effect. A reversed pair such as `3 1` after `1 3` is also a repeat.
- **Minimal input:** `recommend_from_pairs(4, [(0, 1), (1, 2), (1, 3), (3, 1)], 0, 1)`
- **Wrong output:** `[3]`, because user 3 gets a score of 2 from one shared friend.
- **Right output:** `[2]`, because users 2 and 3 both share one friend with user 0, and the smaller id wins.
- **Caught by:** `PairsTest.test_duplicate_and_reversed_pairs_count_once` and `RankingTest.test_random_against_brute_force`.
- **Fix:** Store a neighbor set for each friend of the target, and count from the sets. The cost stays $O(m)$ expected before the final selection.

```diff
-    friends: set[int] = set()
+    friends: dict[int, set[int]] = {}
     for u, v in pairs:
         if u == target:
-            friends.add(v)
+            friends[v] = set()
         elif v == target:
-            friends.add(u)
+            friends[u] = set()

     counts: Counter[int] = Counter()
     for u, v in pairs:
         if u in friends:
-            counts[v] += 1
+            friends[u].add(v)
         if v in friends:
-            counts[u] += 1
+            friends[v].add(u)
+    for people in friends.values():
+        counts.update(people)
```

- **Why an LLM makes this mistake:** Counting directly is shorter and uses less memory, and it is correct on clean input. The object version gets this rule for free because `friends` is a set. The model carries the idea over to raw pairs and loses the removal of repeats.

**Bug 2:** `top_k_second_degree`, line 120, removes the user from `links` but keeps the user's existing friends.

- **What is wrong:** Every second-degree user has at least one friend who is also a friend of the target. That friend therefore enters `links` and becomes a candidate. The Part 1 rule says that an existing friend must never be suggested.
- **Minimal input:** The friend pairs are 0-1 and 1-2, and the call is `top_k_second_degree(users[0], 5)`.
- **Wrong output:** Users `[2, 1]`. User 1 is already a friend of user 0.
- **Right output:** Users `[2]`.
- **Caught by:** `RankingTest.test_second_degree_reaches_three_steps` and `RankingTest.test_random_against_brute_force`.
- **Fix:** Remove the friends from `links` as well.

```diff
     del links[user]
+    for friend in user.friends:
+        del links[friend]
     candidates = mutual.keys() | links.keys()
```

- **Why an LLM makes this mistake:** The helper `_mutual_counts` already applies the full rule, so the model treats the exclusion as done. The second walk builds a new counter, and the rule must be applied to it again. Follow-up functions often lose a rule that the main function had.

**Bug 3:** `_mutual_counts`, line 65, keeps old results forever because of `@lru_cache(maxsize=None)`.

- **What is wrong:** The cache key is the `User` object, which hashes by identity. The key does not change when the user's `friends` set changes. After a new friendship, the function returns the old counts, so an existing friend can be suggested again. All four rankings that use the helper are affected. The cache also has no size limit, so it keeps every queried user and its counts in memory.
- **Minimal input:** The friend pairs are 0-1, 1-2 and 1-3. Call `top_k_mutual_friends(users[0], 3)`, which correctly returns users `[2, 3]`. Then make users 0 and 2 friends and make the same call again.
- **Wrong output:** Users `[2, 3]` on the second call. User 2 is now a friend of user 0.
- **Right output:** Users `[3]` on the second call.
- **Caught by:** silent: no existing test catches it. The tests build a new network for each case and never change a friendship between two calls.
- **Fix:** Remove the decorator and the import. A real cache would need to be cleared whenever a friendship changes near the user.

```diff
-from functools import lru_cache
...
-@lru_cache(maxsize=None)
 def _mutual_counts(user: User) -> Counter[User]:
```

- **Why an LLM makes this mistake:** Several functions call the same helper, and `lru_cache` is a familiar one-line speedup. The decorator is safe only for a function whose result depends on its arguments alone. This helper reads sets that can change, and the signature does not show that.

**Missing test for Bug 3:** Add this method to `RankingTest`. It also fails while Bug 2 is present, because user 1 is a friend of user 3 and so enters `links`. It passes when all the bugs are fixed.

```python
    def test_ranking_follows_a_new_friendship(self):
        users = network(4, [(0, 1), (1, 2), (1, 3)])
        self.assertEqual(ids(top_k_mutual_friends(users[0], 3)), [2, 3])
        users[0].friends.add(users[2])
        users[2].friends.add(users[0])
        for rank in (top_k_mutual_friends, top_k_jaccard, top_k_second_degree):
            with self.subTest(rank=rank.__name__):
                self.assertEqual(ids(rank(users[0], 3)), [3])
        self.assertEqual(ids(top_k_with_fill(users[0], users, 3)), [3])
```

**Scoring:** There are 3 bugs, and each is worth 3 points, for a total of 9.

- Give 1 point for finding the bug and naming the rule that it breaks.
- Give 1 point for a small failing input with the wrong and the right output.
- Give 1 point for a correct fix that keeps the stated running time.
- A score of 8 or 9 is strong, because it requires a proof or a fix for the silent bug. A score of 5 to 7 is a pass with gaps. A score of 4 or less means that you should repeat the card.
- Take away 1 point for each correct piece of code that you report as a bug and change without a failing input.
