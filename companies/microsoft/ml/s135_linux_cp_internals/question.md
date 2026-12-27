# s135: Implement the Linux cp command and discuss OS and C++ internals

**Kind:** ml-fundamentals (this is computer science fundamentals, not machine learning) | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer, full time | **Level:** untagged | **Round:** onsite round 4 of 5 | **Reported month:** Sep 2026 | **Mentions:** 1 | **Difficulty:** untagged | **Reported frequency:** untagged (trend count 1, May to Nov 2026) | **Tags:** operating systems, Linux, file systems, system calls, C++

**Source:** a reported Microsoft interview (Sep 2026).

## Problem

You are in the systems round of an onsite loop. The interviewer asks how you would build the Linux `cp` command, which copies a source file to a destination file. The conversation then moves into operating system internals and low-level C++.

The prompt is mainly spoken, but you should be ready to write the core copy in C or C++. A full answer covers seven areas.

1. **Basic flow:** Read the arguments, open the two files, move the bytes, close the files and report errors.
2. **Metadata:** Decide what happens to the permission bits, the owner and the timestamps.
3. **Hard conditions during the copy:** Deal with very large files, writes that finish only in part, calls that fail with `EINTR`, a disk that fills up, and missing permissions.
4. **Same file:** Make sure that nothing is destroyed when both arguments name one file.
5. **Links and directories:** State the rules for symbolic links, for directories and for a recursive copy.
6. **System call choice:** Compare `read` with `write`, `sendfile`, `copy_file_range` and memory mapping.
7. **Crash safety:** Lower the chance that a crash leaves a damaged destination file.

## Examples

The report gives no sample runs. The cases below were written for this bank as practice data. They assume a small `mycp SOURCE DEST` tool.

| Setup | Command | Expected result |
|---|---|---|
| `a` is a 5,000,001-byte file with mode 640, and `b` is absent | `mycp a b` | Exit 0. `b` has the same bytes and mode 640. |
| `e` is empty | `mycp e e2` | Exit 0. `e2` exists and is empty. |
| `d` is a directory | `mycp a d` | Exit 0. The copy is `d/a`. |
| `h` is a hard link to `a` | `mycp a h` | Exit 1 with a "same file" message. `a` is unchanged. |
| `l` is a symbolic link to `a` | `mycp a l` | Exit 1 with a "same file" message. `a` is unchanged. |
| `nope` does not exist | `mycp nope x` | Exit 1 with a "no such file" message. `x` is not created. |
| `p` is a named pipe with no writer | `mycp p x` | Exit 1 with a "not a regular file" message. The tool does not hang, and `x` is not created. |
| One argument only | `mycp a` | Exit 2 with a usage line. |

## Constraints

- The report gives no limits on file size, language standard, time or code length.
- The target system is Linux.
- The tool must report every failure and return a nonzero exit code.
- The tool must not load a whole file into memory, because files can be larger than memory.

## Variants

The report shows no variants. The same question appears once in the trend guide, with only a title and the keywords OS, C++ and file I/O.

## Follow-ups

**Reported:**

1. The interviewer went deep into operating system and low-level C++ concepts after the `cp` answer. The report does not list the questions.
2. The interviewer asked many questions on operating systems, C++ and low-level programming that started from the candidate's resume projects.

**Likely, based on the points that the source raises:**

3. When do you call `lstat`, and when do you call `stat`?
4. How do you prove that two different paths name the same file?
5. Why should the temporary file live in the destination folder and start with tight permissions?
6. What does `fsync` guarantee, and when is it worth the cost?
7. How do `openat`, `fdopendir` and `readdir` reduce races on paths during a recursive copy?
8. What should the tool do with devices, pipes and sockets?
9. What would a production tool add for ACLs, extended attributes, sparse files, hard links, renames across file systems, and time-of-check to time-of-use races?

## Assumptions

1. **Unknown follow-ups:** The report names only the areas. The C++ and OS questions in `answer.md` are practice questions chosen for this bank.
2. **Status of the seven areas:** They come from the write-up in the source, and the candidate's own summary is shorter. Treat them as the expected coverage and not as confirmed questions.
3. **Scope of the code:** The sample copies one regular file to a file or into a directory. Recursion is explained with a sketch, because a 45 to 60 minute spoken round leaves no time for all options.
4. **Overwrite behavior:** The sample writes a temporary file and renames it over the target. GNU `cp` overwrites an existing target in place by default. The answer says so out loud, because the two choices differ for hard links, ownership and symbolic links at the target.
5. **Default metadata:** The sample copies the nine permission bits only. It treats the owner, timestamps, ACLs and extended attributes as options, in the way that `cp -p` and `cp -a` do.
6. **Symbolic links:** A plain copy follows a link at the source. A recursive copy keeps links as links, which matches GNU `cp -R`.
7. **Durability:** The sample calls `fsync` on the file and on the folder. GNU `cp` does not do this by default, so it should be an option in a general tool.
8. **Language:** The sample uses C++17 with POSIX calls. The report names C++ but no standard.
9. **Error model:** Helpers throw `std::system_error`, and `main` turns the error into a message and an exit code.
10. **Level:** The report gives no level, so the answers go as deep as an experienced engineer would be expected to go.
