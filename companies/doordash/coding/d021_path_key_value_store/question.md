# d021: Key-value store with directory paths

**Metadata:** kind coding | topic trees, tries and linked lists | roles SWE | level untagged | round phone screen Code Craft (object design), 60 minutes | reported month Apr 2026 | difficulty medium | mentions 1, single report

**Source:** a reported DoorDash interview (Apr 2026). The question page gives the path style, the starting root, the four operations with their rules, the four signatures, the freedom to choose return values, and two follow-ups. It shows no worked examples and no limits.

## Problem

Design a class `PathKeyValueStore` that keeps values under names shaped like directory paths. A path such as `/a/b/c` sits below `/a/b`, which sits below `/a`, which sits below the root `/`. Every path in the store has its own value, including paths that have other paths below them.

A new store holds one path. It is the root `/`, and its value is `"root"`.

The source gives these signatures:

```python
class PathKeyValueStore:
    def create(self, path: str, value: str) -> str: ...
    def set(self, path: str, value: str) -> str: ...
    def get(self, path: str) -> str: ...
    def remove(self, path: str) -> str: ...
```

- `create(path, value)` adds a new path. The path directly above it must exist already.
- `set(path, value)` replaces the value of an existing path.
- `get(path)` returns the value of an existing path.
- `remove(path)` removes an existing path that has nothing below it. The root can never be removed. The source's text calls this operation `delete`, so `delete` must be another name for it.

The source lets the candidate choose what the calls return. In this bank, `create`, `set` and `remove` return `"OK"`, and `get` returns the value. An operation that cannot be done raises an error and leaves the store unchanged:

| Situation | Error |
|---|---|
| The text is not a valid path | `InvalidPathError` (also a `ValueError`) |
| The path is missing, or `create` finds no path directly above | `PathNotFoundError` |
| `create` is called on a path that exists | `PathExistsError` |
| `remove` is called on a path that has something below it | `NotLeafError` |
| `remove` is called on the root | `RootDeletionError` |

All five errors derive from `PathStoreError`.

## Examples

The source shows no worked examples. It gives only the starting state, which is the first row of Example 1. Every other row is mine. The source also names five cases to test, and Example 3 writes them out with values of my own.

**Example 1:** These calls run in order on one new store.

| Call | Result |
|---|---|
| `get("/")` | `"root"` |
| `create("/a", "1")` | `"OK"` |
| `create("/a/b", "2")` | `"OK"` |
| `get("/a/b")` | `"2"` |
| `set("/a", "9")` | `"OK"` |
| `get("/a")` | `"9"` |
| `remove("/a")` | `NotLeafError`, because `/a/b` is below it |
| `remove("/a/b")` | `"OK"` |
| `remove("/a")` | `"OK"` |
| `get("/a")` | `PathNotFoundError` |

**Example 2:** These calls each run on a new store.

| Call | Result |
|---|---|
| `create("/x/y", "1")` | `PathNotFoundError`, because `/x` is missing |
| `create("/", "1")` | `PathExistsError` |
| `remove("/")` | `RootDeletionError` |
| `get("a")`, `get("")`, `get("/a/")`, `get("//a")` | `InvalidPathError` for each one |

**Example 3:** These calls run in order on one new store.

| Call | Result |
|---|---|
| `create("/a/b", "1")` | `PathNotFoundError`, because `/a` is missing |
| `set("/a", "1")` | `PathNotFoundError` |
| `get("/a")` | `PathNotFoundError` |
| `create("/a", "1")`, then `create("/a/b", "2")` | `"OK"` for both |
| `remove("/a")` | `NotLeafError` |
| `remove("/")` | `RootDeletionError` |

## Constraints

The source gives no limits. These are mine.

- A path may hold up to $10^5$ characters, and it may be many thousands of levels deep.
- The store may hold up to $10^5$ paths.
- One path may have many paths directly below it, so the work of an operation should not grow with that number.

## Variants

The first variant comes from an open point that the source says to ask about. The other three are my extensions. All four live in the class `ExtendedPathStore`.

1. **Set that also adds (from the source's question):** The source says to ask whether `set` on a missing path is an error or adds the path. The base class treats it as an error. `upsert(path, value)` is the other choice. It replaces the value of an existing path, and it adds a missing path when the path directly above exists. It returns `"OK"`.
2. **List children (mine):** `list_children(path)` returns the names directly below a path in sorted order.
3. **Create with parents (mine):** `create_with_parents(path, value, parent_value="")` also adds every missing path above the target. Each added parent gets `parent_value`, and parents that exist keep their values. It returns `"OK"`.
4. **Remove a subtree (mine):** `delete_subtree(path)` removes a path and everything below it. The root is still protected. It returns `"OK"`.

## Follow-ups

The first two come from the source. The others are mine.

1. How would you make the store safe for many threads?
2. How would you keep the data after a restart?
3. How would you let a caller watch a path for changes?
4. How would you rename or move a subtree?
5. How would you split the store across machines?

## Assumptions

- **Missing parent:** `create` fails when the path directly above is missing. The source does not say this, and it is the usual rule for this kind of store.
- **Existing path:** `create` never overwrites. It fails when the path exists, and this includes the root.
- **Missing path:** `set`, `get` and `remove` raise `PathNotFoundError`. `set` never creates a path.
- **Error style:** Failures raise exceptions. A status text returned by `get` could be confused with a stored value.
- **Root value:** `set("/", value)` is allowed, because the source protects the root only from deletion.
- **Values:** The signatures say that a value is a string, and `""` is a valid one. The store does not check the type, and it keeps the object without copying it.
- **Trailing slash:** The source lists `/a/b` against `/a/b/` as an edge case and does not fix the rule. I reject the trailing slash. Ignoring it is the other reasonable rule.
- **Return values:** The source accepts `"OK"`, the affected value or a boolean as text. I chose `"OK"` for every change.
- **Valid path:** A path is `/`, or it starts with `/` and has nonempty names split by single slashes. A trailing slash and a double slash are errors. A value that is not a string is also an invalid path.
- **Names:** Names are case-sensitive and may hold any character except `/`. The names `.` and `..` have no special meaning, and spaces are kept.
- **Order of checks:** The path text is checked first. The root rule for `remove` comes next, so removing the root gives `RootDeletionError` whether or not it has children.
- **Leaf after removal:** A path becomes a leaf again when its last child is removed.
- **Removed paths:** A removed path can be created again. It starts with no children and with the new value.
- **Threads:** The base class serves one thread.
- **Set that also adds:** `upsert` on `/` replaces the root's value. A missing parent still raises `PathNotFoundError`.
