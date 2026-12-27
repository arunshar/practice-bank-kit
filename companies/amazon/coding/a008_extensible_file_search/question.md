# a008: Extensible recursive file search

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding | **Reported month:** Aug 2026 and Sep 2026 | **Mentions:** 4

**Source:** a reported Amazon interview (Aug 2026, Sep 2026). The full question page was available. It describes several versions of one question, and it gives no input and output examples except two response strings.

## Problem

Design and write a small search library over folders and documents. The caller passes a start folder and a filter. The library returns every file in the start folder, or anywhere below it, that satisfies the filter.

The first filter keeps files that are larger than a given size. The interviewer then adds filters for the document type or the end of the file name. After that, one search must combine conditions with AND, for example size and type. Adding a new kind of filter should need no change to the search itself.

You also explain how you would test the library, and you trace your code by hand on a small example.

The base problem uses folders held in memory:

- `Document(name, size, doc_type)` is one document.
- `Folder(name, documents, subfolders)` holds documents and other folders.
- `FileInfo(path, name, size, doc_type)` is what a filter sees and what a search returns.
- `FileFilter` has one method, `matches(file)`, which returns true or false.
- `SizeAbove(limit)`, `HasSuffix(suffix)`, `DocumentTypeIs(doc_type)` and `AllOf(filter1, filter2, ...)` are filters.
- `search_library(root, file_filter)` returns a list of `FileInfo`.

In the reported document library, each folder holds either documents or subfolders. This bank lets a folder hold both, which covers that case as well.

These names are mine, because the source leaves the interface to the candidate.

## Examples

The source gives only these two responses, and they belong to the exact-name version (Variant 2).

| Situation | Response | Meaning |
|---|---|---|
| The start folder is null, or the location is not a folder | `当前搜索的位置不是文件夹` | The location being searched is not a folder. |
| The folder is empty, holds no files, or has no file with that name at any level | `没找到文件：` followed by the requested file name | The file was not found. |

For example, a failed search for `a.txt` gives `没找到文件：a.txt`.

The examples below are mine. They use this library, with sizes in brackets.

```text
library/
  readme.txt   [40, type text]
  reports/
    q1.pdf     [500, type pdf]
    q2.pdf     [100, type pdf]
    drafts/
      q3.pdf     [101, type pdf]
      notes.txt  [900, type text]
  empty/
```

| Filter | Paths returned |
|---|---|
| `SizeAbove(100)` | `reports/q1.pdf`, `reports/drafts/q3.pdf`, `reports/drafts/notes.txt` |
| `AllOf(SizeAbove(100), DocumentTypeIs("pdf"))` | `reports/q1.pdf`, `reports/drafts/q3.pdf` |
| `HasSuffix(".txt")` | `readme.txt`, `reports/drafts/notes.txt` |
| `SizeAbove(900)` | none |

## Constraints

- The source gives no limits on the number of files, the depth or the name length.
- My tests use a library that is 3,000 folders deep.
- Sizes are whole numbers of bytes and are at least 0.

## Variants

1. **Name search:** The caller passes a string, and the search returns every file whose name contains it. The next step adds a minimum size, and a file must meet both conditions. The filters are `NameContains(text)` and `MinSize(minimum)`, and the function is `find_by_name_part(start, text, min_size)` on real directories.
2. **Exact name with fixed responses:** The caller passes a directory and a full file name. The search returns every file with exactly that name, or one of the two response strings under Examples. The filter is `NameEquals(name)`, and the function is `find_exact(start, name)`. The source says that these strings do not apply to the other versions.
3. **Real file system:** The search runs on Unix-like directories, where symbolic links exist. The function is `search_files(start, file_filter, follow_links, unique_files, on_error)`.

## Follow-ups

1. How do you handle symbolic links and cycles?
2. How do you recognize a file system object that you have already visited? Is its path alone enough?
3. How would you test the library?
4. Trace your code on a small example.
5. How should the search handle missing permissions, renames during the search, and entries that vanish? The source raises this as a point to settle, not as a quoted interviewer question.

## Assumptions

- **Size limits:** `SizeAbove(100)` is strict, so a file of exactly 100 bytes fails. `MinSize(100)` is inclusive, so the same file passes. The source says "above" for one and "minimum" for the other, so I keep two filters.
- **Zero sizes:** An empty file has size 0. It passes `MinSize(0)` and fails `SizeAbove(0)`.
- **Names:** Name filters look at the file name only, never at the rest of the path. Contains, equals and ends-with are three separate filters, and all three respect letter case.
- **Document type:** In the library, the type is a field of the document. On disk, it is the part of the name after the last dot, in lower case. The names `gz` and `.gz` have no type. `DocumentTypeIs` ignores letter case.
- **AND with no children:** `AllOf()` accepts every file. Children are checked from left to right, and checking stops at the first rejection.
- **Bad filter values:** A negative size, a size that is not an integer, or an empty text for contains, ends-with or type raises `ValueError`. So does a type that starts with a dot. An empty exact name is allowed, and no file has it. Something that is not a `FileFilter` raises `TypeError`.
- **Results:** Only files are returned, never folders. No match gives an empty list, except in Variant 2.
- **Order:** The files directly in a folder come first, and then each subfolder is searched completely before the next one. The library uses its list order. On disk, both groups are in name order.
- **Paths:** Library paths start below the root, as in `reports/q1.pdf`. Disk paths start with the start directory as the caller wrote it.
- **Repeated folders:** Each physical folder is searched once, even when the hierarchy reaches it several ways. Its files are reported under the first path in the order above.
- **Links:** By default, links inside the hierarchy are skipped, both to files and to folders. With `follow_links=True` they are followed, and a linked file has the name of the link and the size of its target. The start itself may be a link to a directory in both modes.
- **File aliases:** Several paths to one physical file are all reported by default. With `unique_files=True`, only the first matching path is reported.
- **Invalid start:** `search_files` and `find_by_name_part` raise `NotADirectoryError` for `None`, a file or a missing path. `search_library` raises `ValueError` when the root is not a `Folder`.
- **Errors below the start:** An entry that cannot be read is skipped, and `on_error(path, error)` is called when the caller supplies it. If the start directory itself cannot be read, the error is raised.
- **Special files:** Pipes, sockets and devices are not files for this search.
- **Success in Variant 2:** The source does not say what a successful search returns. I return the list of all matching paths.
