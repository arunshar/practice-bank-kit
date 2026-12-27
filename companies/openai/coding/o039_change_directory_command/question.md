# o039: Implement a cd command

**Metadata:** kind coding | topic listed tags: string processing, stack, parsing | difficulty medium | roles SWE | level not stated | round not stated | reported month not shown | mentions 1 (single report)

**Source:** a reported OpenAI interview (month not shown). Only a two-line summary was visible, and its end was cut off. The summary gives the three stages below. It gives no signature, no examples and no rule for symbolic links beyond the name of that stage. The details here follow the usual form of the problem, and Assumptions marks each choice.

## Problem

Write `cd(cwd, destination, home=None, links=None)`. It returns what `pwd` would print after a shell in directory `cwd` runs `cd destination`. The prompt grows in three parts.

**Part 1, relative paths:** The destination starts from `cwd`.

1. The component `.` means the directory you are already in.
2. The component `..` means the parent directory. The parent of the root is the root.
3. Several slashes in a row mean the same as one slash, and a slash at the end has no effect.
4. Any other text between slashes is a directory name. For example, `...` and `..a` are names.

**Part 2, absolute paths and home:** A destination that starts with `/` ignores `cwd`. The destination `~`, or one that starts with `~/`, begins at the directory `home`.

**Part 3, symbolic links:** Some directories are links to other places. The mapping `links` takes the absolute path of each link to its target text. Return the real directory, so that the result contains no links. A `..` right after a link goes to the parent of the real directory. Links that lead back to themselves are an error.

The result starts with `/` and has no slash at the end. The one exception is the root, which is written `/`.

## Examples

The source shows no examples. All of these are mine, and `home` is `/home/u` in each one.

| `cwd` | `destination` | Result | Reason |
|---|---|---|---|
| `/a/b` | `c` | `/a/b/c` | A plain relative step |
| `/a/b` | `../c/./d` | `/a/c/d` | One parent step, and `.` does nothing |
| `/a` | `b//c///` | `/a/b/c` | Extra slashes do not count |
| `/a` | `../../../b` | `/b` | The parent of the root is the root |
| `/a/b` | `../..` | `/` | The root keeps its slash |
| `/a` | `.../..b/c.` | `/a/.../..b/c.` | These are ordinary names |
| `/a/b` | `/etc//ssh/../x/` | `/etc/x` | An absolute path ignores `cwd` |
| `/a` | `~` | `/home/u` | Home |
| `/a` | `~/docs/..` | `/home/u` | A path from home |
| `/a` | `~bob` | `/a/~bob` | `~` is special only alone or before `/` |
| `/a` | `b/~` | `/a/b/~` | `~` is special only at the start |
| `/a/b` | (empty) | `/a/b` | Nothing changes |

For part 3, let `links` be `{"/a/link": "/x/y", "/a/rel": "../b/c", "/x/y/deep": "/z"}`.

| `cwd` | `destination` | Result | Reason |
|---|---|---|---|
| `/a` | `link/d` | `/x/y/d` | The link has an absolute target |
| `/a` | `rel/d` | `/b/c/d` | A relative target starts from `/a`, which holds the link |
| `/a` | `link/deep/e` | `/z/e` | The first link leads to a second link |
| `/a` | `link/..` | `/x` | The parent of `/x/y` |

With `{"/p": "/q", "/q": "/p"}`, the call from `/` with `p` raises `ValueError`.

## Constraints

The source states no limits. I use these:

- The total length of the input texts is at most 200,000 characters.
- `cwd` and `home` are absolute. They may hold extra slashes, `.` and `..`.
- Only the text is used. The function does not read a disk.

## Variants

The source shows no variants, and these are mine.

1. **Clean the text before the links:** Some versions of this problem use a simpler rule for part 3. First clean the path as in parts 1 and 2. Then replace the longest link location that covers the start of the path, clean the result, and repeat until no link applies. Write `cd_text_first(cwd, destination, home=None, links=None)`. With the links above, `link/..` from `/a` now gives `/a`.
2. **A run of commands:** Write `run_cd_commands(cwd, home, arguments, links=None)`. It applies the arguments in order and returns the last directory. The argument `-` returns to the directory before the latest command. For example, `cwd` `/a`, `home` `/home/u` and arguments `["~/x", "..", "-"]` give `/home/u/x`.

## Follow-ups

The source shows no follow-ups, and these are mine.

1. **Less memory:** Some paths contain long runs of names that later `..` components remove. Write `cd_low_memory(cwd, destination, home=None)`. It gives the same answer as parts 1 and 2 and never stores a name that is missing from the answer.
2. **Long chains and true loops:** A fixed limit on links also rejects a long chain that does end. Write `cd_any_chain(cwd, destination, home=None, links=None)`, which raises an error only for a true loop.
3. **Real file system:** Explain what a real `cd` must check that this function does not.
4. **Many calls:** One very deep directory receives a long stream of short `cd` commands. Explain how to avoid work on the whole path for each command.

## Assumptions

1. **Signature:** The source shows only the name `cd()`. I pass every input as an argument, and bad input raises `ValueError`.
2. **What `pwd` prints:** By default a shell keeps the link name, so `cd link` followed by `pwd` prints the path with `link` in it. The stage about symbolic links has little to do under that rule. I therefore return the real directory, as `cd -P` does. Ask the interviewer about this choice.
3. **Empty destination:** It leaves the directory unchanged. In a shell, `cd` with no argument goes home, but that case is `~` here.
4. **Untidy or bad directories:** `cwd` and `home` are cleaned under the same rules. A value that does not start with `/` raises `ValueError`, even when the destination does not need it.
5. **Tilde:** It is special only as `~` or as a leading `~/`. The text `~bob` is an ordinary name, and other users' homes are out of scope. Using `~` when `home` is `None` raises `ValueError`. A `~` inside a link target is an ordinary name.
6. **Names:** Any text between slashes that is not empty, `.` or `..` is a name. Upper and lower case differ. Only the ASCII characters `/`, `.` and `~` are special.
7. **Leading `//`:** It means the same as `/`.
8. **Missing directories:** The function does not check that a directory exists.
9. **Links:** A target that starts with `/` is absolute, and any other target starts from the directory that holds the link. Links inside `cwd` and `home` are followed too. A link applies only to a whole component, so a link at `/a` does not affect `/ab`.
10. **Link limit:** Following exactly 40 links in one call is allowed, and the 41st raises `ValueError`. This also stops loops. `cd_text_first` counts each replacement in the same way. A loop that the path never reaches is not an error.
11. **Bad links:** Each location must be a clean absolute path other than `/`, and each target must be non-empty. Anything else raises `ValueError`.
12. **Dash:** It is special only in `run_cd_commands`, and only as the whole argument. The argument `./-` reaches a directory named `-`. A dash as the first command raises `ValueError`. Every command updates the previous directory, even one that does not move.
