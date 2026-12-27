# r012: File system directory manager

**Metadata:** kind: coding | topic: trees, tries and linked lists | roles: Software Engineer | level: SDE-2 | round: phone screen, low-level design (LLD) | reported month: Jun 2026 | mentions: 1 | difficulty: not stated

**Source:** a reported Rippling interview (Jun 2026). Only a short summary was available. It gives the four operations (create a file, create a directory, delete, and list the current directory) and one follow-up about deep nesting and search. It gives no signatures, rules, examples or limits. The method names, `change_directory`, `working_directory`, the errors, the examples and the limits below are mine. The candidate passed and said later that the round did not use AI coding tools. Some readers of the report doubted it, so treat the details as uncertain.

## Problem

Build a small tool that manages a tree of files and directories in memory. It starts with an empty root directory, `/`, and it remembers which directory you are in. You begin at the root.

Write the class `DirectoryManager`:

```python
class DirectoryManager:
    def create_file(self, name: str) -> None: ...
    def create_directory(self, name: str) -> None: ...
    def delete(self, name: str, recursive: bool = False) -> None: ...
    def list_contents(self) -> List[str]: ...
    def change_directory(self, path: str) -> None: ...
    def working_directory(self) -> str: ...
```

- `create_file(name)` adds an empty file to the current directory.
- `create_directory(name)` adds an empty directory to the current directory. It does not move you.
- `delete(name, recursive)` removes one entry of the current directory. A directory that still has entries is removed only when `recursive` is true, and then everything inside it goes too.
- `list_contents()` returns the names in the current directory in sorted order. A directory name is shown with a `/` at the end.
- `change_directory(path)` moves you to another directory. The path may be absolute or relative, and it may use `.` and `..`.
- `working_directory()` returns the absolute path of the current directory.

A call that fails raises one of these errors and changes nothing:

| Situation | Error |
|---|---|
| The name or path is not valid | `ValueError` |
| The current directory already has an entry with the new name | `FileExistsError` |
| A name does not exist | `FileNotFoundError` |
| `change_directory` meets a file where it needs a directory | `NotADirectoryError` |
| `delete` meets a directory with entries, and `recursive` is false | `DirectoryNotEmptyError` |

## Examples

The source shows no examples. All of these are mine. The calls in each example run in order on one new object.

**Example 1:** These are the four reported operations.

| Call | Result |
|---|---|
| `list_contents()` | `[]` |
| `create_directory("src")` | `None` |
| `create_file("notes.txt")` | `None` |
| `list_contents()` | `["notes.txt", "src/"]` |
| `create_file("src")` | `FileExistsError` |
| `delete("notes.txt")` | `None` |
| `list_contents()` | `["src/"]` |

**Example 2:** You move around, and then you delete a directory with entries.

| Call | Result |
|---|---|
| `create_directory("a")` | `None` |
| `change_directory("a")` | `None` |
| `create_directory("b")` | `None` |
| `create_file("f")` | `None` |
| `change_directory("./b")` | `None` |
| `working_directory()` | `"/a/b"` |
| `change_directory("../f")` | `NotADirectoryError`, and you stay in `/a/b` |
| `change_directory("../../..")` | `None`, and you are at `/` |
| `delete("a")` | `DirectoryNotEmptyError` |
| `delete("a", recursive=True)` | `None` |
| `change_directory("a")` | `FileNotFoundError` |

## Constraints

The source gives no limits. These are mine.

- There are at most $10^5$ entries.
- The tree may be tens of thousands of levels deep.
- One thread uses the object.

## Variants

The source shows no variants. This one is mine, and it turns the search part of the reported follow-up into code.

1. **Search below the current directory:** Add two methods to `DirectoryManager`. Both return the absolute paths of matching files and directories at any depth below the current directory, sorted as text.
   - `find(name)` matches entries whose name is exactly `name`.
   - `find_prefix(prefix)` matches entries whose name starts with `prefix`.

   Then write `FastSearchDirectoryManager`. It has the same methods and gives the same answers. It is meant for a large tree that is searched far more often than it is changed.

   **Example 3 (mine):** The tree holds the files `/log`, `/a/log`, `/a/b/log` and `/a/b/login`.

   | Current directory | Call | Result |
   |---|---|---|
   | `/` | `find("log")` | `["/a/b/log", "/a/log", "/log"]` |
   | `/a/b` | `find("log")` | `["/a/b/log"]` |
   | `/a` | `find_prefix("log")` | `["/a/b/log", "/a/b/login", "/a/log"]` |
   | `/a` | `find("a")` | `[]`, because a search does not include the current directory |

## Follow-ups

The first two follow-ups come from the source, which asks them as one question. The others are mine.

1. **Deep nesting (from the source):** How does your design handle directories that are nested very deeply?
2. **Search (from the source):** How do you make search efficient?
3. **Delete by path:** What changes if `delete` accepts any path, so it can remove a directory that you are inside?
4. **Move and rename:** How would you add a move of a whole directory? What happens to search?
5. **Threads and sessions:** Several users each have their own current directory in one shared tree. What changes?
6. **Persistence:** How would you store this tree in a database?

## Assumptions

1. **Current directory:** The report lists the current directory but no command to change it. I add `change_directory` and `working_directory`, because without them the current directory could only be the root.
2. **Names, not paths:** `create_file`, `create_directory` and `delete` take one name inside the current directory. It follows that no call can delete the current directory or anything above it.
3. **Valid names:** A name is a nonempty string without `/`, and it is not `.` or `..`. Every other character is allowed, so `...` and `.git` are ordinary names. Names are case-sensitive.
4. **One namespace:** A file and a directory in the same directory cannot share a name. Creating a name that exists raises `FileExistsError`, also when both are directories.
5. **Files are empty:** The report asks only to create files, so files hold no content.
6. **Delete:** The caller must ask for a recursive delete, because losing a whole directory by accident is worse than one more argument. The flag has no effect on a file or an empty directory.
7. **Listing order:** Names are compared by Unicode code point, as Python compares strings. The `/` mark is added after sorting and does not affect the order. The directory `a` therefore comes before the file `a!`.
8. **Paths:** A path that starts with `/` begins at the root. Repeated slashes and a slash at the end are ignored. The parent of the root is the root. An empty path raises `ValueError`.
9. **Every step must exist:** `change_directory("nope/..")` raises `FileNotFoundError`. A path that goes through a file raises `NotADirectoryError`, even when the next part is `..`. The first problem on the way decides the error.
10. **Search results:** `find` and `find_prefix` return paths without a `/` at the end, also for directories. They compare whole paths as text when they sort. The current directory itself is never a result.
11. **Search input:** `find` needs a valid name. A prefix may be any string without `/`, and the empty prefix matches every entry. Anything else raises `ValueError`.
