# g035: File search object-oriented design over a collection of files

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE new grad | level new grad | round 3 of a four-round phone loop (behavioral plus coding) | reported Apr to Jun 2026 | mentions 1

**Source:** a reported Google interview (Sep 2026), describing a loop held between April and June 2026. The other coding rounds in that loop were g031, a modified island count (see g002) and g028.

## Problem

You are given a collection of files that is organized as a directory tree. Each file has a name and a size in bytes. A directory has a name and a list of children, and each child is a file or another directory.

Design a small object-oriented library that finds the files matching some search criteria. The interviewer asks you to implement two or three of its methods during the round. The report tags the problem as object-oriented design with filters, so the grading focuses on how the filters are modeled and combined.

The library should support at least these criteria:

1. The file size compared with a threshold (greater than, at least, less than, at most, equal to).
2. The file extension, matched without regard to letter case.
3. The file name, matched by substring or by a shell-style pattern such as `*.py`.

Criteria combine with AND, OR and NOT. The search walks the whole tree by default and returns the path of every matching file.

## Example (constructed for this bank)

The report gives no concrete data, so this bank uses the following tree. Sizes are in bytes.

```
root/
  a.txt        100
  b.log       5000
  notes.TXT   2500
  src/
    main.py   1200
    util.py    300
    README      50
    deep/
      big.txt 9000
      .bashrc   10
  empty/
```

| Query | Result (DFS pre-order) |
|---|---|
| size > 2000 | root/b.log, root/notes.TXT, root/src/deep/big.txt |
| extension txt | root/a.txt, root/notes.TXT, root/src/deep/big.txt |
| extension txt AND size > 2000 | root/notes.TXT, root/src/deep/big.txt |
| extension py OR size < 60 | root/src/main.py, root/src/util.py, root/src/README, root/src/deep/.bashrc |
| NOT extension txt AND size >= 1200 | root/b.log, root/src/main.py |
| any file, non-recursive | root/a.txt, root/b.log, root/notes.TXT |
| name matches `*.py` | root/src/main.py, root/src/util.py |
| two largest files | (9000, root/src/deep/big.txt), (5000, root/b.log) |

## Variants

1. **Filter spec:** The criteria arrive as data, such as a nested dictionary with `all`, `any` and `not` keys. Build the filter tree from that spec.
2. **Depth limit:** Search only the top level, or only down to a given depth.
3. **Top k:** Return the k largest files that match the filter.
4. **Repeated queries:** The tree is fixed and the system answers many queries on extension and size range. Build an index so each query is faster than a full walk.
5. **Directories in results:** Let directories match a name filter as well as files.

## Follow-ups

1. How do you add a new criterion, such as last-modified time or owner, without changing the searcher?
2. The tree is a real file system with millions of files. What changes?
3. The file system has symbolic links that can form cycles. How do you avoid looping forever?
4. How do you return results in a stream so the caller sees the first match early?
5. How do you speed up an AND filter where one child is cheap and another is expensive?
6. How would you test this library?

## Assumptions

- The tree lives in memory as `File` objects. Real disk access is a follow-up.
- The extension is the text after the last dot, lowercased. A name that only starts with a dot, such as `.bashrc`, has no extension. `archive.tar.gz` has extension `gz`.
- Sizes are non-negative integers. A negative size is rejected when the file is created.
- Results are file paths joined with `/`, starting from the root name, in DFS pre-order with children in insertion order.
- Directories never match unless the caller asks for them with `include_dirs`.
- An empty AND matches every file. An empty OR is rejected as a build error.
- Depth 1 means the direct children of the search root, and `recursive=False` equals depth 1. A depth below 1 is rejected.
- For top k, ties on size break by path in ascending order.
- Index range queries treat both ends as inclusive.
