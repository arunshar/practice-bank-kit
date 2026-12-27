# c013 solution: File system that stores equal contents once

**Clarifying questions:**

- Is a matching hash enough to call two files equal, or do I compare the contents too? I compare them.
- What does a second write to the same path do? I raise an error in the base version and replace the contents in the version with deletion.
- Is the data text or bytes, and does it fit in memory? I assume strings in memory.
- Are paths plain keys, or do I need directories and path cleanup? I treat them as plain keys.
- What should a read of a missing path do? I raise `FileNotFoundError`.
- Will files be deleted later? The answer affects who should own the stored copy.

**Brute force:** Keep one copy of each content and compare new data with every stored copy. With $d$ copies and data of length $L$, a write takes $O(dL)$ time in the worst case. Most of these comparisons are wasted, because files of different sizes cannot be equal.

**Optimal approach:** The key insight is to use cheap tests first. Files with different sizes are different, and files with different hashes are different. Only a file that passes both tests needs a full comparison.

1. Reject a path that already exists.
2. Compute the hash of the new data, and look up the list for its size.
3. For each entry with the same hash, compare the contents with the original.
4. On a match, record `shared[path] = original` and stop.
5. Without a match, save the data and append `(hash, path)` to the list.
6. A read goes through `shared` at most once. Every link points straight to a path that owns a copy, so links never form a chain.

This is `FileSystem`. It hashes before it looks at the size list, as the reported first version does. Get this baseline working before you improve it.

The reported exercise treats a matching mock hash as proof of equal content. To follow that rule exactly, remove the comparison with `self._storage[original]`. Say out loud that a collision would then lose data without an error.

**Why it is optimal:** Two arguments cover time and storage.

- **Time:** A write that reports a duplicate must read all $L$ characters of the new data. Suppose it skipped one character. Changing that character would give the same run and the same verdict, but the verdict would now be wrong. So a duplicate write needs $\Omega(L)$ time. With few collisions, `DeletableFileSystem` meets this bound. The reported list index adds the $k$ term shown below.
- **Storage:** If contents are stored whole, each distinct content needs its own copy. The solution stores exactly one for each. Compression or sharing parts of files could use less, and that is a different design.

**Complexity:** Let $k$ be the number of copies with the same size as the new data. Dictionary operations count as expected $O(1)$, and path lengths are ignored.

| Operation | Few collisions | All hashes collide |
|---|---|---|
| `FileSystem.writefile` | $O(L + k)$ | $O(kL)$ |
| `HashSavingFileSystem.writefile` | $O(L + k)$, or $O(1)$ for a new size | $O(kL)$ |
| `DeletableFileSystem.writefile` | $O(L)$, or $O(1)$ for a new size | $O(kL)$ |
| `readfile` | $O(1)$ | $O(1)$ |
| `deletefile` | $O(1)$ | $O(k)$ |

The $O(1)$ entries hold because Python stores and returns a reference to the string. A real disk write or read still costs $O(L)$. Space is the total length of the distinct contents plus $O(p)$ for $p$ paths.

The term $k$ comes from the list in the reported index. If many files share a size, replace the list with a dictionary from hash to copies. `DeletableFileSystem` does this.

**Variants:** The source shows none.

**Follow-ups:**

1. **Fewer hash calls:** Look at the size first. If no copy has this size, the data must be new, so store it with the hash set to `None`. When a second file of that size arrives, compute the missing hash, save it in the index, and then hash the new data. Only the first entry of a list can lack a hash. A size that receives $m$ writes costs 0 hash calls when $m = 1$ and exactly $m$ calls when $m \geq 2$. The baseline costs $m$ in both cases, so the saving comes only from sizes that appear once. The late hash must read an old file again, which matters when files are on disk.
2. **Deletion:** The base layout has a problem, because one path owns the copy that others need. Move the data into a shared pool of objects that no path owns. Each path points to its pool object, and the object counts its paths. A new path adds one, and a delete subtracts one. At zero, remove the object from the pool and from the size index. After the first path is deleted, the others still point to the same object, so nothing has to move. The other choice is to keep the base layout and hand the copy to a surviving path. That must find and update every sharing path, which is $O(p)$ without a reverse index.
3. **Collisions:** Confirm a hash match by comparing the contents. The list may then hold several entries with the same hash, so the search must continue after a failed comparison. The extra $O(L)$ is spent only on a hash match. A strong hash such as SHA-256 makes an accidental collision so unlikely that many systems skip the comparison. That is a decision about risk, so ask before you skip it.
4. **Overwriting:** In the base layout, replacing the data of an original path would change what every sharing path reads. Raising an error is the honest base behavior. With the pool, an overwrite attaches the path to the new object first and then releases the old one. Other paths keep the old object. The order matters, because a hash function that fails must not lose the old data. If the new data equals the old data, return early.
5. **Large files:** Stream each file in chunks through a hash, so it never has to fit in memory. After a size match, hash only the first few kilobytes, and compute the full hash only if that prefix also matches. Use a stable hash such as SHA-256, because Python salts the built-in `hash` of a string differently in each process by default. Write to a temporary file and rename it after the index is durable. To save space between files that are only partly equal, split them into blocks and share equal blocks. This needs more metadata, and reads touch more places.
6. **Threads:** The search and the insert must be one atomic step. Without that, two threads can both miss and store the same content twice. The count has the same problem, because a write can attach to an object while a delete frees it. Start with one lock around the maps and the counts. To hold it for less time, hash the new data outside the lock, then take the lock and search again. If that is too slow, use one lock for each size, plus protection for the path map. An overwrite that changes the size needs two size locks, so take them in a fixed order to avoid deadlock.

One more point is worth raising. When a size has a single stored copy, you can compare the contents directly and make no hash call. The comparison often stops at the first different character. Hashes help when a size has many copies, or when reading a stored copy again is slow.

**Pitfalls:**

- Testing the size after computing the hash saves nothing. The order of the two steps is the whole improvement.
- A skipped hash must be filled in later. If the entry keeps `None`, the second equal file finds no match and is stored twice.
- Writing the same data twice to an original path can make the path share itself. If the code then also drops its own copy, the data is lost. Handle an existing path first.
- Testing `if data:` or `if stored:` treats an empty file as missing. Test for the key.
- Chaining links from one sharing path to another makes reads slower and deletion harder. Point each link at the owner.
- After deletion, an index entry that still names a freed copy can match a new write. Remove the entry with the copy.
- An empty size list left behind after deletion makes the size look known. Later writes then pay for a hash call that they do not need.
- In Python, `hash("a")` and `hash(b"a")` are equal within one process, although the two values are not equal. Fix one data type for the contents.

**How to say it in the interview:**

1. "I will confirm three rules first: whether a hash match is enough, what a second write to a path does, and whether deletion is coming."
2. "On a write I hash the data, look in the list for its size, and compare contents only when the hash matches. A match saves a link, and a miss saves the data and an index entry."
3. "I will run your example now. Two paths with `hello` should read correctly and leave one copy. I will also test an empty file and two different files of the same size."
4. "To hash less, I check the size first. A new size needs no hash. I leave its hash empty and fill it in when a second file of that size arrives. A counter in the mock hash proves it."
5. "For deletion, no path should own the data. I put it in a pool with a reference count, and I free it when the count reaches zero."
6. "My main test deletes the first path while another still shares the data, reads the survivor, then deletes that one and checks that storage is empty."

**Note on examples:** The one source example is correct, and the tests run it. Examples 2 and 3 are mine.
