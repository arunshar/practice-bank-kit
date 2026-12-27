# c013: File system that stores equal contents once

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Reported:** Sep 2026 | **Mentions:** 1 | **Difficulty:** not stated

**Source:** a reported Citadel interview (Sep 2026). A page with requirements, one example and notes was available. It described the starter code but did not show it.

## Problem

You receive a partly written Python class `FileSystem`. It keeps everything in memory. Complete two methods.

- `writefile(path, data)` saves `data` under `path`.
- `readfile(path)` returns the data saved under `path`.

Many paths may hold the same contents. The class must keep only one physical copy of each distinct content, and all paths with that content read from it.

The starter code fixes how the state is laid out.

- One dictionary maps a path to its data. It holds only the physical copies.
- One dictionary maps a sharing path to the original path that owns the copy.
- One global index maps a file size to a list of `(hash_value, original_path)` entries, with one entry for each physical copy.
- A mock hash function is supplied. In the practice file it is the constructor argument `hash_fn`, which takes the data and returns an integer.

A write uses the size index and the hash to look for existing equal content. If it finds some, it records only the link from the new path to the original path. Otherwise it saves the data and adds an index entry. A read of a sharing path goes to the original path first, and a read of any other path is direct.

The practice file adds two methods, so that tests can see the sharing. `original_path(path)` returns the path that owns the copy, and `stored_copies()` returns the number of physical copies.

The coding and the design talk filled the technical time. The round then went straight to the candidate's own questions, with no behavioral part.

## Examples

**Example 1 (from the source):** two paths share one copy. The source gives the paths, the contents and the single copy. The call format is mine.

```text
writefile("/a/b/c.txt", "hello")
writefile("/a/b/e.txt", "hello")
readfile("/a/b/c.txt")       -> "hello"
readfile("/a/b/e.txt")       -> "hello"
original_path("/a/b/e.txt")  -> "/a/b/c.txt"
stored_copies()              -> 1
```

**Example 2 (mine):** equal sizes do not mean equal contents.

```text
writefile("/1", "abc")
writefile("/2", "abd")
readfile("/2")               -> "abd"
stored_copies()              -> 2
```

**Example 3 (mine):** empty files share a copy too.

```text
writefile("/e1", "")
writefile("/e2", "")
readfile("/e2")              -> ""
stored_copies()              -> 1
```

## Constraints

- The source gives no limits on the number of files or on their size.
- Everything runs in memory and on one thread.
- The mock hash may return the same value for different contents. The source does not say what should happen then, so ask.

## Variants

The source shows no variants.

## Follow-ups

1. **Fewer hash calls (from the source):** Hashing a large file is expensive, and the first version hashes on every write. Avoid the hash when it cannot matter. A write whose size was never seen before should need no hash call. The practice file calls this class `HashSavingFileSystem`, and it has the same methods as `FileSystem`.
2. **Deletion (from the source):** Explain how to delete a path when other paths may share its contents. The first path written may be the one that is deleted. The storage must be freed when no path needs it. The practice file calls this class `DeletableFileSystem`. It has `writefile`, `readfile`, `stored_copies`, `deletefile(path)` and `paths_sharing(path)`, which returns the number of live paths that use the same copy.
3. **Collisions (from the source notes):** What happens when two different contents of the same size have the same hash?
4. **Overwriting (from the source notes):** What should a second write to the same path do? What breaks if that path owns a copy that others share?
5. **Large files (mine):** Files are now many gigabytes and live on disk. What changes?
6. **Threads (mine):** Several threads write, read and delete at the same time. What must be protected?

## Assumptions

The source leaves these points open, so each choice below is mine.

- **Data:** The data is a Python string, and its size is the number of characters. Equal strings have equal sizes, so this measure is safe for the index. Data of any other type raises `ValueError`.
- **Paths:** A path is an opaque, non-empty, case-sensitive string. A write with an empty path or a path that is not a string raises `ValueError`. The code does not clean up paths, and it does not model directories, so `/a/b` and `/a/b/` are different files.
- **Hash collisions:** Two contents are equal only when the characters are equal. A matching hash is confirmed by comparing the contents. The source treats a matching mock hash as enough, and the two rules agree whenever no collision happens.
- **Same hash, different size:** These contents are different.
- **Original path:** The first path written with a content owns the copy. That path returns itself from `original_path`.
- **Second write to a path:** `FileSystem` and `HashSavingFileSystem` are write-once. They raise `FileExistsError` and change nothing, even when the data is the same. `DeletableFileSystem` replaces the contents, and other paths keep reading their old data.
- **Same data written again:** In `DeletableFileSystem` this changes nothing and makes no hash call.
- **Missing path:** A read, a delete, `original_path` or `paths_sharing` raises `FileNotFoundError` for a path that does not exist.
- **Hash calls:** For a write to a new path, `HashSavingFileSystem` and `DeletableFileSystem` make no hash call when no copy stored at that moment has the same size. Otherwise they hash the new data, and they hash a stored copy at most once in its lifetime. A size whose copies were all freed counts as unseen.
- **Rejected writes:** A write that raises `ValueError` or `FileExistsError` makes no hash call.
- **Failing hash:** If `hash_fn` raises inside `DeletableFileSystem`, the error passes through and every file keeps its contents.
