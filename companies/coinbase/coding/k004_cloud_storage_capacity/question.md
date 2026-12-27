# k004: Cloud storage with user capacity and file compression

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** candidate with a master's degree | **Round:** online assessment on CodeSignal, 90 minutes (the report files it under the technical phone screen) | **Reported:** Dec 2025 (interview between Oct and Dec 2025), also in a May 2026 trend guide | **Mentions:** 6, in one guide row shared with the in-memory database (k012) | **Difficulty:** not tagged, described as not hard but a lot of code

**Source:** a reported Coinbase interview (Dec 2025). A short problem statement was available. It names four methods and gives one list of calls without results. It does not show how a file is added, what the methods return, or what happens in most edge cases. The two methods that were written for this bank, listed below, fill that gap.

## Problem

Write an in-memory `CloudStorage` class that manages users, their files and a storage limit for each user. Only the size of a file is stored, and not its content. No two files in the whole system share a name.

**Reported methods:**
- `add_user(user_id, capacity)` creates a user whose files may take up at most `capacity` in total. It returns `True`, or `False` when the id is in use.
- `update_capacity(user_id, new_capacity)` replaces the user's limit. When the user's files no longer fit, it deletes them one at a time, from the largest to the smallest, until the rest fit. It returns the number of deleted files, or `None` when the user is unknown.
- `compress_file(user_id, file_name)` renames the file to `file_name.compressed` and halves its size. It returns the capacity that the user has left, or `None` when the call is refused.
- `decompress_file(user_id, file_name)` takes a name that ends in `.compressed`, removes that ending and doubles the size. It returns the capacity that the user has left, or `None` when the call is refused.

**Methods that were written for this bank:**
- `add_file_by(user_id, file_name, size)` stores a new file for the user. It returns the capacity left, or `None` when the user is unknown, the name is in use, or the file does not fit.
- `get_file_size(file_name)` returns the current size, or `None` when the file is missing.

Every method checks that the user and the file exist, and that the file belongs to that user. A refused call changes nothing. The source gives no return values, so all of them were chosen for this bank.

## Examples

The calls of Example 1 come from the source, which shows no results. The results, and all of Examples 2 to 4, were written for this bank. Each example starts with a new storage.

**Example 1:** The calls from the source. No call adds `photo.png`, so both file calls are refused.

| Call | Result |
|---|---|
| `add_user("user1", 1000)` | `True` |
| `add_user("user2", 500)` | `True` |
| `compress_file("user1", "photo.png")` | `None` |
| `update_capacity("user1", 400)` | `0` |
| `decompress_file("user1", "photo.png.compressed")` | `None` |

**Example 2:** The same calls, with a file of size 600 added first and a few calls at the end.

| Call | Result | Reason |
|---|---|---|
| `add_user("user1", 1000)` | `True` | |
| `add_user("user2", 500)` | `True` | |
| `add_file_by("user1", "photo.png", 600)` | `400` | |
| `compress_file("user1", "photo.png")` | `700` | The file now takes up 300. |
| `get_file_size("photo.png")` | `None` | The name changed. |
| `get_file_size("photo.png.compressed")` | `300` | |
| `update_capacity("user1", 400)` | `0` | 300 still fits. |
| `decompress_file("user1", "photo.png.compressed")` | `None` | 600 is more than 400. |
| `update_capacity("user1", 600)` | `0` | |
| `decompress_file("user1", "photo.png.compressed")` | `0` | It fits exactly. |
| `get_file_size("photo.png")` | `600` | |

**Example 3:** The order of deletion.

| Call | Result | Reason |
|---|---|---|
| `add_user("ana", 100)` | `True` | |
| `add_file_by("ana", "c", 20)` | `80` | |
| `add_file_by("ana", "b", 20)` | `60` | |
| `add_file_by("ana", "d", 30)` | `30` | |
| `compress_file("ana", "d")` | `45` | `d.compressed` has size 15. |
| `update_capacity("ana", 55)` | `0` | 55 are used, which fits exactly. |
| `update_capacity("ana", 54)` | `1` | `b` and `c` tie at 20, and `b` goes first. |
| `get_file_size("b")` | `None` | |
| `get_file_size("c")` | `20` | |
| `get_file_size("d.compressed")` | `15` | |
| `update_capacity("ana", 0)` | `2` | |

**Example 4:** Existence and ownership.

| Call | Result | Reason |
|---|---|---|
| `add_user("ana", 100)` | `True` | |
| `add_user("ana", 500)` | `False` | The id is in use. |
| `add_user("bo", 100)` | `True` | |
| `add_file_by("ana", "x", 60)` | `40` | |
| `add_file_by("ana", "y", 41)` | `None` | It does not fit. |
| `add_file_by("cy", "y", 1)` | `None` | The user is unknown. |
| `add_file_by("bo", "x", 1)` | `None` | The name is in use. |
| `compress_file("bo", "x")` | `None` | `bo` does not own it. |
| `compress_file("ana", "x")` | `70` | |
| `compress_file("ana", "x.compressed")` | `None` | It is already compressed. |
| `add_file_by("bo", "x", 5)` | `95` | The name `x` is free again. |
| `decompress_file("bo", "x.compressed")` | `None` | `bo` does not own it. |
| `decompress_file("ana", "x.compressed")` | `None` | The name `x` is in use. |
| `decompress_file("bo", "x")` | `None` | It is not compressed. |
| `get_file_size("x")` | `5` | |
| `get_file_size("x.compressed")` | `30` | |
| `update_capacity("cy", 5)` | `None` | The user is unknown. |

## Constraints

- There are up to 1000 users.
- Each user has up to 2000 files.
- One file is at most 100 MB. The code does not enforce this limit.
- Sizes and capacities are integers of at least 0, in one common unit. This rule was written for this bank.
- The source asks for attention to performance and to robust handling of bad calls.

## Variants

**Variant 1, capacity changes:** The candidate's own version added `update_capacity` right after `add_user`. The base class covers it.

**Variant 2, compression:** Another version asked for `compress_file` and `decompress_file`. The base class covers it too. The candidate suspected that the version depends on the chosen programming language.

**Variant 3, the wider task:** The candidate calls this the known cloud storage task. The trend guide says that the assessment has four levels, but it does not list them for this problem. The methods below come from the closest known version, which is n019 in the anthropic bank, so the real levels may differ. Write a class `LeveledCloudStorage` that keeps every base method and adds these:
- `add_file(file_name, size)` stores a new file for an administrator without a limit, whose id is `"admin"`. It returns `True`, or `False` when the name is in use.
- `copy_file(name_from, name_to)` stores a copy that belongs to the owner of the source file and uses that owner's space. It returns `True`. It returns `False` when the source is missing, the new name is in use, or the copy does not fit.
- `find_file(prefix, suffix)` returns the files whose names start with `prefix` and end with `suffix`, as strings such as `"a.txt(30)"`. Larger files come first, and equal sizes go by name, ascending.

**Example 5:** Variant 3. This example was written for this bank.

| Call | Result | Reason |
|---|---|---|
| `add_file("/docs/a.txt", 30)` | `True` | |
| `add_file("/docs/a.txt", 8)` | `False` | |
| `copy_file("/docs/a.txt", "/docs/b.txt")` | `True` | |
| `copy_file("/docs/none", "/docs/c.txt")` | `False` | |
| `add_user("ana", 100)` | `True` | |
| `add_file_by("ana", "/docs/x.txt", 40)` | `60` | |
| `copy_file("/docs/x.txt", "/docs/y.txt")` | `True` | The copy belongs to `ana`. |
| `copy_file("/docs/x.txt", "/docs/z.txt")` | `False` | 40 is more than the 20 left. |
| `compress_file("ana", "/docs/y.txt")` | `40` | |
| `find_file("/docs/", ".txt")` | `["/docs/x.txt(40)", "/docs/a.txt(30)", "/docs/b.txt(30)"]` | |
| `find_file("/img", ".txt")` | `[]` | |

**Related entry:** The guide's shared row also has the keywords scan, backup and TTL (time to live). They fit the in-memory database, which is k012.

## Follow-ups

The source reports no follow-ups. These questions were written for this bank.
1. What changes if `update_capacity` is called often and deletes only a few files each time?
2. How would you make decompression exact for odd sizes?
3. What changes if two users may each have a file named `photo.png`?
4. Should a decompression that does not fit delete other files instead of being refused?
5. What changes if many threads or many servers call the storage at once?
6. How would you divide the 90 minutes?

## Assumptions

1. **Names:** Names are unique across all users, and no call replaces an existing file. The source only says that users and files must exist and match.
2. **Tie in the deletion order:** Files of equal size go by name, ascending. Names compare by character code, so capital letters come before small ones.
3. **When deletion stops:** It stops as soon as the rest fit. Used space equal to the capacity fits.
4. **Size used for the order:** It is the current size, so a compressed file counts with its halved size.
5. **Exact fit:** An upload or a decompression that uses exactly the space left is accepted. A file of size 0 fits even when nothing is left, and a capacity cut never deletes it.
6. **Odd sizes:** The halved size rounds down, and decompression doubles that number. A size of 9 becomes 4 and then 8.
7. **Decompression over the limit:** The call is refused and nothing changes. The source does not cover this case.
8. **Taken names:** A compression is refused when `file_name.compressed` exists. A decompression is refused when the shorter name exists.
9. **Compressed state:** A file counts as compressed exactly when its name ends in `.compressed`, however it got that name. The ending is case-sensitive. Such a file cannot be compressed again.
10. **The ending itself:** Decompression removes one ending only. A file named just `.compressed` cannot be decompressed, because no name would remain.
11. **Repeated user:** `add_user` with an existing id returns `False` and keeps the old capacity.
12. **Bad arguments:** An empty or non-string id or name, a negative number, a `bool` and a non-integer number raise `ValueError`. The search text of `find_file` may be empty, but it must be a string. Such a call changes nothing.
13. **Administrator in Variant 3:** The id is reserved there, so `add_user("admin", ...)` returns `False`. The other base methods that take a user id return `None` for it. In the base class, `"admin"` is an ordinary id.
14. **Search in Variant 3:** Prefix and suffix are plain text and may overlap. An empty string matches every name, and the files of all users are searched.
