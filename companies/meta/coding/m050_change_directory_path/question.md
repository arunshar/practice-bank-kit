# m050: Resolve the path after a cd command

**Metadata:** kind coding | topic stacks, queues and monotonic structures | difficulty medium | roles SWE | level not stated | round phone screen | reported Jul 2026 | mentions 1

**Source:** a reported Meta interview (Jul 2026). The candidate's own note is one line, which ties the task to LeetCode 71 and a `cd` argument. The report is from Jul 2026, and it says that the whole process ran from March to June 2026. The source adds a full statement with one example. A trend table lists the same problem by title and keywords only. The source gave no hint and no test cases.

## Problem

A shell is in the directory `cwd`, and the user runs `cd path`. Work out which directory the shell is in afterwards, and return it as a clean absolute path.

`cwd` is an absolute path, so it starts with `/`. The argument `path` follows these rules:

1. A `path` that starts with `/` is absolute, and `cwd` then plays no part.
2. Any other `path` is taken from `cwd`.
3. The component `.` means the directory you are already in.
4. The component `..` means the parent directory. The parent of the root is the root itself.
5. Several slashes in a row mean the same as one slash.
6. A name is made of letters, digits, `_`, `-` and `.`. The dots are special only when the whole component is `.` or `..`.

The answer starts with `/` and has no slash at the end. The one exception is the root, which is written `/`.

Write `resolve_cd(cwd, path)`. The function name is mine, because the source gives no signature. The source supplies the input as two lines, first `cwd` and then `path`.

## Examples

The first example comes from the source.

| `cwd` | `path` | Result |
|---|---|---|
| `/home/user/projects` | `../../docs/./api` | `/home/docs/api` |

The examples below are mine.

| `cwd` | `path` | Result | Reason |
|---|---|---|---|
| `/home/user` | `/etc/ssh` | `/etc/ssh` | An absolute argument ignores `cwd`. |
| `/a` | `../../../b` | `/b` | The extra parents stay at the root. |
| `/a/b` | `../..` | `/` | The root keeps its slash. |
| `/a` | `b//c///` | `/a/b/c` | Extra slashes and the last slash disappear. |
| `/a` | `.../..b/c.` | `/a/.../..b/c.` | None of these components is exactly `.` or `..`. |
| `/a/b` | `.` | `/a/b` | The directory does not change. |

## Constraints

- The lengths of `cwd` and `path` add up to at most $2 \times 10^5$.
- `cwd` is guaranteed to be absolute.
- The reported screen held two problems. The other one, listed first, was to merge three sorted arrays and drop duplicates. Plan for about half of the round here.

## Variants

The source shows no variants of this problem. The first one is the problem that the report names as its parent, and the second one is mine.

1. **One path only (LeetCode 71):** Write `simplify_path(path)`. It takes one absolute path and returns its clean form under the same rules. For example, `/a/./b/../c/` gives `/a/c`.
2. **A run of commands:** Write `run_cd_commands(cwd, home, arguments)`. It applies the `cd` arguments in order and returns the last directory. An argument `~`, or one that starts with `~/`, begins at `home`. The argument `-` returns to the directory before the latest command. For example, `cwd` `/a`, `home` `/home/u` and arguments `["~/x", "..", "-"]` give `/home/u/x`.

## Follow-ups

The source shows no follow-ups. These are mine.

1. **Less memory:** Some paths contain long runs of names that later `..` components remove. Write `resolve_cd_low_memory(cwd, path)`. It gives the same answer as `resolve_cd` and never stores a name that is missing from the answer.
2. **Symbolic links:** Some directories are links to other places. Write `resolve_cd_with_links(cwd, path, links)`, where `links` maps the absolute path of each link to its target text. A `..` after a link must go to the parent of the real directory. For example, with `{"/a/link": "/x/y"}`, the call from `/a` with `link/..` gives `/x`.
3. **Real file system:** Explain what a real `cd` must check that this function does not.
4. **Many calls:** One very deep `cwd` receives a long stream of short `cd` commands. Explain how to avoid work on the whole path for each command.

## Assumptions

1. **`cwd` may be untidy:** The source promises only that it is absolute. I clean it under the same rules, so `/a/../b/` counts as `/b`.
2. **Bad `cwd`:** An empty or relative `cwd` raises `ValueError`, even when `path` is absolute. The same check covers `home` and the argument of `simplify_path`.
3. **Empty `path`:** It leaves the directory unchanged. The source does not cover this case.
4. **Characters in names:** The input is trusted. Any text between slashes that is not empty, `.` or `..` is an ordinary name, and upper and lower case differ.
5. **Leading `//`:** It means the same as `/`, because of rule 5.
6. **No disk access:** The function works on text. It does not check that a directory exists.
7. **Two-line input:** `solve_two_lines(text)` reads the source's input format. A missing second line counts as an empty `path`, and lines after the second are ignored.
8. **Tilde:** It is special only in `run_cd_commands`, and only as `~` or a leading `~/`. The text `~bob` is an ordinary name.
9. **Dash:** It is special only in `run_cd_commands`, and only when it is the whole argument. The argument `./-` reaches a directory named `-`. A dash as the first command raises `ValueError`, because there is no earlier directory.
10. **Previous directory:** Every command updates it, even one that does not move, such as `.`.
11. **Links:** A target that starts with `/` is absolute, and any other target starts from the directory that holds the link. Links inside `cwd` are followed too. Following exactly 40 links is allowed, and the 41st raises `ValueError`, which also stops loops.
12. **Bad links:** Each key must be a clean absolute path other than `/`, and each target must be non-empty. Anything else raises `ValueError`.
