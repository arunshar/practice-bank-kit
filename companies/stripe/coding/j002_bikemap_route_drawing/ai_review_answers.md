# j002 AI review answers

Do not read this file before you try `ai_review.md`. The candidate has three planted bugs. Two of them fail existing tests, and one is silent. The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `alternating_paths`, line 350. A path that covers `segments_per_path` segments needs one more point than that, and the slice leaves it out. The segment between two neighboring paths is never drawn, so the route has a gap at every color change.

**Input:**

```python
points = [Point(i / 1000, 0.0) for i in range(12)]
[len(path["positions"]) for path in alternating_paths(points)]
```

**Wrong output:** `[10, 2]`. The segment from point 9 to point 10 is missing.

**Right output:** `[11, 2]`. Both paths contain point 10.

**Caught by:** `DrawTests.test_twenty_five_segments`, `DrawTests.test_group_boundaries`, `DrawTests.test_random_paths_against_one_segment_at_a_time` `WholeScriptTests.test_route_map_with_landmarks` and the path tests in `GeojsonRequestTests`, because Variant 7 reuses `alternating_paths`.

**Fix:**

```diff
-        chunk = points[start : start + segments_per_path]
+        chunk = points[start : start + segments_per_path + 1]
```

**Why an LLM makes this mistake:** Splitting a list into chunks with `items[i : i + size]` is a very common pattern. The model applies it to points, but the rule in the statement counts segments.

**Bug 2:** `request_image`, line 279. The code cuts the error body to 200 characters first and hides the token second. When the cut falls inside the token, the remaining part no longer matches the full token. The replacement finds nothing, and part of the secret goes into the exception message and then into logs.

**Input:** The server replies with status 401 and the body `b"x" * 195 + b"s3cret-value"`, and the token is `"s3cret-value"`.

**Wrong output:** The `MapApiError` message ends with `xxxs3cre`, which is the first part of the token.

**Right output:** The message ends with `xxx[toke`, because the token is replaced before the cut.

**Caught by:** `RequestTests.test_echoed_token_is_hidden`. Only the second body in that test fails, because the short body is not cut.

**Fix:**

```diff
-        detail = response.body.decode("utf-8", "replace")[:200]
+        detail = response.body.decode("utf-8", "replace")
         if token is not None:
             detail = detail.replace(token, "[token]")
+        detail = detail[:200]
```

**Why an LLM makes this mistake:** Both steps are present, so the code looks complete. The model writes the decode and the cut as one familiar expression, and it adds the redaction afterward without checking how the two steps interact.

**Bug 3:** `add_landmark_markers`, lines 457 to 462. The code stores the nearest track points in a dictionary keyed by the landmark name. Names are not unique, so the last landmark with a repeated name overwrites the earlier ones. The green marker of every earlier landmark with that name then sits on the wrong track point.

**Input:**

```python
points = [Point(0.0, 0.0), Point(0.0, 1.0)]
cafes = [Landmark("Cafe", Point(0.0, 0.1)), Landmark("Cafe", Point(0.0, 0.9))]
markers = add_landmark_markers({}, cafes, points)["markers"]
[marker["coord"]["lon"] for marker in markers if marker["color"] == "green"]
```

**Wrong output:** `[1.0, 1.0]`.

**Right output:** `[0.0, 1.0]`.

**Caught by:** silent: no existing test catches it. The tests only use landmarks with different names.

**Fix:**

```diff
-    closest_points = {
-        name: points[nearest_track_point(place, points).index] for name, place in landmarks
-    }
     markers = list(payload.get("markers", []))
     for name, place in landmarks:
-        closest = closest_points[name]
+        closest = points[nearest_track_point(place, points).index]
```

**Missing test:** Add this method to `LandmarkTests`.

```python
    def test_landmarks_that_share_a_name(self):
        points = [Point(0.0, 0.0), Point(0.0, 1.0)]
        cafes = [Landmark("Cafe", Point(0.0, 0.1)), Landmark("Cafe", Point(0.0, 0.9))]
        markers = add_landmark_markers({}, cafes, points)["markers"]
        self.assertEqual([m["label"] for m in markers], ["Cafe", "Near Cafe"] * 2)
        self.assertEqual([m["coord"]["lon"] for m in markers], [0.1, 0.0, 0.9, 1.0])
```

**Why an LLM makes this mistake:** A dictionary built once and read in a loop looks like a tidy separation of steps. The model treats a field called `name` as a unique key, although the statement never promises that. Real landmark files often repeat a name, for example for two branches of one cafe.

**Scoring:**

| Result | Reading |
|---|---|
| 3 bugs found, each proved and fixed | This is a strong result. You also found the bug that the tests miss. |
| 2 bugs found, proved and fixed | This is a passing result if you also asked what the tests leave out. |
| 1 bug found | Practice reading the code against the statement one rule at a time. |
| 0 bugs found | Solve j002 yourself first, and then try the card again. |

Count a bug only when you gave a failing input with the expected output. Take away one bug for each correct piece of code that you reported as broken or changed for the worse. Naming the repeated-name test without a prompt is the best sign in this card.
