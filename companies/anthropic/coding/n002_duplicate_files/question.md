# n002: Find groups of duplicate files in a directory tree

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE, MLE, Infra Eng | **Level:** not stated | **Round:** phone screen and onsite coding, 55 minutes, coding question 2 | **Reported:** Sep 2026 | **Mentions:** 20 | **Difficulty:** medium

**Source:** a reported Anthropic interview (Sep 2026). A full page with requirements, follow-ups and notes was available. It shows no input and output example.

## Problem

You get the path of a directory. Look at every file below it, at any depth, and find the files that hold exactly the same bytes.

Write `find_duplicate_files(root_path: str) -> list[list[str]]`.

- Each inner list is one group. It holds the paths of all files that share one content.
- A group has at least two paths. A file without a duplicate does not appear in the result.
- The input is a directory and not a list of files, so the code must search the tree itself. Standard library calls such as `os.walk` are allowed.
- File names do not matter. Only the bytes decide.
- Empty files all have the same content, so two or more of them form one group.
- A file or folder that cannot be read must not stop the search.
- The page asks you to decide what happens with symbolic links. The choice for this bank is in Assumptions.

You also create your own test files, because the coding environment supplies none. The page suggests a small fixture with two pairs of copies, one file without a copy, and one empty file.

## Examples

**Example 1 (the fixture idea is from the source, and the names and contents are mine):**

```text
root/a.txt          "alpha"
root/sub/a2.txt     "alpha"
root/b.txt          "bravo"
root/sub/x/b2.txt   "bravo"
root/only.txt       "charlie"
root/empty.txt      ""

find_duplicate_files("root") ->
  [["root/a.txt", "root/sub/a2.txt"],
   ["root/b.txt", "root/sub/x/b2.txt"]]
```

The names `only.txt` and `empty.txt` are missing from the result, because neither file has a duplicate.

**Example 2 (mine):** empty files form a group.

```text
root/e1  ""      root/d/e2  ""      root/f  "x"

find_duplicate_files("root") -> [["root/d/e2", "root/e1"]]
```

**Example 3 (mine):** an equal size is not enough.

```text
root/p  "abc"    root/q  "abd"

find_duplicate_files("root") -> []
```

## Constraints

- The source gives no limits on the number of files or on their size.
- The follow-ups speak of files of 1 GB, so do not load a whole file into memory.
- The base problem is short. The suggested target is under 15 minutes, with the fixture included, because the follow-ups fill most of the round.

## Variants

1. **Stub only (from the source):** Recent phone screens give only an empty `main()`. No helper walks the folders or reads the files, so you write both parts inside the time limit. The statement may be only a few lines long. You may look up library documentation, and you may copy a snippet when the interviewer can see it on the shared screen.
2. **TypeScript (from the source):** One phone screen used TypeScript and gave no test cases. The candidate had to create the files and repair problems in the coding environment. The interviewer had to prompt the candidate to leave out files without a duplicate. The source shows no signature.
3. **Listing with inline contents (possible, from a title only):** One related title may refer to a well-known form of this problem that has no real files. The input is a list of strings such as `"root/a 1.txt(abcd) 2.txt(efgh)"`. Each string holds one directory, then its files with the contents in parentheses. The practice file calls it `find_duplicates_in_listing(lines)`. The details here are mine, because only the title was visible.

The source also says that some rounds since late 2025 use a different question 2, the cache that must survive a crash. That one is n006.

## Follow-ups

1. **IO or CPU (from the source):** Does the disk or the processor limit the hashing of 1 GB files? Choose between `ThreadPoolExecutor` and `ProcessPoolExecutor`, and explain how you would benchmark the choice. The practice file calls the concurrent version `find_duplicate_files_parallel(root_path, max_workers)`.
2. **Huge files of equal size (from the source):** Every file is huge and all of them may be identical. How do you avoid wasted work, and when can you stop reading? The practice file calls this part `split_into_identical_groups(paths, chunk_size)`.
3. **Hash choice and collisions (from the source):** What do you do about two different files with the same hash? Is MD5 acceptable? Which hashes are faster?
4. **Many machines (from the source):** How do you spread the work over several machines?
5. **Real time (from the source):** How do you report duplicates as files are being written? The practice file calls the index `DuplicateIndex`.
6. **Python habits (from the source notes):** The interviewer often asks about `pathlib` against `os`, generators against lists, and context managers for file handles.

## Assumptions

The source leaves these points open, so each choice below is mine.

- **Order:** Paths inside a group are sorted as strings, and groups are sorted by their first path.
- **Form of a path:** Each path starts with `root_path` exactly as it was given, joined with `os.path.join`. A relative root gives relative paths.
- **Symbolic links:** Links to files and links to folders below the root are skipped. This avoids endless loops, and it avoids reporting a file as a copy of itself. The root itself may be a link.
- **Hard links:** Two names of one physical file are both listed, because the contents are equal.
- **Special files:** Only regular files count. Pipes, sockets and devices are skipped and never opened.
- **Unreadable files and folders:** They are left out, and this includes an empty file that cannot be opened. An optional argument `on_error` receives each `OSError`, so that the caller can see what was skipped.
- **Bad root:** `NotADirectoryError` is raised when `root_path` does not exist or is not a directory. A root that exists but cannot be listed gives an empty result and one call to `on_error`.
- **Changing files:** The tree does not change during the search. A file that disappears counts as unreadable.
- **Equality:** `find_duplicate_files` may rely on SHA-256. `split_into_identical_groups` compares the real bytes.
- **Work limits in the tests:** A file whose size no other file has must not be opened. Two large files of equal size that differ in the first bytes must not be read to the end. The source rewards this but does not demand the code for it.
- **`split_into_identical_groups`:** It takes any list of file paths, and a repeated path counts once. The sizes may differ. With two or more distinct paths, a file that cannot be read raises its `OSError`. A single path is never opened. A `chunk_size` below 1 raises `ValueError`.
- **`find_duplicate_files_parallel`:** The result equals that of the base function. A `max_workers` below 1 raises `ValueError`.
- **`DuplicateIndex`:** The caller reports each finished write and each deletion. Paths are compared as plain strings. A path that is no longer a readable regular file is dropped from the index.
- **Listing variant:** Directory names, file names and contents hold no spaces. The contents start after the first `(` and end at the last character, which must be `)`. A string without that form raises `ValueError`. A string with only a directory is valid. The full path is the directory, a `/` and the name.
