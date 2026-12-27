"""Linear scan of handler patterns, literal before placeholder."""
from __future__ import annotations

import random
import unittest

SEED = 20261211


def _split(path):
    for sep in ("?", "#"):
        cut = path.find(sep)
        if cut != -1:
            path = path[:cut]
    return [seg for seg in path.split("/") if seg]


def _is_param(seg):
    return len(seg) >= 2 and seg[0] == "{" and seg[-1] == "}" and not seg.startswith("{*")


def oracle_lookup(patterns, url):
    segs = _split(url)
    best = None
    for pattern in patterns:
        psegs = _split(pattern)
        if len(psegs) != len(segs):
            continue
        if any(not _is_param(a) and a != b for a, b in zip(psegs, segs)):
            continue
        key = tuple(1 if _is_param(a) else 0 for a in psegs)
        if best is None or key < best[0]:
            best = (key, pattern)
    return None if best is None else best[1]


class RouterDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        literals = ["users", "photo", "files", "a", "b"]
        checked = 0
        while checked < 500:
            router = solution.Router()
            patterns = []
            for _ in range(rng.randint(0, 5)):
                parts = []
                for _k in range(rng.randint(0, 3)):
                    if rng.random() < 0.6:
                        parts.append(rng.choice(literals))
                    else:
                        parts.append("{id}")
                pattern = "/" + "/".join(parts)
                try:
                    router.process_handler(pattern)
                except ValueError:
                    continue
                if pattern not in patterns:
                    patterns.append(pattern)
            url_parts = [rng.choice(literals) for _ in range(rng.randint(0, 3))]
            url = "/" + "/".join(url_parts)
            got = router.get_handler(url)
            want = oracle_lookup(patterns, url)
            if got != want:
                self.fail(f"router seed {SEED} patterns {patterns} url {url} got {got} want {want}")
            checked += 1


if __name__ == "__main__":
    unittest.main()
