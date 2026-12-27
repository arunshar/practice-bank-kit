# m053: Solution

The source gives no examples and no return values, so there is no source example to check against. The tests follow our own choices from the Assumptions list.

**Clarifying questions:**
1. What happens when I add a name that already exists? I assume that the call is refused and nothing is overwritten.
2. Are names unique for each user or across the whole system? I assume the whole system, because the reported restore step has name conflicts between users.
3. Who owns a file from `add_file` once users exist? I assume nobody owns it, and it has no limit.
4. What happens to the backups in a merge? I assume that the first user keeps its own backup and the second backup is deleted.
5. What does a restore do with a name that another user now holds, and what does it do without a backup? I assume that it skips the name, and that it changes nothing without a backup.
6. Does a backup include the capacity? I assume that it holds only files.

**Brute force:** Keep one list of `(name, size, owner)` records. Every lookup scans the list, and every upload sums the user's sizes again to find the space left. Let $F$ be the number of files in the system. Then each lookup, upload and delete costs $O(F)$, the ranking costs $O(F \log F)$, and a restore of $B$ saved files costs $O(B \cdot F)$. The test file uses this version as its reference.

**Optimal approach:** Each file has a link back to its owner, and each owner keeps its own files and a running total. The key insight is that `delete_file` receives only a name. Without the link, the code cannot tell whose capacity to release, except by searching.

1. **Two indexes:** One dictionary maps each name to its owner object. Each owner object holds a dictionary from name to size, a capacity and a `used` total. The size is stored in one place only, so two copies cannot disagree.
2. **Unowned files:** A separate owner object with no limit holds them. It is not in the user table, so no user id can collide with it. All of level 1 then works unchanged in level 3.
3. **Two helper methods:** `_attach` and `_detach` are the only code that adds or removes a file. They update both indexes and the total together. Deletion, merge and restore all use them.
4. **Ranking:** Filter the names by prefix, and select the `n` smallest keys `(-size, name)`. The negative size puts large files first and keeps names ascending.
5. **Merge:** Add the capacities, then attach each file of the second user to the first one. This also redirects the owner links.
6. **Backup and restore:** A backup is a copy of the user's name-to-size dictionary. A restore detaches all current files first, and then attaches each saved file whose name is free.

A restore needs no capacity check. The saved files fitted when the backup was made. Capacity grows in a merge and nothing lowers it, so they still fit.

**Why it is optimal:** The claim covers comparison-based ranking over a whole sequence of calls, up to a constant factor. Add $F$ files with distinct sizes, and then call `get_n_largest("", F)`. The answer is the sorted order of the sizes, and sorting needs $\Omega(F \log F)$ comparisons in the worst case. This solution handles that sequence in $O(F \log F)$ expected time when names have bounded length. The lookups, uploads and deletes take expected constant time, which no method can beat by more than a constant factor. The scan is not the best choice for every mix of calls, because many ranking calls in a row favor an index (see follow-up 1). The backup copy is also a choice for simplicity (see follow-up 2).

**Complexity:** Let $F$ be all files, $M$ the files that match the prefix, $K$ the current files of the user, $K_2$ the files of the second user, and $B$ the files in a backup. The table treats name length as a constant, and dictionary costs are expected costs.

| Operation | Time |
|---|---|
| `add_file`, `get_file_size`, `delete_file`, `add_user`, `add_file_by` | $O(1)$ |
| `get_n_largest` | $O(F)$ for $n = 1$, $O(F + M \log n)$ for $1 < n < M$, or $O(F + M \log M)$ for all matches |
| `merge_user` | $O(K_2)$ |
| `backup_user` | $O(K)$ |
| `restore_user` | $O(K + B)$ |

The space is $O(F)$ plus the size of all backups and the number of users.

**Variants:** The source describes no variants, so there is no second class. The real prompt can still differ from our choices, and these are the likely places:
- **Restore without a backup:** Another prompt can ask you to delete all files and return 0. Replace a missing backup with an empty dictionary in `restore_user` to get that behavior.
- **Overwriting a name:** If an upload may replace a user's own file, count the old size as free space in the check. Detach the old file only after the check passes, so that a refused upload does not lose it.
- **Backup with capacity:** Save the capacity next to the files and set it again on restore. The no-check argument still holds, because the saved files fitted the saved capacity.

**Follow-ups:**
1. **Many ranking calls:** Keep the files in an ordered structure keyed by `(-size, name)`, such as a balanced tree. An update costs $O(\log F)$. A ranking call with an empty prefix then costs $O(\log F + n)$. A narrow prefix is harder, because the walk may pass many files that do not match. A sorted list of names finds the matching range by binary search, and then only the $M$ matches need ranking. If the prefixes are always folders, I would keep one ordered set for each folder.
2. **Large and frequent backups:** Use copy-on-write. A backup keeps a reference to the current dictionary and marks it as shared, which is $O(1)$. The first later change makes the copy. The worst case is still one copy of $K$ entries, only later. A persistent tree avoids the full copy, because each change copies $O(\log K)$ nodes.
3. **Several backups:** Store a dictionary from backup id to saved files for each user. To save space, store the changes since the previous backup, and add a full copy now and then so that a restore stays short. The product also needs a rule for how long backups are kept.
4. **Many threads or servers:** On one machine, one lock around each public method is correct. A finer design needs a lock for the name index and one for each user, always taken in a fixed order. Across servers, names are global and capacity belongs to a user, so an upload touches two partitions. I would reserve the space with the user first, then claim the name with an insert that fails when the name exists, and release the space when the claim fails. A cleanup job must release reservations that a crash left behind.
5. **Name conflicts in a product:** A silent skip loses data from the user's point of view. I would return the list of skipped names as well as the count. A better design makes names unique per user, and then this conflict disappears. Renaming the restored file is another choice, but links to the old name then break.
6. **Time plan:** The source suggests that a pass needs level 3 complete and part of level 4. That is one candidate's view and not an official rule. It also gives a rough budget of 15 to 20 minutes per level with some time in reserve. For 90 minutes, I would plan 10 for level 1, 10 for level 2, 30 for level 3, 25 for level 4, and 15 for review. The owner link belongs in level 1, because adding it later means editing every method.

**Pitfalls:**
- Deleting a file without giving the space back is the main trap of level 3. The same mistake hides in `restore_user` when it clears the current files.
- A merge that moves the files but keeps the old owner links sends the released space to a deleted user.
- Restoring before clearing makes the user's own files look like conflicts.
- Saving `user.files` without copying it means that the backup changes with every later upload.
- Overwriting a conflicting name on restore destroys another user's file.
- Sorting on `(size, name)` with `reverse=True` also reverses the names.
- A test such as `if not size` treats a file of size 0 as missing. A test such as `if not user.backup` treats an empty backup as missing. Compare with `None`.
- Deleting from a dictionary while looping over it raises an error in Python. Loop over a list of the names.

**How to say it in the interview:** The assessment has no interviewer, so this talk track suits a later review or a live version of the problem.
1. "I will first settle the rules for repeated names, for files without a user, and for a restore that meets a taken name."
2. "A delete call gives me only a name, so every name links to its owner. The owner keeps its files, its capacity and a running total."
3. "Only two helpers add or remove a file, so the links and the totals change together."
4. "For the ranking I filter by prefix and select on negative size and then name. If this call dominates, I would add an ordered index."
5. "A merge adds the capacities and moves the files, which also updates the links. A backup is a copy of the user's files."
6. "A restore clears the user first and then adds each saved file whose name is free. The files always fit, because capacity never goes down."
