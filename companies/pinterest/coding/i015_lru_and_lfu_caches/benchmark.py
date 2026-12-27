"""Benchmark for i015. Run: python3 benchmark.py

Table 1 checks that the time per request stays about flat as the capacity grows.
Table 2 compares hit rates on three request patterns. The hit rates are seeded and repeatable.
"""
import random
import statistics

from solution import LRUCache, make_cache, measure


class PlainDictLRU:
    """A draft that looks constant-time: it deletes and reinserts keys in a plain dict."""

    def __init__(self, capacity):
        self.capacity, self.data = capacity, {}

    def get(self, key, default=None):
        if key not in self.data:
            return default
        self.data[key] = value = self.data.pop(key)
        return value

    def put(self, key, value):
        self.data.pop(key, None)
        if len(self.data) == self.capacity:
            del self.data[next(iter(self.data))]
        self.data[key] = value


class ScanLFU:
    """A correct draft that scans every key for each eviction."""

    def __init__(self, capacity):
        self.capacity, self.data, self.now = capacity, {}, 0

    def get(self, key, default=None):
        if key not in self.data:
            return default
        self.now += 1
        value, uses, _ = self.data[key]
        self.data[key] = (value, uses + 1, self.now)
        return value

    def put(self, key, value):
        if key not in self.data and len(self.data) == self.capacity:
            del self.data[min(self.data, key=lambda k: self.data[k][1:])]
        self.now += 1
        self.data[key] = (value, 1, self.now)


def ns_per_request(make, capacity, requests, runs=3):
    """Median of several runs. The cache is filled first, so the timed part evicts."""
    rng = random.Random(1)
    keys = [rng.randrange(3 * capacity) for _ in range(requests)]
    times = []
    for _ in range(runs):
        cache = make(capacity)
        measure(cache, range(capacity))
        times.append(measure(cache, keys).seconds / requests * 1e9)
    return statistics.median(times)


def traces():
    rng = random.Random(2)
    weights = [1 / rank for rank in range(1, 10_001)]
    skewed = rng.choices(range(10_000), weights, k=100_000)
    scan, fresh = [], 1_000_000
    for _ in range(200):
        scan += [rng.randrange(50) for _ in range(200)] + list(range(fresh, fresh + 200))
        fresh += 200
    shift = [base + rng.randrange(80) for base in range(0, 1000, 100) for _ in range(5_000)]
    return {"skewed, 1/rank": skewed, "hot keys plus scans": scan, "hot set that moves": shift}


if __name__ == "__main__":
    print("ns per request, uniform keys over 3 x capacity")
    makers = {"LRUCache": LRUCache, "LFUCache": lambda c: make_cache("lfu", c),
              "plain dict LRU": PlainDictLRU, "scan LFU": ScanLFU}
    for name, make in makers.items():
        cells = []
        for capacity in (1_000, 10_000, 100_000):
            if name == "scan LFU" and capacity == 100_000:
                cells.append("skipped")
                continue
            requests = 2_000 if name == "scan LFU" else 300_000
            cells.append(f"{ns_per_request(make, capacity, requests):,.0f}")
        print(f"  {name:15s}", *(f"{c:>12s}" for c in cells))
    print("hit rate at capacity 100")
    for name, keys in traces().items():
        print(f"  {name:20s}", *(f"{p} {measure(make_cache(p, 100), keys).hit_rate:.3f} "
                                 for p in ("fifo", "lru", "lfu")))
