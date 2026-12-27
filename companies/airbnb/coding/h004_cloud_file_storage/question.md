# h004: In-memory file storage with users, capacity and compression

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** online assessment on CodeSignal, four levels, length not shown for this question | **Reported:** Sep 2026 (last asked), also Aug 2026 | **Mentions:** 5

**Source:** a reported Airbnb interview (Sep 2026). The source describes the four levels in short bullets. It has no signatures for the base version, no examples and no size limits. The method names and return values of the base version are ours. The merge and backup version in Variants is adapted from the meta bank (m053), because it is nearly the same question.

## Problem

Write one in-memory `FileStorage` class in four levels. Nothing is read from or written to a disk. Each level adds methods to the same class, and the earlier behavior must keep working.

A file has a name, a size and a creator. A user has an id, a capacity, the files they own and the space those files use. The space left follows from the capacity and the used space. No two files share a name.

**Level 1:** Add, copy and retrieve files.
- `add_file(name, size)` stores a new file and returns `True`. It returns `False` when the name is in use.
- `copy_file(source, target)` stores a copy of `source` under the name `target` and returns `True`. It returns `False` when `source` is missing or `target` is in use.
- `get_file_size(name)` returns the size, or `None` when the file is missing.

**Level 2:** Search.
- `search(prefix, suffix)` returns the names that start with `prefix` and also end with `suffix`, in ascending order.

**Level 3:** Users and capacity.
- `add_user(user_id, capacity)` creates a user with a total storage limit and returns `True`. It returns `False` when the id is in use.
- `add_file_by(user_id, name, size)` stores a file for the user and returns the capacity left. It returns `None` when the user is missing, the name is in use, or the file does not fit.
- `update_capacity(user_id, capacity)` replaces the user's limit and returns the capacity left. It returns `None` when the user is missing or the current files would not fit.
- `get_creator(name)` returns the owner's id, and `get_remaining(user_id)` returns the capacity left. Both return `None` when there is nothing to report.
- Files from `add_file` now belong to an administrator account.
- `copy_file` must now respect ownership and capacity. The copy belongs to the creator of `source` and uses that creator's space. The copy is refused when its size is larger than the space left.

**Level 4:** Compression.
- `compress_file(name)` makes the file take up half of its original size and returns the new size. It returns `None` when the file is missing or already compressed.
- `decompress_file(name)` brings the original size back and returns it. It returns `None` when the file is missing, not compressed, or too large for the owner's space once it grows.
- Both calls change the owner's used space by the same amount as the stored size.

A refused call changes nothing.

## Examples

The source gives no examples. All examples in this file are ours, and they follow the choices in Assumptions. Each one starts with a new storage.

**Example 1:** Levels 1 and 2.

| Call | Result |
|---|---|
| `add_file("/docs/a.txt", 30)` | `True` |
| `add_file("/docs/a.txt", 5)` | `False` |
| `copy_file("/docs/a.txt", "/docs/b.txt")` | `True` |
| `copy_file("/docs/none", "/docs/c.txt")` | `False` |
| `copy_file("/docs/a.txt", "/docs/b.txt")` | `False` |
| `add_file("/docs/c.png", 7)` | `True` |
| `get_file_size("/docs/b.txt")` | `30` |
| `get_file_size("/docs")` | `None` |
| `search("/docs/", ".txt")` | `["/docs/a.txt", "/docs/b.txt"]` |
| `search("", "")` | `["/docs/a.txt", "/docs/b.txt", "/docs/c.png"]` |
| `search("/img", ".txt")` | `[]` |

**Example 2:** Levels 3 and 4.

| Call | Result | Reason |
|---|---|---|
| `add_user("ana", 100)` | `True` | |
| `add_file_by("ana", "x", 40)` | `60` | |
| `copy_file("x", "y")` | `True` | 80 of 100 are used. |
| `get_creator("y")` | `"ana"` | The copy belongs to the creator of `x`. |
| `copy_file("x", "z")` | `False` | 40 is more than the 20 left. |
| `compress_file("x")` | `20` | |
| `compress_file("x")` | `None` | It is already compressed. |
| `get_remaining("ana")` | `40` | |
| `copy_file("y", "z")` | `True` | It fits exactly, so nothing is left. |
| `decompress_file("x")` | `None` | It needs 20 more. |
| `update_capacity("ana", 99)` | `None` | 100 are used. |
| `update_capacity("ana", 120)` | `20` | |
| `decompress_file("x")` | `40` | |
| `decompress_file("x")` | `None` | It is not compressed. |
| `get_remaining("ana")` | `0` | |

## Constraints

- The source states no numeric limits on sizes, files, users or calls.
- Everything stays in memory.
- The source says that the assessment rewards clear object modeling and passing the given tests more than speed.
- Sizes and capacities are integers of at least 0. This limit is ours.

## Variants

**Variant 1, ranking with user merge and backup:** The source reports this as a second version of the same assessment. It gives most method names in camel case, and the Python names below are ours. Write it as a separate class `CloudStorage`.
- **Level 1:** `add_file(name, size)`, `get_file_size(name)` and `delete_file(name)`. Adding a name that exists fails. Reading or deleting a missing file returns an empty optional, which is `None` here. A delete returns the size of the removed file.
- **Level 2:** `get_n_largest(prefix, n)` returns the `n` largest files whose names start with `prefix`. Larger files come first, and equal sizes go by name, ascending. It returns all matches when there are fewer than `n`.
- **Level 3:** `add_user(user_id, capacity)`, `add_file_by(user_id, name, size)` and `merge_user(user_id_1, user_id_2)`. An upload returns the capacity left. The administrator has no limit and owns the files of level 1. A merge gives the files, capacity and usage of the second user to the first, and then deletes the second user. The administrator cannot take part in a merge.
- **Level 4:** `backup_user(user_id)` saves the names and sizes of the owned files and replaces the older backup. `restore_user(user_id)` first deals with the current files and then recreates the saved ones. It skips a name that another user now owns. Without a backup, a restore removes the user's current files.
- **Merges and backups:** The surviving user keeps their old backup unchanged, and the backup of the deleted user is dropped.
- **Administrator backups:** The administrator can back up and restore under the same rules.

**Example 3:** Variant 1, levels 1 and 2.

| Call | Result |
|---|---|
| `add_file("/docs/a.txt", 30)` | `True` |
| `add_file("/docs/a.txt", 5)` | `False` |
| `add_file("/docs/c.txt", 50)` | `True` |
| `add_file("/docs/b.txt", 50)` | `True` |
| `add_file("/img/z.png", 90)` | `True` |
| `get_file_size("/docs/a.txt")` | `30` |
| `get_file_size("/docs")` | `None` |
| `get_n_largest("/docs", 2)` | `["/docs/b.txt(50)", "/docs/c.txt(50)"]` |
| `get_n_largest("", 9)` | `["/img/z.png(90)", "/docs/b.txt(50)", "/docs/c.txt(50)", "/docs/a.txt(30)"]` |
| `get_n_largest("/music", 3)` | `[]` |
| `delete_file("/docs/b.txt")` | `50` |
| `delete_file("/docs/b.txt")` | `None` |

**Example 4:** Variant 1, capacity.

| Call | Result | Reason |
|---|---|---|
| `add_user("ana", 100)` | `True` | |
| `add_user("ana", 500)` | `False` | |
| `add_file_by("ana", "x", 60)` | `40` | |
| `add_file_by("ana", "y", 41)` | `None` | It does not fit. |
| `add_file_by("ana", "y", 40)` | `0` | It fits exactly. |
| `add_file_by("bo", "z", 1)` | `None` | The user is missing. |
| `add_file("x", 1)` | `False` | The name is in use. |
| `delete_file("x")` | `60` | `ana` gets 60 back. |
| `add_file_by("ana", "w", 10)` | `50` | |

**Example 5:** Variant 1, merge.

| Call | Result | Reason |
|---|---|---|
| `add_user("ana", 100)` | `True` | |
| `add_user("bo", 50)` | `True` | |
| `add_file_by("ana", "x", 70)` | `30` | |
| `add_file_by("bo", "y", 20)` | `30` | |
| `merge_user("ana", "ana")` | `None` | |
| `merge_user("ana", "bo")` | `60` | 150 in total, 90 used. |
| `delete_file("y")` | `20` | |
| `add_file_by("ana", "z", 80)` | `0` | The 20 went back to `ana`. |
| `add_file_by("bo", "q", 1)` | `None` | `bo` is gone. |

**Example 6:** Variant 1, backup and restore.

| Call | Result | Reason |
|---|---|---|
| `add_user("ana", 100)` | `True` | |
| `add_user("bo", 100)` | `True` | |
| `restore_user("ana")` | `0` | There is no backup and there are no files yet. |
| `add_file_by("ana", "x", 10)` | `90` | |
| `add_file_by("ana", "y", 20)` | `70` | |
| `backup_user("ana")` | `2` | |
| `delete_file("x")` | `10` | |
| `delete_file("y")` | `20` | |
| `add_file_by("ana", "new", 5)` | `95` | |
| `add_file_by("ana", "y", 90)` | `5` | |
| `add_file_by("bo", "x", 33)` | `67` | `bo` takes the name `x`. |
| `restore_user("ana")` | `1` | Only `y` comes back. |
| `get_file_size("x")` | `33` | The file of `bo` is untouched. |
| `get_file_size("y")` | `20` | The saved size is back. |
| `get_file_size("new")` | `None` | It was not in the backup. |
| `add_file_by("ana", "k", 0)` | `80` | |

**Variant 2, a smaller capacity deletes files:** The source leaves the effect of a capacity cut to the supplied tests. This second reading is ours. `update_capacity_evicting(user_id, capacity)` is a method of `FileStorage` that accepts any new limit for an existing user. It deletes the user's files, largest current size first and then by name, until the rest fit, and it returns the deleted names.

**Related titles:** A list of coding problems from the same source names five more prompts of this family: an in-memory cloud storage system, a cloud storage system, the design of an in-memory cloud storage system, a cloud storage system with user file backup and restore, and in-memory file storage with user quotas. Only the titles were visible.

## Follow-ups

The source lists no separate follow-ups, because levels 2 to 4 play that role. These questions are ours.
1. What changes if `search` is called far more often than files change?
2. How would you let one user copy a file that another user owns?
3. What changes if compression really runs on the bytes, and the ratio is not known in advance?
4. What changes if many threads or many servers call the storage at once?
5. How would you support many large backups in Variant 1?
6. How would you work through the levels in the assessment?

## Assumptions

Points 1 to 13 are about the base version and Variant 2, and points 14 to 20 are about Variant 1. Points 1, 2, 7 and 12 also hold for Variant 1.

1. **Names:** Names are unique across the whole system. A call never overwrites an existing file, not even for the same owner.
2. **Folders:** A name such as `"/docs/a.txt"` is a plain string, and slashes have no meaning.
3. **Retrieve:** The source only says that files can be retrieved. We return the size the file takes up now, and `get_creator` returns the owner.
4. **Copy onto itself:** `copy_file("a", "a")` returns `False`, because the target name is in use.
5. **Owner of a copy:** The copy belongs to the creator of the source file. The call has no user argument, so there is no separate check of who asks.
6. **Copy of a compressed file:** The copy is compressed too. It uses the compressed size and can be decompressed on its own.
7. **Exact fit:** A file, a copy or a decompression that uses exactly the space left is accepted. A file of size 0 fits even when nothing is left.
8. **Search:** Prefix and suffix are checked separately and may overlap, so `"aba"` matches prefix `"ab"` with suffix `"ba"`. An empty string matches every name. Names compare as Python strings, so capital letters come before small ones. The files of all owners are searched.
9. **Administrator:** The id is `"admin"`, and it has no limit. `add_user("admin", ...)` returns `False`. `add_file_by`, `get_remaining` and both capacity updates return `None` for it.
10. **Smaller capacity:** `update_capacity` refuses a limit below the used space. A limit equal to the used space is accepted.
11. **Compression:** The name does not change. Odd sizes round up, so 9 becomes 5 and 1 stays 1. The exact original size comes back on decompression. A file of size 0 or 1 can also be compressed, and it then counts as compressed.
12. **Bad arguments:** An empty or non-string name or id, a non-string prefix or suffix, a negative number, a `bool` and a non-integer number raise `ValueError`. Such a call changes nothing.
13. **Eviction in Variant 2:** Compressed files count with their compressed size. Files stop being deleted as soon as the rest fit, and an exact fit is enough.
14. **Ranking entries:** Each entry is a string such as `"a.txt(30)"`. With `n = 0` the result is `[]`.
15. **Merge refusals:** `merge_user` returns `None` when the ids are equal, a user is missing, or one of them is the administrator. A deleted id can be added again, with no files and no backup.
16. **Administrator in Variant 1:** The id is `"admin"` here too, and `add_user` returns `False` for it. `add_file_by("admin", ...)` returns `None`, because there is no number to return as space left and `add_file` covers this case.
17. **Return values of level 4:** `backup_user` returns the number of saved files and `restore_user` the number of restored files. Both return `None` when the user is missing. A restore without a backup returns 0.
18. **Restore order:** All current files of the user are removed first, so the user never conflicts with itself. Files gained in a merge go away too, unless the backup holds them.
19. **Backup content:** A backup holds names and sizes only. A restore does not change the capacity.
20. **Backup lifetime:** A restore does not use up the backup, and skipped names stay in it.
