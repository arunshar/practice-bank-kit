# h004: Solution

The source gives no examples, so there is no source example to check against. The tests follow our choices from the Assumptions list. `FileStorage` is the base version, and `CloudStorage` is the version with merge and backup.

**Clarifying questions:** In the assessment nobody answers these, so look for each answer in the supplied interface and tests.
1. Who owns a copy, and who pays for it? I assume the creator of the source file in both cases.
2. What happens when a capacity drops below the used space? I assume that the call is refused. Variant 2 covers the reading where files are deleted.
3. How does half of an odd size round? I assume that it rounds up, and that decompression brings the exact size back.
4. Does a compressed file keep its name? I assume that it does.
5. What happens when a decompressed file no longer fits? I assume that the call fails and the file stays compressed.
6. In which order does a search return names? I assume ascending order by name.

**Brute force:** Keep a flat list of file records, and add up the owner's sizes again for every capacity check. Let $F$ be the number of files. Each add, copy, lookup, compression and decompression then costs $O(F)$. The test file uses this version as its reference.

**Optimal approach:** Keep one dictionary from file name to a record and one from user id to a record. The file record holds the stored size, the owner and the size before compression. The user record holds the capacity, the used space and the names of the owned files. The key insight is that every feature of levels 3 and 4 is one signed change to the owner's used space.

1. **One rule for space:** A new file adds its size, a copy adds the stored size of its source, and a compression or decompression adds `new_size - old_size`. The check is the same each time: `used + delta <= capacity`.
2. **Two helpers:** `_store` adds a file and `_resize` changes a size. Each one checks first and changes the records after that, so a refused call leaves no partial state. Only the eviction variant also removes files.
3. **No third counter:** The space left is `capacity - used`, computed on request. A stored copy of that number could go out of step.
4. **Administrator:** The administrator is an ordinary user record whose capacity is `None`. Level 1 then runs through the same helpers as level 3.
5. **Original size:** Compression saves the original size in the record. The value `None` means that the file is not compressed. This makes odd sizes exact and stops a second compression.
6. **Search:** Scan all names, keep those that match both ends, and sort them.

**Why it is optimal:** Each call except `search` and the eviction variant does a fixed number of dictionary and set operations. That is expected constant time, and no method can beat constant time by more than a constant factor. The claim for `search` is narrower. Add $F$ files in any order and then call `search("", "")`. The answer is the sorted order of the names, and a comparison-based method needs $\Omega(F \log F)$ comparisons for that in the worst case. Our code handles this sequence in $O(F \log F)$. The scan is not the best choice for many searches in a row, as follow-up 1 explains.

**Complexity:** Let $F$ be all files, $M$ the matching files and $K$ the files of one user. Name length counts as a constant, and dictionary costs are expected costs.

| Operation in `FileStorage` | Time |
|---|---|
| `add_file`, `copy_file`, `get_file_size`, `add_user`, `add_file_by` | $O(1)$ |
| `get_creator`, `get_remaining`, `update_capacity`, `compress_file`, `decompress_file` | $O(1)$ |
| `search` | $O(F + M \log M)$ |
| `update_capacity_evicting` | $O(K \log K)$ |

The space is $O(F + U)$ for $U$ users.

**Variants:**

**Variant 1, merge and backup:** `delete_file` receives only a name, so each name must lead to its owner. `CloudStorage` keeps a dictionary from name to owner object. Each owner object holds its own name-to-size dictionary, a capacity, a `used` total and a backup.
- **Ranking:** Filter by prefix and select the `n` smallest keys `(-size, name)`. The negative size puts large files first and keeps names ascending.
- **Merge:** Add the capacities, then attach each file of the second user to the first. This also redirects the owner links. The second user's record goes away together with its backup.
- **Restore:** Detach all current files, then attach each saved file whose name is free. A missing backup acts like an empty one, so the files are removed and nothing comes back.
- **No capacity check on restore:** The saved files fitted when they were saved, and in this version nothing lowers a capacity. If the prompt also has a capacity update, the restore needs a check and a rule for files that do not fit.
- **Cost:** `add_file`, `get_file_size`, `delete_file`, `add_user` and `add_file_by` take $O(1)$. The ranking takes $O(F + M \log n)$ for $1 < n < M$, and $O(F + M \log M)$ when it returns every match. A merge takes $O(K_2)$ for the $K_2$ files of the second user. A backup takes $O(K)$, and a restore takes $O(K + B)$ for $B$ saved files.

**Variant 2, eviction:** Sort the user's files by `(-size, name)` and delete from the front until the rest fit. This can satisfy every capacity, because a user without files uses 0 and a capacity is never negative.

**Other readings of the base version:** These changes are small, so read the tests before you write level 3.
- **A caller for copies:** If `copy_file` receives a user id, compare it with the owner of the source and refuse a mismatch.
- **A new name for compressed files:** If compression adds an ending to the name, move the record to the new key and refuse when that key is taken. Update the owner's set of names as well.
- **Rounding down:** Replace `(original + 1) // 2` with `original // 2`. Nothing else changes, because the original size is stored.

**Follow-ups:**
1. **Many searches:** Keep the names in a sorted list. A binary search finds the block of names that share the prefix, and only that block needs the suffix check. A second sorted list of reversed names does the same for the suffix, and the smaller of the two blocks can be scanned. Inserting into a Python list costs $O(F)$ moves, so a balanced tree fits better when files change often.
2. **Copying between users:** Add the caller's id and a permission check on the source. The copy should then belong to the caller and use the caller's space, because otherwise one user could fill up another user's quota.
3. **Real compression:** The new size is known only after the work is done. I would compress into a temporary object, read its size, and then swap the record and charge the difference in one step. Decompression should reserve the original size first, because it can fail for lack of space. If compression makes a file larger, I would keep the original.
4. **Many threads or servers:** On one machine, one lock around each public method is correct and simple. Across servers, a name and a quota can live in different partitions. I would reserve space with the owner first and then claim the name with an insert that fails when it exists. A failed claim releases the space, and a cleanup job releases reservations that a crash left behind.
5. **Large backups:** Use copy-on-write. A backup marks the current dictionary as shared, and the first later change makes the copy. For several backups per user, store the changes since the last one and a full copy now and then.
6. **Working through the levels:** I would read each level fully before typing and put every space change into a helper early. After each change to the records I would run all earlier tests, because level 3 changes a method that already passed in level 1. The source lists 90 minutes for other four-level assessments of this kind. I would aim to finish levels 1 and 2 in the first 25. The source also warns about the CodeSignal workspace. It may block edits to the test file or copying of the given signature, and its debugging controls are hard to find. I would practice there once before the real assessment.

**Pitfalls:**
- Charging a copy with the original size of a compressed source breaks the total. Charge the stored size.
- Sharing one record between the source and the copy makes a later compression change both files.
- Computing the original as `2 * size` turns 9 into 5 and then into 10.
- Changing the records before the check leaves partial state when a decompression is refused.
- Marking a file as decompressed although the call was refused allows a second compression, so the size shrinks again.
- A test such as `if not size` treats a file of size 0 as missing. Compare with `None`.
- In Variant 1, deleting a file without giving the space back is a common mistake. It also hides in a restore that clears the current files.
- In Variant 1, a merge that moves files without redirecting the owner links sends freed space to a deleted user.
- In Variant 1, sorting on `(size, name)` with `reverse=True` also reverses the names.

**How to say it in the interview:** The assessment has no interviewer, so this talk track suits a later review of the code.
1. "I will settle three rules first: who owns a copy, how odd sizes round, and what a smaller capacity does."
2. "I keep one record per file and one per user. The space left is computed and never stored."
3. "Every operation is a signed change to the owner's used space, so one check covers adds, copies and decompression."
4. "The check runs before any change, so a refused call leaves everything as it was."
5. "The administrator is a user without a limit, and that lets level 1 share the code of level 3."
6. "Search scans and sorts. If it dominated the calls, I would add a sorted index of names."
