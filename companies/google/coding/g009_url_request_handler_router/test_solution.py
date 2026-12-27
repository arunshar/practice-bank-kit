import itertools
import random
import unittest
from typing import List, Optional

from solution import Router, ScanRouter, split_path


def brute_get(patterns: List[str], url: str) -> Optional[str]:
    """Reference: enumerate matches, pick the one whose literal/placeholder
    sequence is lexicographically smallest (literal = 0, placeholder = 1)."""
    segs = [s for s in url.split("?")[0].split("/") if s]
    cands = []
    for p in patterns:
        ps = [s for s in p.split("/") if s]
        if len(ps) != len(segs):
            continue
        ok = True
        key = []
        for a, b in zip(ps, segs):
            if a.startswith("{") and a.endswith("}"):
                key.append(1)
            elif a == b:
                key.append(0)
            else:
                ok = False
                break
        if ok:
            cands.append((tuple(key), p))
    return min(cands)[1] if cands else None


class TestExamples(unittest.TestCase):
    def test_reported_example(self):
        r = Router()
        r.process_handler("/users/{userId}/photo/{photoId}")
        self.assertEqual(r.get_handler("/users/123/photo/456"), "/users/{userId}/photo/{photoId}")

    def test_literal_pattern(self):
        r = Router()
        r.process_handler("/users/delete")
        r.process_handler("/users/{userId}/photo/{photoId}")
        self.assertEqual(r.get_handler("/users/delete"), "/users/delete")
        self.assertIsNone(r.get_handler("/users/delete/now"))

    def test_params_captured(self):
        r = Router()
        r.add("/users/{userId}/photo/{photoId}")
        self.assertEqual(
            r.match("/users/123/photo/456"),
            ("/users/{userId}/photo/{photoId}", {"userId": "123", "photoId": "456"}),
        )


class TestPrecedenceAndEdges(unittest.TestCase):
    def test_literal_beats_placeholder(self):
        r = Router()
        r.add("/users/{id}")
        r.add("/users/me")
        self.assertEqual(r.get("/users/me"), "/users/me")
        self.assertEqual(r.get("/users/42"), "/users/{id}")

    def test_backtrack_when_literal_branch_fails_later(self):
        r = Router()
        r.add("/a/b/c")
        r.add("/a/{x}/d")
        self.assertEqual(r.get("/a/b/d"), "/a/{x}/d")
        self.assertEqual(r.get("/a/b/c"), "/a/b/c")
        self.assertEqual(r.match("/a/b/d")[1], {"x": "b"})

    def test_no_match_and_segment_count_mismatch(self):
        r = Router()
        r.add("/a/{x}")
        self.assertIsNone(r.get("/a"))
        self.assertIsNone(r.get("/a/1/2"))
        self.assertIsNone(r.get("/b/1"))

    def test_empty_router(self):
        self.assertIsNone(Router().get("/anything"))

    def test_root(self):
        r = Router()
        self.assertIsNone(r.get("/"))
        r.add("/")
        self.assertEqual(r.get("/"), "/")
        self.assertEqual(r.get(""), "/")

    def test_normalization(self):
        r = Router()
        r.add("/users/{id}")
        self.assertEqual(r.get("/users/7/"), "/users/{id}")
        self.assertEqual(r.get("//users//7"), "/users/{id}")
        self.assertEqual(r.get("/users/7?x=1#top"), "/users/{id}")
        self.assertEqual(split_path("/a/b/"), ["a", "b"])

    def test_duplicates(self):
        r = Router()
        r.add("/a/{x}")
        r.add("/a/{x}")  # no-op
        self.assertEqual(r.get("/a/1"), "/a/{x}")
        with self.assertRaises(ValueError):
            r.add("/a/{y}")

    def test_catch_all_variant(self):
        r = Router()
        r.add("/static/{*path}")
        r.add("/static/logo.png")
        self.assertEqual(r.get("/static/logo.png"), "/static/logo.png")
        self.assertEqual(r.match("/static/css/site.css"), ("/static/{*path}", {"path": "css/site.css"}))
        self.assertIsNone(r.get("/static"))
        with self.assertRaises(ValueError):
            r.add("/x/{*rest}/y")

    def test_all_matches_and_most_specific(self):
        r = Router()
        for p in ["/a/{x}/c/d", "/{p}/b/c/{q}", "/a/b/{y}/{z}"]:
            r.add(p)
        self.assertEqual(r.all_matches("/a/b/c/d"), ["/a/b/{y}/{z}", "/a/{x}/c/d", "/{p}/b/c/{q}"])
        self.assertEqual(r.get("/a/b/c/d"), "/a/b/{y}/{z}")
        # Three literals beats two literals under the most-specific variant.
        self.assertEqual(r.get_most_specific("/a/b/c/d"), "/a/{x}/c/d")
        self.assertIsNone(r.get_most_specific("/zzz"))

    def test_large_values(self):
        r = Router()
        long_seg = "9" * 10_000
        r.add("/v/{id}")
        self.assertEqual(r.match("/v/" + long_seg)[1]["id"], long_seg)
        deep = "/" + "/".join(["s"] * 500)
        r.add(deep)
        self.assertEqual(r.get(deep), deep)


class TestRandomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(20261211)
        alphabet = ["a", "b", "c"]
        for _ in range(300):
            patterns = set()
            for _ in range(rng.randint(0, 12)):
                n = rng.randint(0, 4)
                segs = [
                    f"{{p{i}}}" if rng.random() < 0.35 else rng.choice(alphabet)
                    for i in range(n)
                ]
                patterns.add("/" + "/".join(segs))
            patterns = sorted(patterns)
            r, s = Router(), ScanRouter()
            for p in patterns:
                r.add(p)
                s.process_handler(p)
            for n in range(0, 5):
                for combo in itertools.product(alphabet + ["z"], repeat=n):
                    url = "/" + "/".join(combo)
                    want = brute_get(patterns, url)
                    self.assertEqual(r.get(url), want, (patterns, url))
                    self.assertEqual(s.get_handler(url), want, (patterns, url))
                    if want is not None:
                        self.assertEqual(r.all_matches(url)[0], want)



class TestAdversarial(unittest.TestCase):
    """Added by adversarial review."""

    def test_repeated_placeholder_name_rejected(self):
        r = Router()
        with self.assertRaises(ValueError):
            r.add("/{x}/{x}/q")
        with self.assertRaises(ValueError):
            r.add("/{p}/{*p}")
        self.assertIsNone(r.get("/a/b/c"))  # used to raise KeyError

    def test_rejected_pattern_leaves_router_untouched(self):
        r = Router()
        with self.assertRaises(ValueError):
            r.add("/new/{*rest}/tail")
        self.assertEqual(r.all_matches("/new/x/tail"), [])
        self.assertNotIn("new", r._root.literal)

    def test_trailing_slash_spelling_is_same_pattern(self):
        r = Router()
        r.add("/a/b")
        r.add("/a/b/")  # same segments, so a no-op
        self.assertEqual(r.get("/a/b"), "/a/b")

    def test_different_shapes_may_use_different_names(self):
        r = Router()
        r.add("/a/{x}/b")
        r.add("/a/{y}/c")
        self.assertEqual(r.match("/a/1/b"), ("/a/{x}/b", {"x": "1"}))
        self.assertEqual(r.match("/a/2/c"), ("/a/{y}/c", {"y": "2"}))
        with self.assertRaises(ValueError):
            r.add("/a/{z}/c")

    def test_params_after_backtrack_are_clean(self):
        r = Router()
        r.add("/a/{x}/{y}/z")
        r.add("/a/{w}/q")
        r.add("/{v}/{*rest}")
        self.assertEqual(r.match("/a/1/q"), ("/a/{w}/q", {"w": "1"}))
        self.assertEqual(r.match("/a/1/2/k"),
                         ("/{v}/{*rest}", {"v": "a", "rest": "1/2/k"}))

    def test_very_long_url_no_recursion_error(self):
        r = Router()
        depth = 5000
        r.add("/x" * depth)
        r.add("/x" * (depth - 1) + "/{last}")
        self.assertEqual(r.get("/x" * depth), "/x" * depth)
        self.assertEqual(r.match("/x" * (depth - 1) + "/y"),
                         ("/x" * (depth - 1) + "/{last}", {"last": "y"}))
        self.assertIsNone(r.get("/x" * (depth + 1)))

    def test_most_specific_example_from_notes(self):
        r = Router()
        r.add("/a/b/{y}/{z}")
        r.add("/a/{x}/c/d")
        self.assertEqual(r.get("/a/b/c/d"), "/a/b/{y}/{z}")
        self.assertEqual(r.get_most_specific("/a/b/c/d"), "/a/{x}/c/d")

if __name__ == "__main__":
    unittest.main()
