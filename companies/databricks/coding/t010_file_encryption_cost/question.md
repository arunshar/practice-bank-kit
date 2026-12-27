# t010: Count and cheaply encrypt the files in a directory tree

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE, MLE | **Level:** untagged | **Round:** phone screen and onsite coding (55 minutes) | **Reported:** Sep 2026 | **Mentions:** 5

**Source:** a reported Databricks interview (Sep 2026). The full problem page was available.

## Problem

You receive a file system as a tree of objects. There are two kinds of node.

- A `DirectoryNode` has a list named `children`. Each child is a file or another directory, in any mix.
- A `FileNode` has a boolean named `is_encrypted`.

**Part 1:** Write `count_files(root)`. It returns the pair `(encrypted_count, unencrypted_count)` over every file in the directory, including the files in nested directories.

**Part 2:** Now every unencrypted file must become encrypted. The system offers two calls, and `T_req` and `T_file` are given constants.

| Call | Effect | Cost |
|---|---|---|
| `encrypt_file(file)` | It encrypts one file. | `T_req + T_file` |
| `encrypt_directory(directory)` | It encrypts every unencrypted file at any depth below the directory. | `T_req + N * T_file` |

`N` is the number of all files at any depth below the directory. Files that are already encrypted count too, because the call still has to process them. Write `min_encryption_time(root, t_req, t_file)`, which returns the smallest total cost that leaves no file unencrypted.

One candidate finished Part 1 and then ran out of time on Part 2. Leave most of the round for Part 2.

## Examples

Examples 1 to 4 come from the source. Examples 5 and 6 are mine.

**Example 1 (Part 1):**

```text
root/
  a.txt        encrypted
  b.txt        unencrypted
  sub/
    c.txt      unencrypted
    d.txt      encrypted

count_files(root) = (2, 2)
```

**Example 2 (Part 2):** `T_req = 10`, `T_file = 1`, and the root holds three unencrypted files. Three file calls cost `3 * 11 = 33`. One directory call costs `10 + 3 = 13`. The answer is `13`.

**Example 3 (Part 2):** `T_req = 10`, `T_file = 1`, and the root holds two encrypted files and one unencrypted file. One file call costs `11`, and the directory call costs `13`. The answer is `11`.

**Example 4 (Part 2):** `T_req = 5` and `T_file = 1`.

```text
root/
  busy_dir/    p, q, r, s, t    all five unencrypted
  clean_dir/   e1 to e10        all ten encrypted
               x                unencrypted
```

One call on the root costs `5 + 16 = 21`. A call on `busy_dir` costs `10`, and a file call on `x` costs `6`. The answer is `16`.

**Example 5 (Part 2):** `T_req = 10`, `T_file = 1`, and the root holds only encrypted files, or nothing at all. No call is needed, so the answer is `0`.

**Example 6 (Part 2):** `T_req = 5`, `T_file = 1`, and the root holds two unencrypted and five encrypted files. Two file calls cost `12`, and the directory call also costs `12`. The answer is `12`.

## Constraints

- The source states no size limits. I chose the limits below.
- The tree can hold about $10^5$ nodes, and directories can be nested tens of thousands of levels deep.
- `T_req` and `T_file` are finite numbers that are at least 0.
- The calls are priced only. Your functions must not change any `is_encrypted` flag.

## Variants

1. **Return the calls (suggested by the source's short summary):** Write `min_encryption_plan(root, t_req, t_file)`. It returns `(cost, calls)`, where `calls` lists the nodes to call from left to right in the tree.
2. **Path strings (from the source):** The input is a list of `(path, is_encrypted)` pairs, one per file.
   - `count_encrypted_in_directory(files, directory)` takes a directory string and returns only the number of encrypted files below it.
   - `min_encryption_time_from_paths(files, t_req, t_file)` returns the smallest cost to encrypt every listed file.
3. **A different N (the source calls the wording ambiguous):** Suppose a directory call charges `T_file` only for the unencrypted files below it. Write `min_encryption_time_skipping_encrypted(root, t_req, t_file)`.

## Follow-ups

The source reports no follow-up questions. These are my own practice questions.

1. What happens when the tree is nested deeper than the language's recursion limit?
2. How do you handle repeated count queries on many directories of one path list?
3. How do you keep the minimum cost current when single files change their state?
4. How does the problem change if calls run in parallel and you want the shortest elapsed time?
5. What could go wrong when you run the plan on a real, changing file system?

## Assumptions

1. **Meaning of N:** `N` counts all files below the directory. The source says the original wording is ambiguous, and it names this reading as the intended one. Variant 3 covers the other reading. Ask the interviewer.
2. **Return value:** The base problem returns only the cost. Variant 1 also returns the calls.
3. **Nothing to encrypt:** The cost is 0 and the list of calls is empty, because no call is made.
4. **Tie rule for the calls:** A directory call wins when it costs the same as the best choice without it. The highest such directory wins, even when it holds one file. The source gives no tie rule.
5. **Root:** The root may itself be called. The functions also accept a single `FileNode` as the root.
6. **Tree shape:** Each node object appears once. A repeated node or a cycle raises `ValueError`, and an object of another type raises `TypeError`.
7. **Costs:** A negative, infinite or NaN cost raises `ValueError`. A cost of 0 is allowed. With float costs, the sums carry normal rounding errors, so the tie rule is exact only for exact numbers such as integers.
8. **Path format:** Every file path starts with `/`. An empty part, a `.` part, a `..` part or a trailing `/` on a file raises `ValueError`. So does a repeated path, or a path that is both a file and a directory, in the cost function.
9. **Directory string:** `/` means the whole file system, and one trailing `/` is allowed elsewhere. A directory with no listed files gives 0. The directory `/a` does not contain `/ab/x`.
10. **Directories in the path form:** Every directory that a path implies can be called, including `/`.
