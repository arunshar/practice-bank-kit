# u044: Build a directory tree and find a file by name

**Metadata:** kind: coding | topic: trees, tries and linked lists | roles: SWE | level: not stated | round: technical phone screen (45 minutes, about 30 of them for coding) | reported month: Sep 2026 | mentions: 1 | difficulty: not stated

**Source:** a reported Uber interview (Sep 2026). A full problem statement, one interview report and a trend listing were available. The source gave no hint and no test cases, so none are included. The round began with the resume, the hardest project, the usual tech stack and the team's business.

## Problem

You get a list of absolute paths in Unix style, such as `/a/c/file1.txt`. Build a tree from them in which every path component (`a`, `c`, `file1.txt`) is one node. The same name may appear under different parents, but no full path appears twice.

You then get a file name `target`. Return the full absolute path of every node whose name is exactly `target`, in lexicographic order.

These rules apply:

- A node stores the name of its own component. It must not store its full path from the root.
- Recursion is not allowed. The traversal must use a stack that you manage yourself.
- A path can come before the path of its parent, and the parent may never be listed. Create missing directories while you build.
- Ignore slashes at the end of a path, and treat several slashes in a row as one.

Implement the class `DirectoryTree` with `add_path(path)` and `find(target)`, and the function `find_file_paths(paths, target)`, which does the whole task in one call.

The source also gives a text format. The first line holds `N`, the next `N` lines hold one path each, and the last line holds `target`. The output has one path per line and is empty when nothing matches. Implement `solve_text(text)` for that format.

## Examples

**Example 1 (from the source):**

```text
7
/a
/a/b
/a/c/file1.txt
/a/c/d
/e
/e/c
/e/f/file2.txt
file1.txt
```

The output is `/a/c/file1.txt`. The directory `/a/c` is not in the list, so the program creates it.

The other examples are mine.

**Example 2:** One name appears under several parents.

```text
paths  = ["/z/log.txt", "/a//b/log.txt/", "/log.txt"]
target = "log.txt"
answer = ["/a/b/log.txt", "/log.txt", "/z/log.txt"]
```

**Example 3:** The order compares whole strings. The character `-` sorts before `/`.

```text
paths  = ["/a/x", "/a-b/x"]
target = "x"
answer = ["/a-b/x", "/a/x"]
```

**Example 4:** The match must be exact, so `target = "file"` with `paths = ["/a/file1.txt"]` gives `[]`.

## Constraints

- $1 \le N \le 200{,}000$.
- All paths together have at most 500,000 components.
- Every path starts with `/`.
- `target` is one file name and contains no `/`.

## Variants

1. **Print the indented tree (from the report):** The report shows its input again as an outline. Each listed path is printed in full, two spaces deeper than the closest listed path above it. A directory that was only created on the way is not printed. Implement `DirectoryTree.outline()`, which returns the lines. For Example 1 the lines are:

   ```text
   /a
     /a/b
     /a/c/d
     /a/c/file1.txt
   /e
     /e/c
     /e/f/file2.txt
   ```

   The report's own outline has `/a/b/c`, one level below `/a/b`, where this one has `/a/c/d`. The input has no `/a/b/c`, so that line is probably a typo.

2. **Many lookups (mine):** Paths and lookups now arrive mixed together, and there are many lookups. Implement the class `NameLookup` with `add_path(path)` and `find(target)`, so that a lookup does not visit nodes that do not match.

The source page also tags the problem as close to the known exercises "Design In-Memory File System" and "Design File System".

## Follow-ups

1. How do you handle very long paths? (From the report. The candidate first used the complete path as the node, and changed the design after this question.)
2. Can you remove the recursion and manage the stack yourself? (From the report.)
3. What changes if there are millions of lookups? (Mine.)
4. How would you rename or move a directory? (Mine.)
5. What happens to the output size when the target name repeats along one deep path? (Mine.)

## Assumptions

1. **Which nodes match:** Any node with the exact name matches, even if it is a directory. The source promises that `target` is a file name, so the two readings agree on valid input.
2. **Order:** Results are sorted as whole strings by character code, so `/a-b/x` comes before `/a/x`.
3. **Outline order:** Siblings are sorted by name, and a parent comes before everything below it. The report's outline fits this order, but the report does not state a rule.
4. **Repeated path:** The source promises unique paths. If a path arrives again, or arrives as `/a/` after `/a`, it changes nothing.
5. **Root:** The path `/` adds no node. The root has no name, so no target can match it. If `/` is listed, the outline prints it as the top line.
6. **Dots:** `.` and `..` are ordinary names here, and they are not resolved.
7. **Names:** Matching is case-sensitive. Spaces belong to a name, also at the start and the end.
8. **Bad input:** A path that does not start with `/`, an empty target, or a target with `/` raises `ValueError`. Text whose count is not made of the digits 0 to 9, is zero, or does not agree with the number of lines also raises `ValueError`. One final line break is allowed.
9. **Size limits:** The code does not reject input above the stated upper limits.
