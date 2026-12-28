# n019: Solution

The source gives no examples, so there is no source example to check. The tests use our examples and the choices in Assumptions.

**Clarifying questions:** Nobody answers these during the assessment, so look for each answer in the task text and in the visible tests.
1. Who owns a copy? The source is clear that the owner of the source file does. The call has no user argument.
2. What happens when a copy does not fit in the owner's capacity? I assume `"false"`.
3. Is the prefix plain text or a directory? I assume plain text, so `/a` also matches `/ab`.
4. What happens when `name.COMPRESSED` already exists? I assume that the compression fails with `""`.
5. Can `admin` appear as a user id? I assume that the id is reserved and that the user commands return `""` for it.
6. Can sizes be odd? The source says that the tests use even sizes. I follow the stated arithmetic, so 9 becomes 4 and then 8.

**Brute force:** Keep one flat list of `[name, size, owner]` rows and add up the owner's sizes for every check. With $F$ files, every command except `ADD_USER` scans the list and costs at least $O(F)$. `UPDATE_CAPACITY` costs $O(F)$ for each file that it deletes. The test file uses this version as its reference.

**Optimal approach:** Keep one dictionary from file name to size and owner, and one from user id to capacity, used space and owned names. Names are flat keys, so the storage needs no tree. The key insight is that every command is built from two changes: storing a file and dropping a file. If only two helpers touch the records, the used space cannot go out of step.

1. **Store and drop:** `_store` checks that the name is free and that `used + size <= capacity`. It then writes both records. `_drop` removes the file and gives its space back to the owner.
2. **Level 1 as a special case:** `admin` is an ordinary record whose capacity is `None`, which means no limit. `ADD_FILE` and `ADD_FILE_BY` then share the same code.
3. **Copy:** Read the size and the owner from the source file and call `_store`. The owner comes along without extra code, and this avoids the most common mistake in the reports.
4. **Search:** Collect `(-size, name)` for the matches, sort them, and join the entries with `", "`. The negative size puts large files first and leaves names ascending.
5. **Smaller capacity:** Set the capacity. If the user is over it, sort that user's files by `(-size, name)` and drop from the front until the rest fit. Stored sizes are current sizes, so compressed files need no special case.
6. **Compression:** It is a drop followed by a store under the new name. The file shrinks, so it fits.
7. **Decompression:** Only the growth needs room. The growth is $2s - s = s$ for a stored size $s$, so the check is `used + s <= capacity`. All checks run before the first change.
8. **Commands:** A table maps each verb to a method and to its argument kinds. The methods return Python values, and one function turns them into strings.

**Why it is optimal:** Every command except `FIND_FILE` and a deleting `UPDATE_CAPACITY` does a fixed number of dictionary and set operations. That is expected constant time, so only a constant factor could be gained. For `FIND_FILE` the claim is narrower. Add $F$ files of equal size in any order, and then search with two empty strings. The output is the sorted list of names, so a comparison-based method needs $\Omega(F \log F)$ comparisons for the whole sequence in the worst case. Our code handles that sequence in $O(F \log F)$. I do not claim that the scan is best for many searches in a row, or that sorting is best for an eviction. Follow-ups 1 and 2 improve those cases.

**Complexity:** Let $F$ be all files, $M$ the matches, and $K$ the files of one user. Name length counts as a constant, and dictionary costs are expected costs.

| Command | Time |
|---|---|
| `ADD_FILE`, `COPY_FILE`, `GET_FILE_SIZE`, `ADD_USER`, `ADD_FILE_BY` | $O(1)$ |
| `COMPRESS_FILE`, `DECOMPRESS_FILE` | $O(1)$ |
| `UPDATE_CAPACITY` when everything fits | $O(1)$ |
| `UPDATE_CAPACITY` when files must go | $O(K \log K)$ |
| `FIND_FILE` | $O(F + M \log M)$ |

The space is $O(F + U)$ for $U$ users.

**Variants:**

**Variant 1, a real directory tree:** A directory is a Python dictionary from name to entry, and a file is a string with its text. One helper walks down the path with a loop, and a second helper returns the directory that holds the last name. `mkdir`, `touch`, `write`, `rm` and `mv` all start from that directory.
- **Recursive removal:** `rm` deletes one dictionary entry, and Python frees everything below it. A version that must report or count the removed files needs a walk, and I would write it with an explicit stack.
- **Moves:** `mv` moves one entry, so its cost does not depend on the size of the subtree. It must refuse a target inside the source, because the subtree would lose its link to the root. Comparing the lists of names does this safely. A comparison of raw text would confuse `/d` with `/dd`.
- **Cost:** Each call costs $O(D)$ for a path of $D$ names. `ls` also sorts its $C$ entries in $O(C \log C)$. `rm` of a directory also frees everything below it, which takes time linear in the number of removed entries.
- **Flat keys or tree:** Flat keys are shorter to write and make a copy or a lookup one step. Moving or removing a directory would then need a scan of all names. A tree is better when the task has real directories.

**Variant 2, a supplied helper with bugs:** The practice helper has four bugs.

| Bug | Failing input | Wrong result | Right result |
|---|---|---|---|
| It tests `used < capacity`, so an exact fit still deletes. | `{"a": 4}`, 4 | `["a"]` | `[]` |
| `reverse=True` also reverses the names, so ties go the wrong way. | `{"c": 6, "b": 6}`, 6 | `c` goes first | `["b"]` |
| It never lowers `used`, so it does not stop. | `{"c": 6, "b": 6}`, 6 | two names | `["b"]` |
| It deletes from the caller's dictionary. | `{"a": 4}`, 0 | the input ends up empty | the input is unchanged |

The last point is a bug only if the caller does not expect the change. In our storage it would be one, because the owner's used space would not follow. `plan_evictions` is the corrected version, and `CloudStorage` uses it. The source gives no detail on the language model extension, so I cannot offer a tested answer for it.

**Variant 3, a hidden prompt:** The pattern stays the same for the other families: typed methods, a command table, one encoder for results, and very few places that change state. I would practice that frame until it takes a few minutes.

**Follow-ups:**
1. **Many searches:** Keep the names in sorted order. Binary search finds the block of names with the prefix, and only that block needs the suffix check. A second sorted list of reversed names does the same for the suffix, so I can scan the smaller block. The matches still need sorting by size. An insertion into a Python list shifts $O(F)$ entries, so a balanced tree fits better when files change often.
2. **Frequent small evictions:** If the update stands alone, build a heap of the user's files in $O(K)$ and pop $E$ files in $O(E \log K)$. If updates are frequent, keep one heap for each user all the time. Copies, compressions and deletions leave old entries behind, so check each popped entry against the current record. Each entry is pushed once and popped at most once.
3. **Odd sizes:** Store the size before compression in the file record, and copy it when the file is copied. Decompression then restores that number, and its room check uses `original - current`. I would do this only if the task asks for it, because the stated rule is to double the size.
4. **Copying between users:** Add the caller's id and a permission check on the source. That copy should belong to the caller and use the caller's space. Otherwise one user could fill the quota of another.
5. **Many threads or servers:** On one machine, one lock around each public method is correct and simple. Across servers, a name and a quota can live in different places. I would reserve the space with the owner first and then create the name with an insert that fails when it exists. A failed insert releases the space, and a cleanup job releases reservations that a crash left behind. Compression touches two names, so it needs a transaction or a log of the planned steps.
6. **Checking a helper:** I read the contract first and write down the edge cases before I read the code. Then I test the exact limit, ties, empty input, and whether the arguments change. A slow and obvious version with random inputs finds most of the rest. I trust a green run only for the cases that it covers.
7. **Time plan:** The source advises keeping the last 20 minutes for level 4. My split is 5 minutes for the command table, 10 for level 1, 10 for level 2, 30 for level 3, 25 for level 4, and 10 for fixes. I would write `_store` and `_drop` at level 1, because level 3 then changes little code.

**Pitfalls:**
- The reports name one mistake as the most common. A copy must keep the owner of the source file, also when the source is itself a copy.
- `UPDATE_CAPACITY` must delete files at once. Refusing later uploads is a different rule, and the hidden tests check for the deletion.
- A deletion must give the space back and remove the name from the owner's set. Otherwise the next eviction meets a name that no longer exists.
- Sorting on `(size, name)` with `reverse=True` also reverses the names.
- Sorting the finished entries is wrong. The entry `a!(2)` sorts before `a(2)`, although the name `a` sorts before `a!`.
- Decompression must check `used + size` and not `used + 2 * size`, because the compressed file goes away.
- Changing the records before the last check leaves half of a refused decompression behind.
- A result of `0` is a success. A test such as `if not result` would turn it into `""`.
- In Python, `True` is an integer, so the encoder must test for `bool` before it prints a number.
- `FIND_FILE` is compared as an exact string, so a missing space or a trailing comma fails the test.
- `str.isdigit` accepts digits of other scripts and superscripts, so check for the ten ASCII digits.

**How to say it in the interview:** The assessment has no interviewer, so this talk track suits a live version or a later review.
1. "I first separate the string commands from the storage. The methods return Python values, and one function encodes them."
2. "I keep one record per file and one per user. The names are flat keys, because directories are never stored."
3. "Only two helpers change the file records, one that stores a file and one that drops it. Both keep the owner's used space correct."
4. "A copy reads the owner from the source file. A smaller capacity drops the user's files by current size, largest first, with ties by name."
5. "Compression is a drop and a store under a new name. Decompression checks the name and the extra space before it changes anything."
6. "I test the exact limit and one below it, a copy of a copy, ties in the eviction, and names that are already taken. Then I compare with a slow version on random commands."
