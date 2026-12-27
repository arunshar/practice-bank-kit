# f016: In-memory file system

- **Kind:** coding
- **Topic:** trees, tries and linked lists
- **Roles:** SWE
- **Level:** untagged
- **Round:** phone screen and onsite coding, 50 minutes
- **Reported month:** Aug 2026
- **Mentions:** 2
- **Difficulty:** medium
- **Source:** a reported Snowflake interview (Aug 2026). The full page was available. It gives the class, the four signatures, the rules and two follow-ups. It shows no examples and no limits.

## Problem

Write a class `FileSystem` that keeps directories and text files in memory. A new object holds only the root directory `/`, and the root is empty. A path is absolute, and `/` separates its names. For example, `/a/b` is the entry `b` inside the directory `/a`.

```python
class FileSystem:
    def ls(self, path: str) -> list[str]: ...
    def mkdir(self, path: str) -> None: ...
    def addContentToFile(self, filePath: str, content: str) -> None: ...
    def readContentFromFile(self, filePath: str) -> str: ...
```

- `ls(path)` on a directory returns the names of the files and directories directly inside it, in lexicographic order. On a file, it returns a list with one item, which is the name of that file.
- `mkdir(path)` creates the directory and every missing directory above it. It does nothing when the directory exists.
- `addContentToFile(filePath, content)` adds `content` to the end of the file. It first creates the file, and any missing directories above it, when they are missing.
- `readContentFromFile(filePath)` returns everything in the file.

The source tells the candidate to ask what should happen on invalid paths. This entry raises an error in those cases, and a call that fails leaves the file system unchanged:

| Situation | Error |
|---|---|
| The text is not a well-formed absolute path | `ValueError` |
| The content is not a string | `TypeError` |
| A name on the path is missing in `ls` or `readContentFromFile` | `FileNotFoundError` |
| The path goes through a file, such as `/f/x` when `/f` is a file | `NotADirectoryError` |
| A file operation gets the path of a directory | `IsADirectoryError` |
| `mkdir` gets the path of a file | `FileExistsError` |

## Examples

The source shows no examples. All of these are mine. The calls in each example run in order on one new object.

**Example 1:** The calls make a directory, append twice and read.

| Call | Result |
|---|---|
| `ls("/")` | `[]` |
| `mkdir("/a/b/c")` | `None` |
| `addContentToFile("/a/b/c/d", "hello")` | `None` |
| `ls("/")` | `["a"]` |
| `readContentFromFile("/a/b/c/d")` | `"hello"` |
| `addContentToFile("/a/b/c/d", " world")` | `None` |
| `readContentFromFile("/a/b/c/d")` | `"hello world"` |
| `ls("/a/b/c/d")` | `["d"]` |

**Example 2:** Files and directories are listed together, and parents appear on demand.

| Call | Result |
|---|---|
| `addContentToFile("/logs/b.txt", "x")` | `None`, and `/logs` is created |
| `mkdir("/logs/c")` | `None` |
| `mkdir("/logs/a")` | `None` |
| `mkdir("/logs/c")` | `None`, and nothing changes |
| `ls("/logs")` | `["a", "b.txt", "c"]` |
| `ls("/logs/b.txt")` | `["b.txt"]` |

**Example 3:** The object holds the file `/f` and the directory `/d`.

| Call | Result |
|---|---|
| `ls("/no")` | `FileNotFoundError` |
| `readContentFromFile("/d")` | `IsADirectoryError` |
| `addContentToFile("/d", "x")` | `IsADirectoryError` |
| `mkdir("/f")` | `FileExistsError` |
| `mkdir("/f/g")` | `NotADirectoryError` |
| `ls("/d/")` | `ValueError` |

## Constraints

The source gives no limits. These are mine.

- A path may hold up to $10^5$ characters, and it may be many thousands of levels deep.
- The file system may hold up to $10^5$ entries.
- One file may receive many small appends.
- Everything runs on one thread.

## Variants

The question page shows no variant. A separate list of bare titles for Snowflake also names an in-memory file system with delete. Only that title was available, so this entry covers it with follow-up 1.

## Follow-ups

The first two follow-ups come from the source as a short prompt to add `delete` and `mv`. The source gives no rules for them, so the rules are mine. The class `ExtendedFileSystem` holds both.

1. **Delete (from the source):** Add `delete(path, recursive=False)`. It removes a file or an empty directory. A directory with entries raises `DirectoryNotEmptyError` unless `recursive` is true, and then everything inside goes too. The root raises `ValueError`.
2. **Move (from the source):** Add `mv(source, destination)`. It gives a file or a whole directory the exact new path `destination`.

   **Example 4 (mine):** The object holds the file `/a/b/f` with the text `"hi"` and the empty directory `/z`.

   | Call | Result |
   |---|---|
   | `delete("/a")` | `DirectoryNotEmptyError` |
   | `mv("/a/b", "/z/c")` | `None` |
   | `readContentFromFile("/z/c/f")` | `"hi"` |
   | `mv("/a", "/z")` | `FileExistsError` |
   | `mv("/z", "/z/c/d")` | `ValueError` |
   | `delete("/a")` | `None` |
   | `delete("/z", recursive=True)` | `None` |
   | `ls("/")` | `[]` |

3. **Order of names (from the source notes):** Is it better to sort the names on each `ls`, or to keep them sorted all the time?
4. **Threads (mine):** Several threads call the methods at the same time. What must be protected?
5. **Restart (mine):** How would you keep the data after the process stops?
6. **Relative paths (mine):** How would you add a current directory with `.` and `..`?

## Assumptions

- **Well-formed path:** A path is `/`, or it starts with `/` and has nonempty names split by single slashes. A trailing slash, a double slash, an empty text and a value that is not a string all raise `ValueError`.
- **Names:** Names are case-sensitive and may hold any character except `/`. The names `.` and `..` have no special meaning in the base problem.
- **Order:** Names are sorted by Unicode code point, which is the order of Python strings. So `"B"` comes before `"a"`, and `"a10"` comes before `"a2"`.
- **One namespace:** A directory cannot hold a file and a directory with the same name.
- **Root:** `mkdir("/")` does nothing. The file operations raise `IsADirectoryError` for the root.
- **Empty content:** Adding `""` to a missing file creates an empty file. Adding `""` to an existing file changes nothing.
- **First problem wins:** When a path has several problems, the error is for the first one on the way down from the root. Malformed text is checked before that, and so is the type of the content.
- **Failed calls:** A failed call creates nothing, including directories above the target.
- **Delete:** The caller must ask for a recursive delete, because losing a whole directory by accident is worse than one more argument. The flag has no effect on a file.
- **Move target:** `destination` is the full new path. `mv("/f", "/d")` does not mean "put `f` inside `/d`", as the shell command would.
- **Move onto an existing path:** This raises `FileExistsError` and never overwrites. It includes moving a path onto itself and moving onto the root.
- **Move and parents:** The directory above `destination` must exist, and `mv` does not create it.
- **Move below itself:** A destination below the source raises `ValueError`, also when the source is a file.
- **Order of checks in `mv`:** Malformed paths come first. Then come a source that is the root, a source that cannot be found, a destination below the source, the directory above the destination, and an existing destination.
