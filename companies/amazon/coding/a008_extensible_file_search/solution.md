# a008 solution: Extensible recursive file search

**Clarifying questions:**

- Is this an in-memory library of folders, or a real file system?
- Does a name search mean contains, equals or ends-with? Does letter case matter?
- Is the size limit strict or inclusive?
- Do I follow symbolic links? If one file has two paths, do you want both?
- What do I return for an invalid start folder and for no match?
- What do I do with an entry that I cannot read?

I write $V$ for the number of files and folders reached, $E$ for the number of directory entries, $P$ for the total work inside the filters, and $d$ for the largest number of entries in one folder.

**Brute force:** Write one recursive function for each request, such as `find_large_files` and `find_large_pdfs`. Each function costs $O(V + E + P)$, so speed is not the problem. With $k$ conditions there are $2^k - 1$ non-empty AND combinations, and each one would need its own copy of the traversal. Every fix for links or errors would then have to be repeated in every copy. This version also runs forever when a folder contains itself.

**Optimal approach:** Split the work into two parts that know nothing about each other.

- **Traversal:** It lists a folder, passes each file to the filter, and goes into each subfolder. It keeps a stack of folders to visit and a set of folders already visited.
- **Filter:** It is an object with one method, `matches(file)`, which reads only the facts in `FileInfo`. `AllOf` is itself a filter, and it accepts a file when all of its children accept it. This is the composite pattern, so filters can be nested.

The key insight is that a condition on files says nothing about folders. The folder `plain` can hold `report.pdf`, so the traversal enters every folder and applies the filter only to files. A new filter is then one new class, and the traversal does not change.

This is the core to write on a whiteboard for the in-memory library.

```python
def search(root, file_filter):
    found, visited, stack = [], set(), [root]
    while stack:
        folder = stack.pop()
        if id(folder) in visited:
            continue
        visited.add(id(folder))
        for doc in folder.documents:
            if file_filter.matches(doc):
                found.append(doc)
        stack.extend(reversed(folder.subfolders))
    return found
```

The full code in `solution.py` uses one private `_search` for both worlds. Each world supplies an `expand` function that lists one folder and gives each item an identity.

**Why it is optimal:** Suppose that there is no index and that some file could satisfy the filter. Take a correct algorithm and a hierarchy with no matching file. If the algorithm never looks at one of the entries, we can replace that entry with a matching file. The algorithm sees no difference and still returns nothing, which is wrong. So it must look at all $E$ entries, and the traversal cost $O(V + E)$ matches this up to a constant. Every folder except the start is reached through an entry, so $V \le E + 1$. My disk version also sorts each folder for a stable order, and that adds a logarithmic factor.

**Complexity:**

| Part | Time | Extra space |
|---|---|---|
| `search_library` | expected $O(V + E + P)$ | $O(V + E)$ besides the output |
| `search_files` | expected $O(V + E \log d + P)$ plus disk time | $O(V + E)$ besides the output |
| `SizeAbove`, `MinSize` | $O(1)$ per file | $O(1)$ |
| `NameEquals`, `HasSuffix`, `DocumentTypeIs` | linear in the text compared | $O(1)$, or a lower-case copy for the type |
| `NameContains` | part of $P$, and the worst case depends on the string search | small |

- The time is "expected" because the visited set uses hashing.
- These counts treat a path as one unit. Building a path costs its length, so a chain of $n$ nested folders copies $O(n^2)$ characters in total.
- On a real disk, the calls that list folders and read sizes usually take most of the time. The code makes one `stat` call for each entry.

**Variants:**

1. **Name search:** `find_by_name_part` builds `NameContains(text)`. If a minimum size is given, it builds `AllOf(NameContains(text), MinSize(min_size))`. The check is `min_size is not None`, so that "no minimum given" stays separate from a minimum of 0. Both accept every size, so the result is the same today.
2. **Exact name with fixed responses:** `find_exact` runs the normal search with `NameEquals`. It turns an invalid start or an empty result into the agreed string at the very end. The traversal and the filters never see these strings. The mixed return type is awkward, so I would tell the interviewer that I prefer an exception or a result object when the contract is open.
3. **Real file system:** `search_files` lists each directory with `os.scandir` and reads one `stat` record per entry. With `follow_symlinks=False` a link is neither a regular file nor a directory, so it is skipped. With `follow_symlinks=True` the record describes the target.

**Follow-ups:**

1. **Links and cycles:** The simplest safe policy is not to follow links, and it is my default. If we follow them, a link to an ancestor creates a cycle. I record each directory when I visit it, and I skip it when I meet it again. The number of directories is finite, so the search ends. This also means that each physical directory is searched once, so its files appear under one path only. If the caller wants every logical path, I would block only directories that are on the current path from the start. That also ends, but shared folders can then be searched many times, and the output can grow exponentially.
2. **Identity, and whether a path is enough:** A path alone is not enough. If `a/loop` points to `a`, then `a`, `a/loop` and `a/loop/loop` are different strings for one directory. I ran a version with a set of path strings on such a link on macOS. It visited one directory 16 or 32 times, depending on how the link target was written, before the operating system refused to resolve more links. That limit differs between systems. On POSIX systems I use the pair of device number and inode number from `stat`. The device is needed because inode numbers can repeat across file systems. A resolved path from `os.path.realpath` handles symbolic links, but two hard links to one file still have different resolved paths. The pair is reliable only as a snapshot, because the system can reuse an inode number after a deletion.
3. **Testing:** I test in three layers.
   - **Filters:** I build `FileInfo` values by hand, with no disk. I check one byte below, at and above each limit, contains against equals, and `AllOf` with zero, one and several children.
   - **Traversal:** I use a filter that accepts everything. I check an empty folder, nested folders, a very deep chain, a folder that contains itself and a folder with two parents.
   - **Disk:** I build a temporary directory with a link to an ancestor, two paths to one file, a broken link and a folder that I cannot read. I compare both link policies. Random trees are also compared with a slow and simple version.
4. **Trace:** I use the library in `question.md` with `AllOf(SizeAbove(100), DocumentTypeIs("pdf"))`.

   | Step | Folder popped | Files checked | Found so far | Stack after, top on the right |
   |---|---|---|---|---|
   | 1 | library | readme.txt fails on size | none | empty, reports |
   | 2 | reports | q1.pdf passes, q2.pdf fails because 100 is not above 100 | q1 | empty, drafts |
   | 3 | drafts | q3.pdf passes, notes.txt fails on type | q1, q3 | empty |
   | 4 | empty | none | q1, q3 | nothing |

5. **Permissions, renames and vanished entries:** I skip an entry that I cannot read and report it through `on_error`, so one bad folder does not lose the whole search. An unreadable start directory raises the error, because an empty list would look like "no match". A search over a changing disk is not a snapshot. A file that moves during the search can be missed or found twice. If the caller needs a consistent view, the search should run on a file system snapshot.

**Extra follow-ups to expect:** These are mine, not from the source.

- **OR and NOT:** Each one is a small class. The traversal stays the same.

  ```python
  class AnyOf(FileFilter):
      def __init__(self, *filters): self.filters = filters
      def matches(self, file): return any(f.matches(file) for f in self.filters)
  ```

- **Very large results:** Turn `_search` into a generator, so the caller receives matches one at a time and can stop early.
- **Many searches on the same tree:** Build an index, for example files sorted by size and grouped by type. The index must then be updated when files change.
- **Filter order:** Put cheap filters that reject many files first in `AllOf`, because it stops at the first rejection.

**Pitfalls:**

- Do not apply a file filter to folders. A name filter would then skip a folder whose name does not match, and its files would be lost.
- Mark a folder as visited when it is popped if the order matters. Marking it when it is pushed can report a file under a later path.
- Remove duplicate files only among matches. If `alias.log` and `real.txt` are one file and the filter wants `.txt`, a check before the filter could drop the only match.
- Do not use recursion for a hierarchy of unknown depth. Python's default recursion limit is 1000.
- Do not mix up the strict and the inclusive size limit. A file of exactly the limit size shows the difference.
- `HasSuffix("pdf")` also accepts `notpdf`, so include the dot in the suffix or use the type filter.
- Some file systems store accented letters in a different Unicode form from the one the user types. Agree on one form with `unicodedata.normalize` if this matters. The code here does not normalize.
- The operating system limits the length of a path. A disk hierarchy past that limit is reported through `on_error` and is not searched.

**Practice drills (from the source):**

- Take 20 minutes to write the traversal, a size filter, a name filter and AND. Then test nested folders, no match, exact against partial names, and the two fixed responses.
- Take 15 minutes to test links. In a scratch folder, make one link that points back up the tree, and give one file a second path. Run the search with and without following links, and say which aliases appear in the output.

**How to say it in the interview:**

1. "I will first settle the matching rule, the size limit, the link policy and the response for no match."
2. "I separate the traversal from the filters. A filter answers yes or no for one file, and AND is also a filter."
3. "I will write the size filter, the AND filter and the traversal first, and then add the type filter to show that the traversal does not change."
4. "The traversal uses a stack, so depth is not a problem. It enters every folder, because a file filter must not skip folders."
5. "If we follow links, I remember each directory by device and inode, because one directory can have many paths."
6. "Now I will trace a small tree, state the cost $O(V + E + P)$, and list the tests that I would write."
