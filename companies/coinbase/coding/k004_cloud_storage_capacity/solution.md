# k004: Solution

The source shows calls but no results, so there is no source result to check. Its call list never adds `photo.png`. With a check for missing files, both file calls are refused, as Example 1 shows.

**Clarifying questions:** Nobody answers these during the assessment, so look for each answer in the task text and in the visible tests.
1. How does a file enter the system, and what do the methods return? I add `add_file_by` and return the capacity left.
2. Are names unique in the whole system or for each user? I assume the whole system. Follow-up 3 covers the other case.
3. Which file goes first when two sizes are equal? I assume the smaller name.
4. What happens when a decompressed file would not fit? I assume that the call is refused.
5. How does an odd size round? I round down, so 9 becomes 4 and then 8.
6. What happens when the new name already exists? I refuse the call, because the other file would be lost.

**Brute force:** Keep the sizes of each user in one dictionary. For a smaller capacity, add up all sizes, find the largest file, delete it, and repeat. With $K$ files of one user and $E$ deletions this costs $O(K(E+1))$, which is $O(K^2)$ in the worst case. The solution posted with the question works this way.

**Optimal approach:** Keep one dictionary from file name to size and owner. Keep another from user id to capacity, used space and owned names. The key insight is that every operation is built from two changes: storing a file and dropping a file. If only two helpers touch the records, the used space cannot go out of step.

1. **Store and drop:** `_store` checks that the name is free and that `used + size <= capacity`, and then it writes both records. `_drop` removes the file and gives its space back.
2. **Smaller capacity:** Set the new limit. If `used` still fits, return 0 without looking at the files. Otherwise build a heap of `(-size, name)` for this user and pop until the rest fit. The negative size puts the largest file on top and leaves tied names ascending.
3. **Compression:** Check the owner, the ending and the new name. Then drop the file and store it under the new name at half the size. It never grows, so it fits.
4. **Decompression:** Only the growth needs room. The growth is $2s - s = s$ for a stored size $s$, so the check is `used + s <= capacity`. All checks run before the first change.

**Why it is optimal:** Every method of the base class except a deleting `update_capacity` does a fixed number of dictionary and set operations. That is expected constant time, so only a constant factor could be gained. The claim for a deleting call is narrower. If nothing about the order of sizes was stored earlier, the call must look at all $K$ sizes, because a file that it skips could be the largest one. It must also remove $E$ files. Building the heap matches the first cost with $O(K)$. The pops add $O(E \log K)$, and I do not claim that this part is the best possible. Repeated median selection finds the set of deleted files in $O(K)$, but it is longer to write and gains little for 2000 files.

**Complexity:** $K$ is the number of files of the user, $E$ the number of deleted files, $F$ all files and $U$ all users. Name length counts as a constant, and dictionary costs are expected costs.

| Method | Time |
|---|---|
| `add_user`, `add_file_by`, `get_file_size` | $O(1)$ |
| `compress_file`, `decompress_file` | $O(1)$ |
| `update_capacity` when everything fits | $O(1)$ |
| `update_capacity` when files must go | $O(K + E \log K)$ |
| Variant 3: `add_file`, `copy_file` | $O(1)$ |
| Variant 3: `find_file` with $M$ matches | $O(F + M \log M)$ |

The space is $O(F + U)$. At the stated limits, $F$ is at most $1000 \cdot 2000 = 2{,}000{,}000$ files.

**Variants:**
- **Variants 1 and 2:** The base class holds both reported versions. They meet in one place, because a compressed file must compete in the deletion order with its current size. The stored size is always the current size, so this needs no extra code.
- **Variant 3, the wider task:** The administrator is an ordinary record whose capacity is `None`, which means no limit. `add_file` then shares `_store` with `add_file_by`. A copy reads the size and the owner from the source file and calls `_store`, so the copy keeps the owner without extra code. The search collects `(-size, name)` for the matches, sorts them and formats them last.

**Follow-ups:**
1. **Frequent small deletions:** Keep one heap for each user all the time. Every call that stores a file under a new name pushes an entry, so uploads, copies, compressions and decompressions all push one. Old entries stay behind after a drop or a rename, so check each popped entry against the current record and skip it when it does not match. Each entry is popped at most once, so the skipped entries are paid for by their pushes. Rebuild the heap when old entries outnumber the live ones, so that it does not grow without limit.
2. **Odd sizes:** Store the size before compression in the file record. Decompression restores that number, and its room check uses `original - current`. I would do this only if the task asks for it, because the stated rule is to double the size.
3. **Names for each user:** Use the pair `(user_id, file_name)` as the key. The ownership check then becomes a lookup of that key. `get_file_size` also needs the user id, because a name alone no longer identifies a file.
4. **Decompression that does not fit:** I would refuse. A user who opens one file does not expect to lose another one, while a smaller plan at least makes the deletion a known effect. If the product wants deletion here, the code must protect the file that is being decompressed. The call should still fail when that file alone is larger than the capacity.
5. **Many threads or servers:** On one machine, one lock around each public method is correct and simple. A lock for each user is not enough here, because names are shared by all users. Across servers, I would keep the names and the quota in one database and change both in one transaction, with a unique constraint on the name. A large deletion can mark files first and free the bytes in a background job.
6. **Time plan:** I would spend 5 minutes on reading all levels, 15 on the records and the two helpers, 20 on users and capacity, and 25 on compression. That leaves 25 minutes for search, copies and failed tests. The candidate said that nobody finishes without practice, so I would practice the frame until typing it is routine.

**Pitfalls:** The first four points are problems in the solution that was posted with the question.
- It removes the ending with `file_name.replace('.compressed', '')`. That removes every occurrence, so `a.compressed.compressed` becomes `a`. Cut the last 11 characters instead.
- It does not check that the name ends in `.compressed`. For a plain name, it writes the doubled size under the same name and then deletes that name, so the file is lost.
- It writes to the new name without a check, so a file with that name is overwritten.
- It ignores the capacity when it decompresses a file, so the user can end up over the limit.
- Decompression must check `used + size` and not `used + 2 * size`, because the compressed file goes away.
- Changing a record before the last check leaves half of a refused call behind.
- A deletion must give the space back and remove the name from the owner's set. Otherwise the next deletion meets a name that no longer exists.
- Sorting on `(size, name)` with `reverse=True` also reverses the names, so ties go the wrong way.
- The loop must test `used > capacity`. A test with `>=` deletes one file too many on an exact fit.
- A result of `0` is a success, and `None` is a failure. A test such as `if not result` confuses them.

**How to say it in the interview:** The assessment has no interviewer, so this talk track suits a live version or a later review.
1. "I first fix the open rules: how a file is added, what a failure returns, how ties are broken, and how odd sizes round."
2. "I keep one record per file and one per user. The user record has the capacity, the used space and the owned names."
3. "Only two helpers change files, one that stores and one that drops. Both keep the used space correct, so I never add up all sizes again."
4. "For a smaller capacity, I put this user's files in a heap by current size and remove the largest until the rest fit. That is linear to build and logarithmic for each deletion."
5. "Compression is a drop and a store under a new name. Decompression checks the owner, the ending, the new name and the extra space before it changes anything."
6. "I test the exact limit and one below it, ties, taken names and odd sizes. Then I compare with a slow version on random calls."
