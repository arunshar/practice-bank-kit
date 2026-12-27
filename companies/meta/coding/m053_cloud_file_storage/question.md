# m053: Online assessment: cloud file storage

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** online assessment, 70 to 90 minutes, four levels | **Reported:** May 2026 | **Mentions:** 1

**Source:** a reported Meta interview (May 2026). Only a short summary was available. It names the methods and gives brief rules, and it was itself collected from other candidates' accounts. It has no examples, no return values and no size limits, so the return values below are our choices.

## Problem

You write one in-memory `CloudStorage` class in four levels. Each level adds methods to the same class and keeps the earlier behavior. A file has a name and a size, and no two files in the whole system share a name.

**Level 1:** Basic operations.
- `add_file(name, size)` stores a new file and returns `True`. It returns `False` and changes nothing when the name is already in use.
- `get_file_size(name)` returns the size, or `None` when the file is missing.
- `delete_file(name)` removes the file and returns its size, or returns `None` when the file is missing.

**Level 2:** Ranking.
- `get_n_largest(prefix, n)` looks at the files whose names start with `prefix` and returns the `n` largest, biggest first. Files of equal size are ordered by name, ascending. Each entry is a string such as `"a.txt(30)"`, which is the name followed by the size in parentheses.

**Level 3:** Users and capacity.
- `add_user(user_id, capacity)` creates a user whose files may take up at most `capacity` in total. It returns `True`, or `False` when the id is already in use.
- `add_file_by(user_id, name, size)` stores a file that belongs to the user and returns the capacity that the user has left. It returns `None` and changes nothing when the user is missing, when the name is in use, or when the file does not fit.
- `merge_user(user_id_1, user_id_2)` gives the capacity and the files of the second user to the first user, and then deletes the second user. It returns the capacity that the first user has left, or `None` when the merge is not allowed.

A file from `add_file` belongs to no user and has no capacity limit. `delete_file` works on every file, and deleting a user's file gives the space back to that user.

**Level 4:** Backup and restore.
- `backup_user(user_id)` saves the names and sizes of the user's current files and returns how many files it saved. Each user has one backup, so a new backup replaces the old one. It returns `None` when the user is missing.
- `restore_user(user_id)` makes the user's files match the backup and returns how many files were restored. The backup replaces the current files and is not combined with them. A saved name that now belongs to somebody else is skipped. It returns `None` when the user or the backup is missing.

## Examples

The source gives no examples. All four examples below are ours, and they follow the choices in the Assumptions section. Each one starts with a new storage.

**Example 1:** Levels 1 and 2.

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

**Example 2:** Level 3, capacity.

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

**Example 3:** Level 3, merge.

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

**Example 4:** Level 4.

| Call | Result | Reason |
|---|---|---|
| `add_user("ana", 100)` | `True` | |
| `add_user("bo", 100)` | `True` | |
| `restore_user("ana")` | `None` | There is no backup yet. |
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

## Constraints

- The source states no limits on the number of calls, files or users.
- The source gives 70 to 90 minutes for all four levels. It says that the class and the signatures are provided, and that Python, Java and JavaScript are offered.
- Sizes and capacities are integers of at least 0. This limit is ours.

## Variants

The source describes no variants of this problem. A separate trend table lists the same theme with only a title and the keywords for a file system and capacity. It may be the same question or a close relative, and it gives no rules that could be coded.

## Follow-ups

The source lists no separate follow-ups, because levels 2 to 4 play that role. These questions are ours, and they suit a review conversation about the finished code.
1. What changes if `get_n_largest` is called far more often than files change?
2. What changes if users have millions of files and back up often?
3. How would you keep several backups for each user?
4. What changes if many threads or many servers call the storage at once?
5. What should a restore do about name conflicts in a real product?
6. How would you split the time in the assessment?

## Assumptions

1. **Names:** Names are unique across the whole system, including all users. Adding a name that exists never overwrites it, even for the same owner. The source does not say what happens here.
2. **Folders:** A name such as `"/docs/a.txt"` is a plain string. Slashes have no meaning, and there are no folders.
3. **Unowned files:** Files from `add_file` have no owner and no limit. They still appear in `get_n_largest` and still block names. No user id is reserved for them.
4. **Capacity:** `capacity` is the total limit and not the space left. A file that fits exactly is accepted, and a file of size 0 fits even when no space is left.
5. **Ranking details:** Names compare as plain Python strings, so `"a10"` comes before `"a2"`, and capital letters come before small ones. An empty prefix matches every file. When fewer than `n` files match, all of them are returned, and `n = 0` returns `[]`.
6. **Merge refusals:** `merge_user` returns `None` when the ids are equal or when either user is missing.
7. **Merge and backups:** The first user keeps its own backup. The backup of the second user is deleted. The source leaves this open.
8. **Reused id:** The second id can be added again after a merge. It starts with no files and no backup.
9. **What a backup holds:** A backup holds names and sizes only. A restore does not change the capacity, so capacity gained in a merge stays. The source says that a restore overwrites the user, and it does not mention capacity.
10. **Restore after a merge:** The files that came from the second user are removed as well, unless the first user's backup holds them.
11. **Restore conflicts:** The current files of the user are removed first, so the user never conflicts with itself. A name held by another user or by an unowned file is skipped, and the count leaves it out.
12. **Backup lifetime:** A restore does not use up the backup, and skipped names stay in it. A later restore can bring them back.
13. **Restore without a backup:** It returns `None` and changes nothing. A backup of zero files is a real backup, so restoring it removes all files and returns 0.
14. **Bad arguments:** An empty or non-string name or id, a non-string prefix, a negative number, a `bool` and a non-integer number raise `ValueError`. Such a call changes nothing.
