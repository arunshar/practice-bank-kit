# e001: In-memory Unix-style file system

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** not stated | **Round:** phone screen, 60 minutes | **Difficulty:** medium | **Reported month:** Oct 2026 (last asked 24 Oct 2026) | **Mentions:** 10

**Source:** a reported Perplexity interview (Oct 2026). The full question was available, but it gave no approach and no solution. The source gives the class, five signatures, the rules and one worked example for each of Parts 1 and 2. The error types, the Part 3 details and everything marked as mine are my additions.

## Problem

Write a class `InMemoryUnixFileSystem` that keeps directories and files in memory. A new object holds only the empty root directory `/`. The question arrives in parts. Each part has its own tests, and the tests of the earlier parts must keep passing.

```python
class InMemoryUnixFileSystem:
    def __init__(self, mkdir_parents: bool = True) -> None: ...
    # Part 1
    def touch(self, path: str) -> None: ...
    def mkdir(self, path: str) -> None: ...
    def ls(self, path: str = ".") -> list[str]: ...
    # Part 2
    def rm(self, path: str) -> bool: ...
    def rmdir(self, path: str) -> bool: ...
    # Part 3
    def cd(self, path: str) -> None: ...
    def pwd(self) -> str: ...
```

The source gives `touch`, `mkdir`, `ls`, `rm` and `rmdir`, and it names `cd` without a signature. The constructor option, the default argument of `ls` and the method `pwd` are mine.

**Part 1:** Create and list.

- `touch(path)` makes an empty file if the file is not there. The directory above it must exist.
- `mkdir(path)` makes a directory. By default it also makes every missing directory on the way.
- `ls(path)` returns the names directly inside a directory in lexicographic order. For a file, it returns a list that holds only the name of that file.

**Part 2:** Remove.

- `rm(path)` removes a file and returns `True`. It never removes a directory, and it returns `False` when it removed nothing.
- `rmdir(path)` removes an empty directory and returns `True`. It never removes `/` or a directory that has entries, and it returns `False` when it removed nothing.

**Part 3:** Add a current directory.

- `cd(path)` changes the current directory. A new object starts at `/`.
- Every method now also accepts a relative path, which begins at the current directory. `.` is the same directory, and `..` is the directory above.
- `pwd()` returns the absolute path of the current directory.

A call that fails changes nothing. `rm` and `rmdir` report a missing path with `False`. The other methods raise these errors:

| Situation | Error |
|---|---|
| The path is empty or is not a string (also in `rm` and `rmdir`) | `ValueError` |
| A name on the path is missing | `FileNotFoundError` |
| The path goes through a file, or `cd` gets a file | `NotADirectoryError` |
| `touch` gets a directory, including `/` | `IsADirectoryError` |
| `mkdir` gets the path of a file | `FileExistsError` |

## Examples

**Example 1 (from the source, Part 1):** The object first receives `mkdir("/workspace/src")`, `touch("/workspace/src/app.py")` and `touch("/workspace/README.md")`.

| Call | Result |
|---|---|
| `ls("/")` | `["workspace"]` |
| `ls("/workspace")` | `["README.md", "src"]` |
| `ls("/workspace/src")` | `["app.py"]` |
| `ls("/workspace/src/app.py")` | `["app.py"]` |

**Example 2 (from the source, Part 2):** The calls continue on the same object.

| Call | Result |
|---|---|
| `rm("/workspace/src/app.py")` | `True` |
| `ls("/workspace/src")` | `[]` |
| `rmdir("/workspace/src")` | `True` |
| `ls("/workspace")` | `["README.md"]` |
| `rmdir("/workspace")` | `False`, because `README.md` is inside |
| `rm("/workspace")` | `False`, because it is a directory |
| `rm("/workspace/README.md")` | `True` |
| `rmdir("/workspace")` | `True` |

**Example 3 (mine, Part 3):** The calls run in order on a new object.

| Call | Result |
|---|---|
| `mkdir("a/b")` | `None` |
| `cd("a")` | `None` |
| `touch("../top")` | `None` |
| `ls("..")` | `["a", "top"]` |
| `cd("no")` | `FileNotFoundError` |
| `cd("../top")` | `NotADirectoryError` |
| `pwd()` | `"/a"` |
| `cd("b")` | `None` |
| `rmdir(".")` | `False`, because it is the current directory |
| `cd("../../..")` | `None` |
| `pwd()` | `"/"` |

**Example 4 (mine, errors):** The object holds the file `/f` and the directory `/d`.

| Call | Result |
|---|---|
| `touch("/")` | `IsADirectoryError` |
| `touch("/no/x")` | `FileNotFoundError` |
| `mkdir("/f")` | `FileExistsError` |
| `mkdir("/f/x")` | `NotADirectoryError` |
| `ls("//d/")` | `[]`, the same as `ls("/d")` |
| `rm("/no")` | `False` |

## Constraints

These rules come from the source:

- Paths in Parts 1 and 2 are absolute and start with `/`.
- Repeated and trailing slashes do not matter, so `/a//b/` means `/a/b`.
- A file and a directory in the same place cannot share a name.
- `touch("/")` is invalid, because the root is a directory.

The source gives no size limits. These are mine:

- A path may hold up to $10^5$ characters, and it may be tens of thousands of levels deep.
- The file system may hold up to $10^5$ entries.
- Everything runs on one thread.

## Variants

1. **Non-recursive `mkdir` (from the source):** A Sep 2026 report and an Oct 2026 phone screen used this rule. `mkdir` makes only the last directory, and everything before it must exist. In this entry, `InMemoryUnixFileSystem(mkdir_parents=False)` selects it. A missing directory on the way raises `FileNotFoundError`, and an existing target raises `FileExistsError`.
2. **Command lines (from the source):** The input is raw command text, such as `mkdir /tmp`. The code must parse each line and run it on the same file system. The source tells the candidate to ask about the current directory, relative paths, splitting rules and invalid commands. In this entry the class is `CommandShell(file_system=None)`, with `execute(line) -> str` and `run(lines) -> list[str]`. It keeps its file system in the attribute `file_system`, and it makes a new one when none is given. All of its output rules are mine:

   | Line | Output |
   |---|---|
   | `ls [path]` | the names, one per line. With no path it lists the current directory. |
   | `pwd` | the current path |
   | `cat path` | the text of the file |
   | `touch path`, `mkdir path`, `rm path`, `rmdir path`, `cd [path]`, `write path text` | `""` after success. `cd` with no path goes to `/`. |
   | a blank line | `""` |
   | an unknown command | `NAME: command not found` |
   | too few or too many arguments | `NAME: wrong number of arguments` |
   | a quote that is never closed | `syntax error` |
   | `rm` or `rmdir` removed nothing | `NAME: cannot remove` |
   | an error from the file system | `NAME: ` and then `no such file or directory`, `not a directory`, `is a directory`, `already exists` or `invalid path` |

3. **Read and write (named by the source):** The source summary mentions reading and writing files, but it gives no signatures. In this entry, `write_file(path, content)` replaces the text and makes a missing file, and `read_file(path)` returns the text.
4. **Project mode (from the source):** A Sep 2026 phone screen used a CoderPad project with supplied tests. Part 1 was `mkdir`, `touch` and `ls`. Part 2 was `rm` and `rmdir`, and an execution function was also required. Its form is not described, so `CommandShell.execute` stands in for it here. One candidate finished only these two parts, because reading the tests and debugging took much of the time.
5. **Five parts (from the source):** A Sep 2026 phone screen had five parts. One candidate finished four and never saw the fifth. The content of the fifth part is unknown.
6. **Many validation rules (from the source):** Another candidate read the path rules too quickly. The missed rules covered a missing directory or a file on the way, non-recursive `mkdir`, and `ls` on a file. Part 1 then took most of the hour, and only minutes were left for Part 2.

## Follow-ups

The first two come from the source. The others are mine.

1. Add `cd` and relative paths after Parts 1 and 2 work. How do you avoid rewriting the earlier methods?
2. The interviewer stops you in the middle of the code and asks what a function does and why it is there. What do you say?
3. How would you add `mv` for a file or a whole directory?
4. How would you add `rm -r`? What happens when the current directory is inside the removed part?
5. One directory has a million entries and `ls` is called often. What would you change?
6. Several threads use the object at the same time. What must be protected?

## Assumptions

- **Missing path in `ls`:** `ls` raises `FileNotFoundError`. An empty list would look like an empty directory.
- **Existing directory in `mkdir`:** The recursive form does nothing, and this includes `/`. The non-recursive form raises `FileExistsError`.
- **Existing file in `touch`:** The call does nothing, and the text of the file stays.
- **Relative paths before Part 3:** The current directory of a new object is `/`, so a relative path begins there. The class does not reject it.
- **`..` at the root:** The root is its own parent, so `/..` is `/`.
- **Dots need a real directory:** `.` and `..` can only follow a directory that exists. So `/no/..` raises `FileNotFoundError`, and `/f/..` and `/f/.` raise `NotADirectoryError` when `/f` is a file. A trailing slash after a file is accepted, because the source removes it. The rule about dots has one exception. In a recursive `mkdir`, a `.` may follow a directory that the same call makes, so `mkdir("/new/./x")` makes `/new` and `/new/x`.
- **`..` in a recursive `mkdir`:** `mkdir("/new/../x")` raises `FileNotFoundError` when `/new` is missing. Some real versions of `mkdir -p` would make `/new` first.
- **Names with dots:** Only the exact components `.` and `..` are special. `...` and `.hidden` are ordinary names.
- **Removing the current directory:** `rmdir` returns `False`. A directory above the current one has an entry, so `rmdir` returns `False` for it too.
- **`rmdir` with a dot:** `rmdir("/d/.")` means `/d`, and it can remove it. A real shell refuses that spelling.
- **First problem wins:** The error is for the first problem from the start of the path.
- **Order:** Names are sorted by Unicode code point, so `"B"` comes before `"a"`, and `"a10"` comes before `"a2"`.
- **Names:** Names are case-sensitive and may hold any character except `/`. Spaces are kept.
- **Content type:** `write_file` raises `TypeError` when the content is not a string.
- **Command text:** Spaces split a line, and quotes keep a name with spaces together. Options such as `-p`, wildcards, pipes and redirection are not supported. Command names are case-sensitive.
