# x009: In-memory file system with versions

**Metadata:** kind coding | topic trees, tries and linked lists | roles Software Engineer | level L5 | round technical phone screen | difficulty "not high" in the candidate's view | reported month Nov 2025, and again in a guide dated Apr 2026 | mentions 3 (the guide's count, which includes the Nov 2025 report)

**Source:** a reported Netflix interview (Nov 2025) and a guide dated Apr 2026. Only a short summary was available. It gives the four file operations, the need for versions, and the word "snapshot" as a keyword. The signatures, error types, examples and constraints below are mine.

## Problem

Build a small file system that lives in memory. A caller can create, read, update and delete text files. The system also remembers every earlier version of each file, so a caller can read an old state later. The interviewer wrote this question, so agree on the contract before you code. The candidate said that the talk about the code mattered more than its difficulty.

Design a class `VersionedFileSystem`. A new system holds no files. A file is named by a path such as `/docs/plan.txt`.

- `create(path, content)` adds a file and returns its new version number.
- `read(path, version=None)` returns the latest content, or the content of one numbered version.
- `update(path, content)` replaces the content of a file and returns its new version number.
- `delete(path)` removes a file and returns the version number that marks the deletion.
- `history(path)` returns one `VersionInfo(version, action)` for every version of the path, oldest first.

Each path has its own version numbers, and they start at 1. Every successful change adds 1, and a deletion counts as a change. Versions from before a deletion stay readable. If the path is created again, the numbers continue.

A call that cannot be done raises an error and changes nothing:

| Situation | Error |
|---|---|
| The path text is not valid | `InvalidPathError` (also a `ValueError`) |
| The file does not exist now, or the chosen version marks a deletion | `FileMissingError` |
| `create` is called while the file exists | `FileAlreadyExistsError` |
| The version number was never given out for this path | `UnknownVersionError` (also a `ValueError`) |

All of these errors derive from `FileSystemError`. Content that is not a string raises `TypeError`.

## Examples

The source shows no examples. All of these are mine.

**Example 1:** These calls run in order on one new system.

| Call | Result |
|---|---|
| `create("/a.txt", "one")` | `1` |
| `update("/a.txt", "two")` | `2` |
| `read("/a.txt")` | `"two"` |
| `read("/a.txt", 1)` | `"one"` |
| `create("/a.txt", "x")` | `FileAlreadyExistsError` |
| `delete("/a.txt")` | `3` |
| `read("/a.txt")` | `FileMissingError` |
| `read("/a.txt", 2)` | `"two"` |
| `read("/a.txt", 3)` | `FileMissingError`, because version 3 is the deletion |
| `create("/a.txt", "new")` | `4` |
| `history("/a.txt")` | `(1, "create"), (2, "update"), (3, "delete"), (4, "create")` |

**Example 2:** These calls run on a system where `/a.txt` has only version 1.

| Call | Result |
|---|---|
| `read("/a.txt", 0)`, `read("/a.txt", -1)`, `read("/a.txt", 2)` | `UnknownVersionError` for each one |
| `update("/b.txt", "x")`, `delete("/b.txt")`, `history("/b.txt")` | `FileMissingError` for each one |
| `create("b.txt", "x")`, `create("/", "x")`, `create("/b/", "x")`, `create("/b//c", "x")` | `InvalidPathError` for each one |

## Constraints

The source gives no limits. These are mine.

- There are up to $10^5$ operations in total.
- A path or a file may hold up to $10^5$ characters.
- One file may have up to $10^5$ versions, so the work of a read should not grow with that number.
- The base class serves one thread.

## Variants

The snapshot variant comes from a keyword in the guide. The append variant comes from a comparison with the public in-memory file system problem, where files only grow. The source gives no signatures for either one. The other three variants are my extensions. Variants 1 to 4 live in `ExtendedFileSystem`, and variant 5 lives in `FolderFileSystem`.

1. **Snapshots of the whole system:** `snapshot()` marks the present state of all files and returns an id, starting at 1. `read_at(path, snapshot_id)` returns the content that the file had at that moment. `list_at(snapshot_id)` returns the sorted paths of the files that existed at that moment. An id that was never given out raises `UnknownSnapshotError` (also a `ValueError`).
2. **Append:** `append(path, text)` adds text to the end of an existing file as a new version, and it returns the version number.
3. **Restore:** `restore(path, version)` makes the content of an old version current again. It adds a new version and keeps all later ones. It also brings back a deleted file.
4. **Guarded update:** `update_if(path, content, expected_version)` updates the file only if its latest version is the expected one. Otherwise it raises `VersionConflictError`.
5. **Folders:** `list_folder(path)` returns the sorted names directly inside a folder. A folder exists while at least one existing file is somewhere below it, and `/` exists from the start. One path cannot be a file and a folder at the same time, and `create` raises `PathConflictError` in that case.

## Follow-ups

The report says that the talk went on as a small system design about using this code in a real system. The guide says that follow-ups often move to persistence and scale. The exact questions were not given, so these are my wording of that discussion.

1. How do you keep the data after a restart or a crash? Question x030 is the design version of this one.
2. How do you make it safe for many threads or many clients?
3. How do you stop old versions from using too much memory?
4. How do you store large files that change a little each time?
5. How do you grow it beyond one machine?
6. What would you add before you run it in production?

## Assumptions

- **Scope of a version:** A version number belongs to one path. A state of the whole system is a snapshot, which is variant 1.
- **First version:** `create` gives version 1 to a path that was never used.
- **Deletion:** `delete` takes a version number of its own. Reading that number raises `FileMissingError`. Earlier versions stay readable, and `history` still works.
- **Create after delete:** The numbers continue and never start over, so an old number never changes its meaning.
- **Create and update stay separate:** `create` never overwrites, and `update` never creates a file.
- **Same content:** An update with equal content still adds a version.
- **Content:** Content is a Python string, and the empty string is valid content. Bytes and `None` raise `TypeError`.
- **Valid path:** A path starts with `/` and has nonempty names split by single slashes. A trailing slash, a double slash and a value that is not a string are errors. The root `/` is not a file.
- **Names:** Names are case-sensitive and may hold any character except `/`. The names `.` and `..` have no special meaning.
- **Folders in the base problem:** The base class treats a path as one whole name, so `/a` and `/a/b` may both be files. Only `FolderFileSystem` forbids that.
- **Version numbers:** Only an `int` from 1 to the latest number is valid. Zero, negative numbers, `True` and `1.0` raise `UnknownVersionError`. In `read`, `None` means the latest version.
- **Order of checks:** The path text comes first, then the content type, then the existence of the file, then the version number.
- **Never-used path:** Every operation except `create` raises `FileMissingError` for it, whatever version is given.
- **Snapshot boundary:** A snapshot holds every change made before the `snapshot()` call and no change made after it. Two snapshots without a change in between get different ids and show the same state.
- **Restore:** Restoring the latest version is allowed and adds a version. Restoring a version that marks a deletion raises `FileMissingError`.
- **Guarded update on a deleted file:** It raises `FileMissingError`. A number that was never given out raises `UnknownVersionError`, and an older number raises `VersionConflictError`.
- **Folder of a deleted file:** A folder disappears with its last existing file. Its name can then be used for a file, and old versions below it stay readable. `list_folder` on a file or on a missing folder raises `FileMissingError`.
- **Action names:** `history` uses the words `create`, `update`, `delete`, `append` and `restore`. A guarded update counts as `update`.
