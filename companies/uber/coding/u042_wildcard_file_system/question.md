# u042: In-memory file system with wildcard cd

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** untagged | **Round:** phone screen, object-oriented design | **Difficulty:** hard | **Reported month:** Aug 2026 | **Mentions:** 1

**Source:** a reported Uber interview (Aug 2026). The source gives the three operations, the path symbols, the rule that a wildcard may cross several levels, and one short example without a tree. It leaves the rule for several matches open on purpose. The class name, error types, worked examples and limits below are mine.

## Problem

Build a small file system that lives in memory and holds only directories. It starts with an empty root directory, `/`, and it remembers which directory you are in. You begin at the root.

Support three operations:

- `mkdir(name)` creates a directory with that name inside the current directory. It does not move you.
- `pwd()` returns the absolute path of the current directory. The root is `/`.
- `cd(path)` works out which directory `path` refers to and moves you there. If there is no such directory, it reports an error and you stay where you are.

A path is a list of components separated by `/`. A path that starts with `/` begins at the root, and any other path begins at the current directory. A component is one of these:

| Component | Meaning |
|---|---|
| a name | the child directory with that name |
| `.` | the same directory |
| `..` | the parent directory |
| `*` | any directory below this one, at any depth and not only one level down |

A path with `*` can fit several directories. The prompt mentions this case but does not say what to do, so you must ask. In this entry the default is an error that leaves you where you are.

Write the class `FileSystem` with these methods. Report failures with these exceptions, which all derive from `FileSystemError`:

| Situation | Exception |
|---|---|
| The name or path text is not valid | `InvalidPathError` |
| `mkdir` finds that the name exists already | `DirectoryExistsError` |
| `cd` finds no directory that fits | `DirectoryNotFoundError` |
| `cd` finds more than one directory that fits | `AmbiguousPathError` |

## Examples

**From the source:** the path `a/*/c` may reach a directory `c` that is more than one level below `a`. The source gives no tree and no output.

All of the examples below are mine. They use this tree:

```text
/
  a
    b
      x
        c
    d
  e
    c
  f
    c
```

| Start | Call | `pwd()` afterwards or error | Reason |
|---|---|---|---|
| `/` | `cd("a/*/c")` | `/a/b/x/c` | The `*` stands for `b/x`. |
| `/a/b` | `cd("../d")` | `/a/d` | This is an ordinary relative path. |
| `/a/b` | `cd("/e/./c")` | `/e/c` | The path starts at the root. |
| `/a` | `cd("../../..")` | `/` | The parent of the root is the root. |
| `/a` | `cd("//e///c/")` | `/e/c` | Extra slashes change nothing. |
| `/a` | `cd("nope")` | `DirectoryNotFoundError`, still `/a` | There is no such child. |
| `/a` | `cd("nope/..")` | `DirectoryNotFoundError`, still `/a` | Every directory on the way must exist. |
| `/` | `cd("*/c")` | `AmbiguousPathError`, still `/` | `/a/b/x/c`, `/e/c` and `/f/c` all fit. |
| `/` | `cd("e/*/..")` | `/e` | The `*` fits only `/e/c`, and its parent is `/e`. |
| `/` | `cd("e/*/c")` | `DirectoryNotFoundError`, still `/` | The `*` needs at least one level here. |

## Constraints

The source gives no limits. These are mine.

- There are at most $10^5$ directories, and the tree may be tens of thousands of levels deep.
- One path has at most $10^4$ characters and may contain many `*` components.
- One thread uses the file system.

## Variants

The source leaves the first two rules open, so an interviewer can choose either side. The third variant is mine.

1. **Zero levels:** `FileSystem(star_min_levels=0)` lets `*` also stand for no level at all. Then `e/*/c` reaches `/e/c`.
2. **Pick one match:** `FileSystem(on_many="first")` moves to one match when several fit. It takes the match with the fewest levels below the root. Matches on the same level are compared name by name from the root, and the smaller name wins. In the example tree, `cd("/*/c")` moves to `/e/c`.
3. **List the matches:** `matches(path)` returns the absolute paths of all directories that fit, in the order of variant 2, and does not move. It returns an empty list when nothing fits.

## Follow-ups

The source shows no separate follow-up list. It advises building ordinary `cd` first and adding the wildcard later without changing the public methods. These follow-ups are mine.

1. How do you add the wildcard without rewriting ordinary `cd`?
2. Wildcard calls are frequent and the tree is large. How do you make `*/name` faster?
3. How would you support both `*` for one level and `**` for many levels, and patterns such as `lo*`?
4. How would you add `rmdir` and a move operation?
5. How would you make it safe for several threads and several users?
6. What changes if a directory can be a symbolic link?

## Assumptions

1. **Wildcard depth:** `*` stands for one or more levels by default. The source asks the candidate to settle this. Two `*` components in a row need at least two levels.
2. **Several matches:** The default is `AmbiguousPathError`, because a silent guess could move the user to the wrong place.
3. **One directory, many ways:** Matches are counted as distinct directories. If the wildcard can reach the same directory in several ways, that is one match.
4. **`..` after `*`:** It moves every directory matched so far to its parent. `*/..` from the root can therefore fit the root itself.
5. **Root:** The parent of the root is the root, so `..` at the root is not an error.
6. **Slashes:** Repeated slashes and a slash at the end are ignored. A path made only of slashes is the root.
7. **Empty text:** `cd("")` and `mkdir("")` raise `InvalidPathError`.
8. **Whole component only:** `*` is a wildcard only when it is the entire component. A component such as `lo*` raises `InvalidPathError`.
9. **Names:** `mkdir` takes one name and not a path. It rejects `.`, `..`, and any name that contains `/` or `*`. Names are case-sensitive, and every other character is allowed, including spaces. `...` is an ordinary name.
10. **Existing name:** `mkdir` on an existing name raises `DirectoryExistsError` and changes nothing.
11. **Error style:** The source says that `cd` returns an error. I raise exceptions, which is the usual Python form. Successful `mkdir` and `cd` calls return `None`.
12. **Failed call:** Any failed call leaves the tree and the current directory unchanged.
13. **Name order:** Names are compared as Python compares strings, which is by code point.
14. **Settings:** A `star_min_levels` other than the integer 0 or 1, or an `on_many` other than `"error"` or `"first"`, raises `ValueError`.
