# i015: AI-assisted round: add LRU and LFU caches to an existing codebase

**Kind:** coding (topic trees, tries and linked lists). **Roles:** SWE. **Level:** IC14. **Round:** virtual onsite, AI-assisted coding, 45 minutes. **Reported month:** Aug 2026. **Difficulty:** untagged. **Mentions:** 1. The wider topic of AI-assisted cache extension has 4 mentions (see i004), and that count may already include this report.

**Source:** a reported Pinterest interview (Aug 2026). Only a short summary of this question was available. It gives the task and the way of working. The original code, its interface, the exact cache rules and the performance measure were not given. This bank wrote the project below and all of the examples.

## Problem

You receive an existing codebase and an AI assistant that can read it. You direct the assistant to do three things:

1. Add an LRU cache and an LFU cache to the project.
2. Write tests for them.
3. Measure their performance.

You do not have to type code yourself. You explain your ideas, give the assistant feedback on its work, and correct it when it is wrong. The report says that the goal seemed to be showing that you do not trust the AI blindly.

The report adds two facts about the round. It ran in CoderPad with a Claude Code plugin from the company, and this felt much like using such a tool at work. The recruiter called the round an experiment and said that it counts less than the other onsite rounds.

For this drill, the project is a small module with one interface and one cache (modeled here):

```python
class Cache(ABC):
    def __init__(self, capacity): ...           # ValueError unless capacity is an int >= 0
    def get(self, key, default=None): ...       # the stored value, or default for a missing key
    def put(self, key, value): ...              # store or overwrite, evicting one key first if needed
    def __len__(self): ...                      # number of stored keys
    def __contains__(self, key): ...            # membership, which is not a use

class FIFOCache(Cache): ...                     # evicts the key that was stored first

def make_cache(policy, capacity): ...           # knows only "fifo" today
```

Each cache holds at most `capacity` keys. A `get` that finds its key counts as one use, and so does every `put` that stores something. Add these parts:

- **`LRUCache(capacity)`:** It evicts the key whose latest use is oldest (least recently used).
- **`LFUCache(capacity)`:** It evicts the key with the fewest uses (least frequently used). When several keys tie, the one whose latest use is oldest leaves.
- **`make_cache(policy, capacity)`:** It now also accepts `"lru"` and `"lfu"`. Any unknown name raises `ValueError`.
- **`measure(cache, keys, clock=time.perf_counter)`:** It replays a list of requests. For each key it calls `get`, and after a miss it stores the key with `put(key, key)`. It returns `Measurement(requests, hits, seconds)`, which also has a `hit_rate` property.

In a blank exercise you write the existing parts too, because the drill starts from an empty file.

## Examples

The source gives no examples. All of these were written for this bank.

**Example 1:** `LRUCache(2)`

| Call | Result | Stored keys after the call |
|---|---|---|
| `put("A", 1)` | | A |
| `put("B", 2)` | | A, B |
| `get("A")` | 1 | A, B |
| `put("C", 3)` | | A, C |
| `get("B")` | None | A, C |

**Example 2:** `LFUCache(2)`

| Call | Result | Stored keys after the call |
|---|---|---|
| `put("A", 1)` | | A |
| `put("B", 2)` | | A, B |
| `get("A")` | 1 | A, B |
| `put("C", 3)` | | A, C |
| `get("B")` | None | A, C |
| `get("C")` | 3 | A, C |
| `put("D", 4)` | | C, D |

Before `put("D", 4)`, keys A and C both have 2 uses. The latest use of A is older, so A leaves.

**Example 3:** All caches have capacity 2 and receive `put("A", 1)`, `get("A")`, `put("B", 2)`, `put("C", 3)`. `FIFOCache` and `LRUCache` end with B and C. `LFUCache` ends with A and C.

**Example 4:** `measure` on new caches of capacity 2, where each letter is one request

| Requests | FIFO hits | LRU hits | LFU hits |
|---|---|---|---|
| A A B C A | 1 | 1 | 2 |
| A A A B C B C | 4 | 4 | 2 |

So neither new cache is better on every input.

## Constraints

The source states no limits. This bank uses the following ones.

- `0 <= capacity <= 100000`
- There are up to 300000 calls.
- Keys are hashable. Values can be any object, including `None`.
- Aim for `get` and `put` in constant time on average in both new caches.
- The whole round lasts 45 minutes, and that includes reading the code, testing and measuring.

## Variants

The source shows no variants. Both of these are additions that practice the "do not trust the AI blindly" part.

1. **Check a draft automatically:** Write `first_difference(cache, policy, capacity, calls)`. Here `cache` is a new cache that may be wrong, and `policy` is `"lru"` or `"lfu"`. Each call is `("get", key)` or `("put", key, value)`. Return the index of the first call after which the cache breaks the rules, or `None` when it follows them all. A wrong result, a wrong set of stored keys and an exception all break the rules. An unknown policy, a bad capacity or a badly formed call raises `ValueError`.

   **Example 5:** The calls are `put("A", 1)`, `put("B", 2)`, `get("A")`, `put("C", 3)`. A `FIFOCache(2)` checked against `"lru"` returns 3, because it keeps B and drops A. An `LRUCache(2)` returns `None`.

2. **Review this draft:** The assistant hands you the class below and says that all of its tests pass. List every defect, and give a short list of calls that shows each one.

```python
class DraftLFU:
    def __init__(self, capacity):
        self.capacity = capacity
        self.data = {}
        self.uses = {}

    def get(self, key, default=None):
        value = self.data.get(key)
        if not value:
            return default
        self.uses[key] += 1
        return value

    def put(self, key, value):
        if len(self.data) >= self.capacity:
            victim = min(self.uses, key=self.uses.get)
            del self.data[victim]
        self.data[key] = value
        self.uses[key] = self.uses.get(key, 0) + 1
```

## Follow-ups

The source shows no follow-up questions. The first three come from the tasks that the report names, and the rest are additions for practice.

1. **Directing the assistant:** What do you do before the first prompt, and what do you ask for?
2. **Trust:** How do you decide that the generated code is correct?
3. **Performance:** What do you measure, and what would make you doubt a number?
4. **Choice of policy:** When would you use LRU, and when LFU?
5. **Old favorites:** In an LFU cache, a key that was popular long ago can stay for a very long time. How do you fix this?
6. **Threads:** How do you make the caches safe when many threads call them?
7. **Built-in tools:** Why not use `functools.lru_cache`?

## Assumptions

- **Interface:** The source does not show one, so the class and function names here are choices of this bank.
- **LFU tie:** The source gives no rule. This bank evicts the key whose latest use is oldest.
- **Use count:** A stored key starts with 1 use. Each later hit or overwrite adds 1. A key that leaves and comes back starts again at 1.
- **What is not a use:** A missed `get` and a membership test change nothing.
- **FIFO overwrite:** An overwrite in `FIFOCache` keeps the place of the key in the eviction line.
- **New key:** The key that leaves is chosen before the new key joins, so a new key never evicts itself.
- **Exactly full:** A cache with `capacity` keys evicts nothing until another new key arrives. An overwrite never evicts.
- **Capacity 0:** This is legal. Such a cache never stores anything.
- **Bad capacity:** A negative number, a bool or a value that is not an integer raises `ValueError`. The upper limit is not checked.
- **Stored `None`, 0 and empty text:** These are normal values, and finding one is a hit.
- **Policy names:** They are lowercase and must match exactly.
- **Performance:** The source does not say what was measured. This bank uses the hit rate and the time per request. The clock starts after the request list is built.
- **No requests:** The hit rate of an empty replay is 0.0.
- **Threads:** One thread uses each cache in the base problem.
