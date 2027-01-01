# o039: Implement a cd command

**Metadata:** kind coding | topic listed tags: string processing, parsing | difficulty medium | roles SWE | level not stated | round onsite coding | reported month Dec 2025 (last asked) | mentions 1 (single report)

**Source:** a reported OpenAI interview (Dec 2025). The full page gives the signatures, the rules and the examples of parts 1 to 3, and the topics of part 4. Assumptions marks the choices that the source does not settle.

## Problem

Write `cd`, which returns what `pwd` would print after a shell in `current_dir` runs `cd destination`. The prompt grows in four parts, and the signature grows with it.

**Part 1, relative paths:** `cd(current_dir, destination)`. The directory `current_dir` is absolute and already tidy, and `destination` is relative.

1. The component `.` means the directory you are already in.
2. The component `..` means the parent directory. The parent of the root is the root.
3. Several slashes in a row mean the same as one slash, and a slash at the end has no effect.
4. Any other text between slashes is a directory name. For example, `...` and `..a` are names.

**Part 2, absolute paths and home:** `cd(current_dir, destination, home_dir)`.

1. A destination that starts with `/` ignores `current_dir`.
2. The destination `~`, or one that starts with `~/`, begins at the directory `home_dir`.
3. A `~` at the start with any other character after it, such as `~bob`, means another user's home. It is out of scope and raises `ValueError`.
4. A `~` anywhere else is an ordinary character, so `a/~b` names a directory `~b`.

**Part 3, symbolic links:** `cd(current_dir, destination, home_dir, symlinks)`. Some directories are links to other places. The mapping `symlinks` takes the absolute path of each link to its target text.

1. Return the real directory, so that the result contains no links.
2. A `..` right after a link goes to the parent of the real directory.
3. A target may be relative, and it may lead to another link.
4. A link applies only to a whole name. A link at `/home/alice/latest` does not touch `/home/alice/latest-backup`.
5. Links that lead back to themselves raise `ValueError`.

**Part 4, discussion without code:** How does a real shell run `cd`?

1. Why is `cd` built into the shell and not a separate program?
2. Which steps does the shell take from the typed line to the new directory?
3. How does Linux turn a path into a directory on disk?

In every part, the result starts with `/` and has no slash at the end. The one exception is the root, which is written `/`.

## Examples

**From the source, part 1:**

| `current_dir` | `destination` | Result |
|---|---|---|
| `/usr/local` | `bin` | `/usr/local/bin` |
| `/usr/local` | `../bin` | `/usr/bin` |
| `/usr/local` | `../A/B/` | `/usr/A/B` |
| `/usr/local` | `./A/` | `/usr/local/A` |
| `/usr/local` | `../A/B/../` | `/usr/A` |
| `/usr/local` | `../../..` | `/` |
| `/` | `..` | `/` |
| `/a/b/c` | `../../x/./y//` | `/a/x/y` |

**From the source, part 2:** `home_dir` is `/home/alice`.

| `current_dir` | `destination` | Result |
|---|---|---|
| `/usr/local` | `/etc/nginx` | `/etc/nginx` |
| `/usr/local` | `~` | `/home/alice` |
| `/usr/local` | `~/projects` | `/home/alice/projects` |
| `/tmp` | `../docs` | `/docs` |

**From the source, part 3:** `current_dir` and `home_dir` are both `/home/alice`, and `symlinks` is `{"/home/alice/latest": "/mnt/releases/2026-03-01"}`.

| `destination` | Result |
|---|---|
| `latest/logs/../config` | `/mnt/releases/2026-03-01/config` |
| `latest/../config` | `/mnt/releases/config` |

**Mine, without links:** `home_dir` is `/home/u`.

| `current_dir` | `destination` | Result | Reason |
|---|---|---|---|
| `/a` | `.../..b/c.` | `/a/.../..b/c.` | These are ordinary names |
| `/a/b` | `/etc//ssh/../x/` | `/etc/x` | An absolute path ignores `current_dir` |
| `/a` | `~/docs/..` | `/home/u` | A path from home |
| `/a` | `~bob` | `ValueError` | Another user's home |
| `/a` | `./~bob` | `/a/~bob` | `~` is special only at the start |
| `/a/b` | (empty) | `/a/b` | Nothing changes |

**Mine, with links:** `symlinks` is `{"/a/link": "/x/y", "/a/rel": "../b/c", "/x/y/deep": "/z"}`.

| `current_dir` | `destination` | Result | Reason |
|---|---|---|---|
| `/a` | `link/d` | `/x/y/d` | The link has an absolute target |
| `/a` | `rel/d` | `/b/c/d` | A relative target starts from `/a`, which holds the link |
| `/a` | `link/deep/e` | `/z/e` | The first link leads to a second link |
| `/a` | `link/..` | `/x` | The parent of `/x/y` |

With `{"/p": "/q", "/q": "/p"}`, the call from `/` with `p` raises `ValueError`.

## Constraints

The source states no limits on size. I use these:

- The total length of `current_dir`, `destination` and `home_dir` is at most 200,000 characters.
- Only the text is used. The function does not read a disk.

## Variants

The source describes no variants. These four are the bank's own practice variants. The first one uses the stricter loop check that the source suggests.

1. **Meet each link once:** Write `cd_each_link_once(current_dir, destination, home_dir=None, symlinks=None)`. It raises `ValueError` as soon as any link is met a second time in one call, even when no loop exists.
2. **A hop limit:** Write `cd_hop_limit(current_dir, destination, home_dir=None, symlinks=None)`. Following exactly 40 links in one call is allowed, and the 41st raises `ValueError`, even when the links would end.
3. **Clean the text before the links:** First clean the path as in parts 1 and 2. Then replace the longest link location that covers the start of the path, clean the result, and repeat until no link applies. Write `cd_text_first(current_dir, destination, home_dir=None, symlinks=None)`. Each replacement counts toward the limit of 40. With my links above, `link/..` from `/a` now gives `/a`.
4. **A run of commands:** Write `run_cd_commands(current_dir, home_dir, arguments, symlinks=None)`. It applies the arguments in order and returns the last directory. The argument `-` returns to the directory before the latest command. For example, `current_dir` `/a`, `home_dir` `/home/u` and arguments `["~/x", "..", "-"]` give `/home/u/x`.

## Follow-ups

The source lists the first three. The others are mine.

1. **Logical against physical paths:** What is the difference between `cd -L` and `cd -P`, and when does `pwd` print something different after each one?
2. **Going back:** How does a shell keep `PWD` and `OLDPWD`, and how does it support `cd -`?
3. **Where the operating system starts:** Which part of the work is only text, and how can the real directory change fail with `ENOENT`, `EACCES` or `ENOTDIR`?
4. **Less memory:** Some paths contain long runs of names that later `..` components remove. Write `cd_low_memory(current_dir, destination, home_dir=None)`. It gives the same answer as parts 1 and 2 and never stores a name that is missing from the answer.
5. **Many calls:** One very deep directory receives a long stream of short `cd` commands. Explain how to avoid work on the whole path for each command.

## Assumptions

1. **Optional arguments:** `home_dir` and `symlinks` default to `None`, so one function serves all three parts. Using `~` when `home_dir` is `None` raises `ValueError`.
2. **Another user's home:** The source rejects `~bob` and advises you to confirm this with the interviewer. Every destination that starts with `~` must be `~` or start with `~/`. The destination `./~bob` reaches a directory with that name.
3. **Empty destination:** It leaves the directory unchanged. In a shell, `cd` with no argument goes home, but that case is `~` here.
4. **Untidy or bad directories:** The source promises a tidy `current_dir`. I also accept extra slashes, `.` and `..` in `current_dir` and `home_dir`, and I clean them under the same rules. A value that does not start with `/` raises `ValueError`, even when the destination does not need it.
5. **Names:** Any text between slashes that is not empty, `.` or `..` is a name. Upper and lower case differ. Only the ASCII characters `/`, `.` and `~` are special. A `~` inside a link target is an ordinary name.
6. **Leading `//`:** It means the same as `/`.
7. **Missing directories:** The function does not check that a directory exists.
8. **Relative targets:** A target that starts with `/` is absolute, and any other target starts from the directory that holds the link. The source says that targets can be relative, but its sample code starts every target from the root. Linux follows the rule used here.
9. **Links in the other arguments:** Links inside `current_dir`, `home_dir` and link targets are followed too. The sample code of the source does not look for links inside `current_dir`, so ask about this case. The sample also cleans each target as text before it continues, which gives another result only when a `..` in the target comes after a second link.
10. **Loops:** Only a true loop is an error for `cd`. A path may meet one link twice without a loop, and a chain of links may have any length. A loop that the path never reaches is not an error.
11. **Bad links:** Each location must be a clean absolute path other than `/`, and each target must be non-empty. Anything else raises `ValueError`.
12. **Dash:** It is special only in `run_cd_commands`, and only as the whole argument. The argument `./-` reaches a directory named `-`. A dash as the first command raises `ValueError`. Every command updates the previous directory, even one that does not move.
