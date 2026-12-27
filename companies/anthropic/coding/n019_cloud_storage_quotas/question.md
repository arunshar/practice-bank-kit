# n019: Four-level file storage with user quotas and compression

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE, MLE | **Level:** not stated | **Round:** online assessment on CodeSignal, 90 minutes, four levels | **Reported:** May 2026 (last asked 28 May 2026) | **Mentions:** 2 | **Difficulty:** medium

**Source:** a reported Anthropic interview (May 2026). A page with the rules of every command was available. It shows no worked examples, no numeric limits and no follow-up questions. The method names, the examples and the follow-ups below are ours.

## Problem

You build a cloud storage service that lives in memory. It stores files under path-like names such as `/a/b/c`. Only the size of a file is stored, and not its content.

Your program receives a list of commands. Each command is a list of strings that starts with the operation name. Sizes and capacities are decimal integers written as strings. You return one result string for each command, in the same order. The strings `"true"` and `"false"` stand for booleans, and `""` stands for a failure or a missing value.

The assessment has four levels. A level opens after the level before it passes, and your code carries over from level to level.

**Level 1:** Files.
- `ADD_FILE name size` stores a new file. It returns `"true"`, or `"false"` when a file with that name exists.
- `COPY_FILE nameFrom nameTo` stores a copy of the first file under the second name. It returns `"true"`. It returns `"false"` when the source is missing, when the source is a directory, or when the destination exists.
- `GET_FILE_SIZE name` returns the size, or `""` when the file is missing.

**Level 2:** Search.
- `FIND_FILE prefix suffix` finds the files whose names start with `prefix` and end with `suffix`. It returns text such as `n1(s1), n2(s2)`. Larger files come first, and equal sizes go by name, ascending. The parentheses hold no spaces, and a comma and one space separate the entries. The result is `""` when nothing matches. The hidden tests compare the exact string.

**Level 3:** Users and quotas.
- `ADD_USER userId capacity` creates a user with a storage limit. It returns `"true"`, or `"false"` when the id exists.
- `ADD_FILE_BY userId name size` stores a file that belongs to the user. It returns the capacity that the user has left. It returns `""` when the user is missing, the name is in use, or the file would push the user's usage above the capacity.
- `UPDATE_CAPACITY userId capacity` sets a new limit. When the user's files no longer fit, it deletes them at once, one at a time, until they do. The largest file goes first, and equal sizes go by name, ascending. It returns the number of deleted files, or `""` when the user is unknown.
- Files from `ADD_FILE` belong to `admin`, whose capacity is unlimited.
- `COPY_FILE` gives the copy to the owner of the source file.

**Level 4:** Compression.
- `COMPRESS_FILE userId name` renames the file to `name.COMPRESSED` and halves its size with integer division. It returns the capacity that the user has left. It returns `""` when the file is missing, when the user does not own it, or when its name already ends in `.COMPRESSED`.
- `DECOMPRESS_FILE userId name` removes the ending and doubles the size. It returns the capacity that the user has left. It returns `""` when the full size would exceed the user's capacity, when a file with the shorter name exists, or when the user does not own the file.
- A copy of a compressed file keeps the ending `.COMPRESSED`.
- `UPDATE_CAPACITY` compares files by the size that they have at that moment.

In code, write `run_commands(commands)`. It creates a new `CloudStorage` and returns the list of result strings. The methods of `CloudStorage` have the command names in lower case. They take and return Python values: `True` and `False`, an integer, the text of `find_file`, or `None` for a failure.

## Examples

The source gives no examples. All of these are ours, and they follow the choices in Assumptions. Each example starts with a new storage.

**Example 1:** Level 1.

| Command | Result |
|---|---|
| `ADD_FILE /docs/a.txt 30` | `"true"` |
| `ADD_FILE /docs/a.txt 8` | `"false"` |
| `COPY_FILE /docs/a.txt /docs/b.txt` | `"true"` |
| `COPY_FILE /docs /all` | `"false"` |
| `COPY_FILE /docs/none /docs/c.txt` | `"false"` |
| `COPY_FILE /docs/a.txt /docs/b.txt` | `"false"` |
| `GET_FILE_SIZE /docs/b.txt` | `"30"` |
| `GET_FILE_SIZE /docs` | `""` |

**Example 2:** Level 2.

| Command | Result |
|---|---|
| `ADD_FILE /docs/b.txt 30` | `"true"` |
| `ADD_FILE /docs/a.txt 30` | `"true"` |
| `ADD_FILE /docs/big.txt 100` | `"true"` |
| `ADD_FILE /docs/pic.png 50` | `"true"` |
| `FIND_FILE /docs/ .txt` | `"/docs/big.txt(100), /docs/a.txt(30), /docs/b.txt(30)"` |
| `FIND_FILE /img .png` | `""` |

**Example 3:** Level 3. In the row marked with a star, the suffix is the empty string.

| Command | Result | Reason |
|---|---|---|
| `ADD_USER ana 100` | `"true"` | |
| `ADD_USER ana 500` | `"false"` | |
| `ADD_FILE_BY ana /x 40` | `"60"` | |
| `ADD_FILE_BY ana /y 62` | `""` | Only 60 are left. |
| `ADD_FILE_BY bo /y 2` | `""` | The user is missing. |
| `ADD_FILE_BY ana /x 2` | `""` | The name is in use. |
| `COPY_FILE /x /y` | `"true"` | The copy belongs to `ana`, so 80 are used. |
| `COPY_FILE /x /z` | `"false"` | 40 is more than the 20 left. |
| `ADD_FILE_BY ana /w 20` | `"0"` | It fits exactly. |
| `ADD_FILE /z 1000` | `"true"` | It belongs to `admin`. |
| `UPDATE_CAPACITY ana 60` | `"1"` | `/x` goes first, and then 60 are used. |
| `FIND_FILE /` * | `"/z(1000), /y(40), /w(20)"` | |
| `UPDATE_CAPACITY ana 200` | `"0"` | |
| `ADD_FILE_BY ana /v 0` | `"140"` | |
| `UPDATE_CAPACITY bo 5` | `""` | |

**Example 4:** Level 4. The star has the same meaning.

| Command | Result | Reason |
|---|---|---|
| `ADD_USER ana 100` | `"true"` | |
| `ADD_USER bo 100` | `"true"` | |
| `ADD_FILE_BY ana /x 80` | `"20"` | |
| `COMPRESS_FILE bo /x` | `""` | `bo` does not own it. |
| `COMPRESS_FILE ana /x` | `"60"` | |
| `GET_FILE_SIZE /x` | `""` | The name changed. |
| `GET_FILE_SIZE /x.COMPRESSED` | `"40"` | |
| `COMPRESS_FILE ana /x.COMPRESSED` | `""` | It is already compressed. |
| `COPY_FILE /x.COMPRESSED /y.COMPRESSED` | `"true"` | 80 are used. |
| `DECOMPRESS_FILE ana /x.COMPRESSED` | `""` | It needs 40 more, and 20 are left. |
| `UPDATE_CAPACITY ana 120` | `"0"` | |
| `ADD_FILE /x 2` | `"true"` | |
| `DECOMPRESS_FILE ana /x.COMPRESSED` | `""` | The name `/x` is in use. |
| `DECOMPRESS_FILE bo /y.COMPRESSED` | `""` | `bo` does not own it. |
| `DECOMPRESS_FILE ana /y.COMPRESSED` | `"0"` | |
| `FIND_FILE /` * | `"/y(80), /x.COMPRESSED(40), /x(2)"` | |

## Constraints

- The source states no numeric limits on sizes, names, users or commands.
- The hidden tests use only even sizes, so halving and doubling are exact there.
- The standard library is enough.
- The source says that this assessment needs clearly more typing than the in-memory database one, and that speed of implementation seems to be the bar.
- Sizes and capacities are integers of at least 0. This limit is ours.

## Variants

**Variant 1, a real directory tree:** The source describes the wider question family as a path-based file system that can create, read, write, list and delete along paths such as `/a/b/c`. As preparation it suggests a file system with `mkdir`, `touch`, `read`, `write`, `ls`, a recursive `rm` and `mv` in under 45 minutes. It also suggests a path helper that handles `/`, a trailing slash and dot segments. The source gives only these names, so the exact rules below are ours. Write the function `parse_path` and the class `PathFileSystem`.
- `parse_path(path)` returns the list of names along an absolute path. It skips empty parts and `.`, and `..` removes the name before it.
- `mkdir(path)` makes one directory, and `touch(path)` makes an empty file. The directory above must exist and the path must be free.
- `write(path, text)` replaces the text of a file, and it creates the file when the directory above exists. `read(path)` returns the text, or `None` when the path is not a file.
- `ls(path)` returns the sorted names in a directory. For a file it returns a list with the file's own name, and for a missing path `None`.
- `rm(path)` removes a file, or a directory with everything in it.
- `mv(source, target)` moves an entry to exactly the path `target`, which must be free. A directory cannot move into itself.
- `mkdir`, `touch`, `write`, `rm` and `mv` return `True`, or `False` when they refuse and change nothing.

**Example 5:** Variant 1. This example is ours.

| Call | Result |
|---|---|
| `mkdir("/a")` | `True` |
| `mkdir("/a")` | `False` |
| `mkdir("/x/y")` | `False` |
| `mkdir("/a/b")` | `True` |
| `write("/a/b/f", "hi")` | `True` |
| `read("/a/b/f")` | `"hi"` |
| `read("/a/b")` | `None` |
| `touch("/a/e")` | `True` |
| `ls("/a")` | `["b", "e"]` |
| `ls("/a/e")` | `["e"]` |
| `ls("/nope")` | `None` |
| `mv("/a/b", "/c")` | `True` |
| `read("/c/f")` | `"hi"` |
| `mv("/c", "/c/d")` | `False` |
| `rm("/c")` | `True` |
| `read("/c/f")` | `None` |
| `ls("/")` | `["a"]` |

**Variant 2, a supplied helper with bugs:** In another version, one level is an extension related to language models, and candidates must point out bugs in a helper that comes with the task. The question page puts this at level 3. The summary puts the extension at the final level and the unreliable helpers at level 3. The source gives no code and no further detail. The helper below is our own practice piece, and it is not the reported one. It should return the names to delete under the `UPDATE_CAPACITY` rule. Find every bug, show a failing input for each one, and write a correct `plan_evictions(sizes, capacity)`.

```python
def evict_to_fit(sizes, capacity):
    used = sum(sizes.values())
    gone = []
    for name, size in sorted(sizes.items(), key=lambda kv: (kv[1], kv[0]), reverse=True):
        if used < capacity:
            break
        del sizes[name]
        gone.append(name)
    return gone
```

**Variant 3, a hidden prompt:** Since the middle of 2026 the invitation often shows one generic text about a toy app simulation that needs only the standard library. The real problem is chosen when the test starts, and one such prompt turned out to be this cloud storage task. Prepare all families of the assessment and do not rely on the title. `COPY_FILE` can also appear under another name.

## Follow-ups

The source lists no follow-ups, because levels 2 to 4 play that role. These questions are ours.
1. What changes if `FIND_FILE` is called far more often than files change?
2. What changes if `UPDATE_CAPACITY` is called often and deletes only a few files of a user with very many files?
3. How would you make decompression exact for odd sizes?
4. How would you let a user copy a file that somebody else owns?
5. What changes if many threads or many servers call the storage at once?
6. How would you check a helper that a language model wrote or that came with the task?
7. How would you divide the 90 minutes?

## Assumptions

Points 1 to 14 are about the four levels, and points 15 to 18 are about Variant 1.

1. **Names:** Names are unique across all users. No command replaces an existing file.
2. **Directories:** A directory is only a part of a longer name. It is never stored, so `GET_FILE_SIZE /docs` returns `""` and `COPY_FILE /docs ...` returns `"false"`. The names `/a` and `/a/b` may both be files.
3. **Search text:** Prefix and suffix are compared as plain text, so the prefix `/a` also matches `/ab`. The two may overlap, and an empty string matches every name. The files of all users are searched.
4. **Name order:** Names compare by character code, so capital letters come before small ones. Only names are compared, and not the finished entries.
5. **Exact fit:** Usage equal to the capacity is allowed for uploads, copies, decompression and `UPDATE_CAPACITY`. A file of size 0 fits even when nothing is left.
6. **Copies and capacity:** The source does not say what happens when a copy exceeds the owner's capacity. We return `"false"` and change nothing.
7. **Copy onto itself:** `COPY_FILE a a` returns `"false"`, because the destination exists.
8. **Administrator:** The id `admin` is reserved, so `ADD_USER admin ...` returns `"false"`. The user commands of levels 3 and 4 return `""` for `admin` and change nothing, because no number can express its remaining capacity.
9. **Compressed state:** A file counts as compressed exactly when its name ends in `.COMPRESSED`, however it got that name. The ending is case-sensitive.
10. **Copies of compressed files:** We read the source rule as a promise that the destination also ends in `.COMPRESSED`. A copy is stored under exactly the given name. If a test breaks the promise, the copy is an ordinary file with the smaller size.
11. **Taken compressed name:** The source does not cover a compression when `name.COMPRESSED` exists. We return `""`.
12. **Decompression:** A name without the ending returns `""`. So does the bare name `.COMPRESSED`, because nothing would remain of it.
13. **Odd sizes:** The halved size rounds down, and decompression doubles that number. A size of 9 becomes 4 and then 8.
14. **Bad input:** An unknown command, a wrong number of arguments, an empty name or id, and a number that is not made of the ten ASCII digits raise `ValueError`. The number `007` is read as 7. The class methods reject negative numbers, `bool` values and values of the wrong type in the same way.
15. **Paths:** A path that does not start with `/` raises `ValueError`. A `..` at the root stays at the root. Dot segments are resolved from the text alone, without a check that the skipped directory exists.
16. **Root:** The root always exists and cannot be created, written, moved or removed.
17. **Trailing slash:** It has no effect, even after the name of a file.
18. **Moves:** `mv` never places the source inside an existing directory by itself. Moving a path onto itself returns `False`, because the target exists.
