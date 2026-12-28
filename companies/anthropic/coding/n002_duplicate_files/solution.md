# n002: Solution

**Clarifying questions:**

- Should two or more empty files form a group? The source says yes.
- Do we follow symbolic links? I skip them, because a link can create a loop and can make a file look like its own copy.
- What should happen to a file that I cannot read? I skip it and report it, so that a missing group is not a silent surprise.
- Do hard links count as duplicates? I list both names, and I mention that deleting one of them frees no space.
- How large are the files, and how many share a size? This decides which part of the work matters.
- Does the output order matter? I sort it, because a sorted result is easy to test.
- Will someone delete files based on the result? If so, I compare the bytes once more before any deletion.

**Brute force:** Read every file and compare each pair byte by byte. With $n$ files of at most $S$ bytes, the worst case is $O(n^2 S)$ time. It also opens files that cannot have a duplicate.

**Optimal approach:** Use cheap tests to remove files, and spend the expensive test only on the files that remain.

1. Walk the tree and put each regular file into a bucket by its size. The size comes from the file's metadata, so no content is read. A file that is alone in its bucket is finished.
2. Inside each bucket, hash the first 1024 bytes. This separates most files that share only a size. For a file of at most 1024 bytes, the prefix is the whole file, so this step already decides.
3. Hash the full content of the files that still have a partner. Read in chunks of 1 MiB, so memory does not depend on file size.
4. Files with the same size and the same full hash form a group. Drop the groups with one path.

The key insight is that equal files must agree on every cheap property. A cheap mismatch therefore proves that two files differ, and only files that agree need more work.

**Why it is optimal:** Take a group in the output, and suppose a program never read some byte of one of its files. An adversary could change that byte, and the program would give the same answer, which would now be wrong. So each byte of each grouped file must be read. The method reads each of those bytes once, plus at most 1024 bytes again for the prefix.

This argument covers only the files in the output. Two files can agree on the prefix and differ soon after it, and then the full hash reads more than needed. Follow-up 2 fixes that case.

**Complexity:** Let $n$ be the number of files, $c$ the number of files that share a size with another file, and $B$ the total bytes of the files that reach step 3. The time is $O(n \log n + 1024\,c + B)$, where the sort of the output gives the first term and path lengths count as constant. The extra space is $O(n)$ for the paths and digests, plus one chunk per worker.

**Variants:**

1. **Stub only:** `os.walk` and `open(path, "rb")` are enough. Write the four steps as four small functions, and build the fixture with `tempfile` before you optimize. `hashlib.file_digest` (Python 3.11 and later) can replace the read loop, but be ready to write the loop by hand. If `os.walk` is not allowed, keep a list of folders to visit and call `os.scandir` on each one. A list avoids the recursion limit. Candidates who used Java or another language said that they lost most time on folder recursion and streamed hashing, because they did not know those library calls well. Practice both calls in your language.
2. **TypeScript:** The version below does the size step and the full hash. I ran it with Node on the fixture of Example 1, and it gave the expected two groups. The prefix step would be one more pass of the same shape. `isFile()` on a directory entry is false for a symbolic link, so links are skipped.

```typescript
import { createHash } from "node:crypto";
import { closeSync, lstatSync, openSync, readdirSync, readSync } from "node:fs";
import { join } from "node:path";

function hashFile(path: string): string {
  const hash = createHash("sha256");
  const buffer = Buffer.alloc(1 << 20);
  const fd = openSync(path, "r");
  try {
    let count: number;
    while ((count = readSync(fd, buffer, 0, buffer.length, null)) > 0) {
      hash.update(buffer.subarray(0, count));
    }
  } finally {
    closeSync(fd);
  }
  return hash.digest("hex");
}

function add<K>(map: Map<K, string[]>, key: K, path: string): void {
  const list = map.get(key);
  if (list) list.push(path);
  else map.set(key, [path]);
}

export function findDuplicateFiles(root: string): string[][] {
  const bySize = new Map<number, string[]>();
  const folders: string[] = [root];
  while (folders.length > 0) {
    const folder = folders.pop()!;
    try {
      for (const entry of readdirSync(folder, { withFileTypes: true })) {
        const path = join(folder, entry.name);
        if (entry.isDirectory()) folders.push(path);
        else if (entry.isFile()) {
          try {
            add(bySize, lstatSync(path).size, path);
          } catch (error) {
            console.error("skipped", path, error);
          }
        }
      }
    } catch (error) {
      console.error("skipped", folder, error);
    }
  }
  const groups: string[][] = [];
  for (const paths of bySize.values()) {
    if (paths.length < 2) continue;
    const byHash = new Map<string, string[]>();
    for (const path of paths) {
      try {
        add(byHash, hashFile(path), path);
      } catch (error) {
        console.error("skipped", path, error);
      }
    }
    for (const group of byHash.values()) {
      if (group.length > 1) groups.push(group.sort());
    }
  }
  return groups.sort((a, b) => (a[0] < b[0] ? -1 : 1));
}
```

3. **Listing with inline contents:** The contents are already in memory, so a dictionary from contents to paths is enough. Split each line on spaces, cut each entry at its first `(`, and check for the final `)`. The time is linear in the input length, plus the sort of the output.

**Follow-ups:**

1. **IO or CPU:** I would measure before I choose. One core here (Apple M4 Pro, Python 3.14) hashed SHA-256 at about 2.0 GiB/s from memory. A hard disk delivers a few hundred MB/s at best, so the disk is the limit there. A fast NVMe drive can deliver several GB/s, so one hashing core can be the limit there. The source page states the opposite pairing, and I think that it is reversed.
   - **Threads or processes:** `hashlib` releases the GIL while it hashes large buffers. In my test, hashing 1 GiB four times took 1.96 s with one thread and 0.49 s with four. Threads therefore help when the processor is the limit, and they can also help on a drive that serves parallel reads well. `find_duplicate_files_parallel` uses them. A process pool is the better choice when the per-byte work is pure Python code, which holds the GIL.
   - **Benchmark:** Time three runs on the same files: read without hashing, hash from memory, and both together. The slower of the first two is the limit. Use files larger than memory or clear the page cache, because a second run otherwise reads from memory. Then try 1, 2, 4, 8 and 16 workers. On a hard disk, more workers can be slower because the head must seek.
2. **Huge files of equal size:** `split_into_identical_groups` reads one chunk from each file at the same offset, and it splits the group by the chunk. A file that has no partner left is not read again. When the files really are identical, every byte must be read, by the argument above. Work can still be saved in three ways.
   - Hash each physical file once when several names share the same device and inode numbers.
   - Cache each digest with the size and modification time, so the next run reads only changed files. A program can reset the modification time, so this is a trade-off.
   - Use threads on a fast drive.
   - **Trade-off:** The comparison in step is exact and stops early. Its reads jump between files, which is slow on a hard disk, and all the files must be on one machine. It holds the distinct chunks of one group in memory, so $g$ files that all differ need up to $g$ chunks at once. A smaller first chunk limits this. A hash reads each file from start to end and can run anywhere.
3. **Hash choice and collisions:** For $n$ random digests of $b$ bits, the chance of any collision is at most about $n^2 / 2^{b+1}$.
   - **SHA-256:** With $n = 10^9$ files, the bound is about $4 \times 10^{-60}$. I accept that without a second read, unless files will be deleted.
   - **MD5:** The accidental bound is about $1.5 \times 10^{-21}$, which is also tiny. The real problem is that people can build two different files with the same MD5 on purpose. MD5 is fine for trusted files and wrong for uploaded ones. It was also slower than SHA-256 on this machine (0.6 against 2.0 GiB/s), because the processor has SHA-256 instructions.
   - **Faster hashes:** xxHash is very fast but not cryptographic. Its 64-bit form gives a bound of about 0.03 for $10^9$ files, so a match needs a byte comparison or the 128-bit form. BLAKE3 is cryptographic and can use many cores. Both need a package outside the standard library.
   - **Verification:** A second read of the matching files costs about as much as the hash did. Hash first, then run `split_into_identical_groups` on each group before anything is deleted.
4. **Many machines:** Each machine lists its own files and sends `(size, path)` records, partitioned by size. The reducers return the sizes that occur more than once. Each machine then hashes only its own candidates, so file contents never cross the network. The records `(size, full hash, path)` are partitioned by the key `(size, full hash)`. All copies of one content meet on one reducer, so the final merge only joins lists.
   - **Stragglers:** If whole size buckets are the unit of work, one large bucket keeps one worker busy long after the others finish. Hashing one file does not depend on other files, so I would schedule single files, ordered by bytes with the largest first.
   - **Failures:** Hashing a file twice is harmless, so a failed task can simply run again.
5. **Real time:** `DuplicateIndex` keeps two maps, from path to digest and from digest to paths. A watcher calls `record_write` when a writer closes the file, because a half-written file has a meaningless hash. On Linux the inotify events are `IN_CLOSE_WRITE`, `IN_MOVED_TO`, `IN_MOVED_FROM` and `IN_DELETE`.
   - **Limits of the watcher:** An inotify watch covers one folder, so each new folder needs its own watch. The event queue can overflow. A full scan at the start and after each overflow repairs the index.
   - **Less hashing:** Add a map from size to paths, and hash a file only when a second file of that size arrives. The digest is part of the index, so it can live in a small database and survive a restart.
6. **Python habits:** `pathlib` reads well, and `os` avoids building one object per file, which matters with millions of files. The walk is a generator, so files stream into the buckets and no full list is built first. The `with` block closes the handle even when a read fails. Without it, a long run can use up the limit on open files.

**Pitfalls:**

- Returning groups with one path is the mistake that the interviewer had to correct in one report.
- Reading a whole file with `handle.read()` fails on huge files.
- Opening a file in text mode can fail on binary data and can change line endings. Use `"rb"`.
- `os.path.getsize` follows links and raises an error on a broken link. `os.lstat` gives the size and the file type in one call.
- Opening a named pipe can block forever, so check for a regular file first.
- `os.walk` hides folders that it cannot list, unless you pass `onerror`.
- The prefix hash can only prove that files differ. It never proves that files larger than the prefix are equal.
- One `try` block around the whole loop stops at the first bad file. Put it around each file.

**How to say it in the interview:**

1. "I will confirm the rules first: groups of two or more, empty files count, links are skipped, and unreadable files are reported and skipped."
2. "Comparing all pairs is quadratic. Equal files must have equal sizes, so I bucket by size before I read anything."
3. "Next I hash the first 1024 bytes, and then the full content in chunks for the files that still match."
4. "I will write the walk, the bucket step, the hash and the grouping, and then build a fixture with two pairs, one single file and one empty file."
5. "Grouped files must be read in full, so the remaining cost is reading and hashing. I would measure which one is the limit, and I would start with threads because hashlib releases the GIL."
6. "For scale I hash where the files live and shuffle only the digests. Before any deletion I compare the bytes."
