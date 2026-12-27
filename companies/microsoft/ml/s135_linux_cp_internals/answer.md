# s135: answer bank

**How to use this file:** Give the 60-second answer first. Then let the interviewer choose the area, and open with the one-breath answer for that area. Use the math or the intuition only when the question goes deeper.

**Source of the answers:** The source has a short suggested outline that nobody verified. The answers here were written for this bank. The numbers in the timing examples are assumed values for practice, and they are not measurements.

**Contents:**

- Part A covers the `cp` command (sections 1 to 14).
- Part B covers operating system follow-ups (sections 15 to 18).
- Part C covers C++ follow-ups (sections 19 to 26).
- The rapid-fire questions and common mistakes come last.

## The 60-second answer

"I first settle the meaning of the arguments. If the destination is a directory, the target becomes that directory plus the source name. I open the source read-only and call `fstat` on the descriptor. I compare device and inode numbers with the target, and I stop if they match.

I create a temporary file in the target's folder with mode 0600. I move the bytes with `copy_file_range`, and I fall back to a `read` and write-all loop when the kernel or file system does not support it. The loop handles short writes and `EINTR`, and it treats a full disk as a real error.

I then set the metadata, call `fsync` if the caller needs durability, check `close`, and rename the temporary file over the target. If anything fails, I delete the temporary file, so the old target survives. In C++, small RAII classes do that cleanup.

GNU `cp` differs here. It overwrites an existing target in place, which keeps the inode but can leave a half-written file after a crash."

## Reference code

This program was compiled with C++17 warnings and the address and undefined-behavior sanitizers on macOS. The cases in the question's example table gave the expected results. The `copy_file_range` branch is Linux only, so that run did not exercise it.

```cpp
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <fcntl.h>
#include <string>
#include <sys/stat.h>
#include <system_error>
#include <unistd.h>
#include <utility>
#include <vector>

[[noreturn]] void fail(const std::string& what) {
    throw std::system_error(errno, std::generic_category(), what);
}

class Fd {                                   // RAII owner of one descriptor
public:
    explicit Fd(int fd = -1) noexcept : fd_(fd) {}
    ~Fd() { if (fd_ >= 0) ::close(fd_); }
    Fd(const Fd&) = delete;
    Fd& operator=(const Fd&) = delete;
    Fd(Fd&& o) noexcept : fd_(std::exchange(o.fd_, -1)) {}
    Fd& operator=(Fd&& o) noexcept { std::swap(fd_, o.fd_); return *this; }
    int get() const noexcept { return fd_; }
    void close_checked(const std::string& what) {
        int fd = std::exchange(fd_, -1);     // never close the same number twice
        if (::close(fd) < 0 && errno != EINTR) fail(what);
    }
private:
    int fd_;
};

struct TempFile {                            // deletes the temporary file unless committed
    std::string path;
    bool active = true;
    ~TempFile() { if (active) ::unlink(path.c_str()); }
};

void write_all(int fd, const char* p, size_t n) {
    while (n > 0) {
        ssize_t w = ::write(fd, p, n);
        if (w < 0) {
            if (errno == EINTR) continue;    // nothing was written, so try again
            fail("write");                   // ENOSPC, EDQUOT and EIO arrive here
        }
        if (w == 0) { errno = EIO; fail("write returned 0"); }
        p += w;                              // a short write moves the window forward
        n -= static_cast<size_t>(w);
    }
}

void copy_loop(int in, int out) {
    std::vector<char> buf(256 * 1024);
    for (;;) {
        ssize_t r = ::read(in, buf.data(), buf.size());
        if (r == 0) return;                  // end of file
        if (r < 0) {
            if (errno == EINTR) continue;
            fail("read");
        }
        write_all(out, buf.data(), static_cast<size_t>(r));
    }
}

void copy_bytes(int in, int out) {
#ifdef __linux__
    bool copied_any = false;
    for (;;) {                               // null offsets: the kernel moves both file offsets
        ssize_t r = ::copy_file_range(in, nullptr, out, nullptr, size_t{1} << 30, 0);
        if (r > 0) { copied_any = true; continue; }
        if (r == 0) {
            if (copied_any) return;
            break;                           // empty file, or a /proc file that reports size 0
        }
        if (errno == EINTR) continue;
        if (errno == EXDEV || errno == EINVAL || errno == ENOSYS || errno == EOPNOTSUPP)
            break;                           // not supported here, so use the loop
        fail("copy_file_range");
    }
#endif
    copy_loop(in, out);                      // continues from the current offsets
}

void copy_file(const std::string& src, std::string dst) {
    // O_NONBLOCK: opening a named pipe must not hang before fstat rejects it
    Fd in(::open(src.c_str(), O_RDONLY | O_NONBLOCK | O_CLOEXEC));
    if (in.get() < 0) fail("open " + src);
    struct stat s{};
    if (::fstat(in.get(), &s) < 0) fail("fstat " + src);
    if (!S_ISREG(s.st_mode)) { errno = EINVAL; fail(src + " is not a regular file"); }

    struct stat d{};
    if (::stat(dst.c_str(), &d) == 0 && S_ISDIR(d.st_mode))
        dst += "/" + src.substr(src.find_last_of('/') + 1);   // npos + 1 is 0
    if (::stat(dst.c_str(), &d) == 0) {
        if (d.st_dev == s.st_dev && d.st_ino == s.st_ino) {
            errno = EINVAL; fail(src + " and " + dst + " are the same file");
        }
        if (!S_ISREG(d.st_mode)) { errno = EINVAL; fail(dst + " is not a regular file"); }
    } else if (errno != ENOENT) {
        fail("stat " + dst);
    }

    size_t slash = dst.find_last_of('/');
    std::string dir = slash == std::string::npos ? "." : dst.substr(0, slash + 1);
    std::string name = dir + "/.mycp.XXXXXX";
    Fd out(::mkostemp(name.data(), O_CLOEXEC));   // O_CREAT | O_EXCL with mode 0600
    if (out.get() < 0) fail("mkostemp in " + dir);
    TempFile tmp{name};

    copy_bytes(in.get(), out.get());
    if (::fchmod(out.get(), s.st_mode & 0777) < 0) fail("fchmod");
    if (::fsync(out.get()) < 0) fail("fsync");
    out.close_checked("close");

    if (::rename(tmp.path.c_str(), dst.c_str()) < 0) fail("rename to " + dst);
    tmp.active = false;

    Fd parent(::open(dir.c_str(), O_RDONLY | O_DIRECTORY | O_CLOEXEC));
    if (parent.get() < 0 || ::fsync(parent.get()) < 0) fail("fsync " + dir);
}

int main(int argc, char** argv) {
    if (argc != 3) {
        std::fprintf(stderr, "usage: mycp SOURCE DEST\n");
        return 2;
    }
    try {
        copy_file(argv[1], argv[2]);
    } catch (const std::exception& e) {
        std::fprintf(stderr, "mycp: %s\n", e.what());
        return 1;
    }
    return 0;
}
```

**Points to say while you write it:**

- The `Fd` class closes the descriptor on every path, including exceptions.
- `TempFile` removes the partial file unless the rename succeeded.
- `write_all` is the function that most candidates get wrong, so write it first.
- The target check uses `stat`, and the rename happens later. Another process can change the path between them. Section 13 covers this race.
- If the target is a symbolic link, the rename replaces the link. GNU `cp` would write through the link to the file behind it.
- If the target exists, the sample gives it the source's mode and can replace even a read-only target. GNU `cp` keeps the old target's mode, and it needs write permission or `-f` for a read-only target.
- The source is opened with `O_NONBLOCK`. The flag has no effect on a regular file, and it stops `open` from waiting forever on a named pipe.

## Part A: The cp command

### 1. Basic flow and descriptors

**One-breath answer:** The tool parses arguments, resolves the target, opens the source with `O_RDONLY`, opens the output, loops until `read` returns 0, and closes both. Every call can fail, so every return value is checked. The tool prints the path and the reason, and it returns a nonzero exit code.

**Math:** Let the file have $S$ bytes and the buffer $B$ bytes. The loop makes about

$$
2\left\lceil \frac{S}{B} \right\rceil + 1
$$

data calls, where the extra call is the `read` that returns 0. For $S = 10$ GiB, a 4 KiB buffer needs about 5.2 million calls, and a 256 KiB buffer needs about 82 thousand.

**Intuition:** A descriptor is a ticket number. The process holds the number, and the kernel holds the real object with the current offset.

**Next follow-up:** What does the kernel keep behind a descriptor?

**Answer:** There are three levels. The process has a descriptor table. Each entry points to an open file description, which stores the offset and the status flags. That description refers to the inode, which stores the size, the mode, the owner and the location of the data. Two calls to `open` give two offsets, while `dup` and `fork` share one offset.

**Next follow-up:** Why do you pass `O_CLOEXEC`?

**Answer:** It closes the descriptor automatically when the process calls `exec`. Setting the flag inside `open` also avoids a race in which another thread forks between `open` and `fcntl`.

### 2. Partial writes and EINTR

**One-breath answer:** `write` may accept fewer bytes than I asked for, so I loop until all bytes are written. If a call returns $-1$ with `EINTR`, a signal arrived before any data moved, and I call it again. If a signal arrives after some data moved, the call returns the partial count.

**Math:** Let $w_i$ be the count that call $i$ returns for a chunk of $n$ bytes. The loop keeps this invariant:

$$
\text{next offset} = \sum_{j \le i} w_j, \qquad \text{remaining} = n - \sum_{j \le i} w_j \ge 0
$$

Each successful call has $w_i \ge 1$, so the loop ends after at most $n$ successful calls.

**Intuition:** You hand a stack of boxes to a clerk who takes only some of them. You must hand over the rest, starting from the first box that the clerk did not take.

**Next follow-up:** Do regular files really give short writes?

**Answer:** They are rare but real. A disk can fill in the middle of a write, a quota or file size limit can be reached, and Linux moves at most 0x7ffff000 bytes in one call. The next call then usually returns the real error.

**Next follow-up:** Should you retry `close` after `EINTR`?

**Answer:** No, not on Linux. The kernel has already released the descriptor number. A second `close` could close a file that another thread just opened with the same number.

### 3. Full disk and other errors

**One-breath answer:** I separate errors to retry from errors to report. `EINTR` is retried. `ENOSPC`, `EDQUOT`, `EIO`, `EACCES` and `EROFS` are reported, and I delete the temporary file so that no partial result stays behind.

**Math:** A copy that writes a temporary file needs room for both versions at once. If the old target uses $S_{old}$ and the new one uses $S_{new}$, the folder's file system needs

$$
\text{free} \ge S_{new}, \qquad \text{peak use} = S_{old} + S_{new}
$$

An in-place overwrite peaks near $\max(S_{old}, S_{new})$. The safe method therefore costs disk space.

**Intuition:** The safe method builds the new house before it pulls down the old one, so it needs a second plot of land for a while.

**Next follow-up:** Can you find out about a full disk before you copy?

**Answer:** `fallocate` can reserve the blocks first, so the failure comes early. Checking `statvfs` is only a hint, because other processes use space at the same time. Reserving blocks also fills holes, so I skip it for sparse files.

**Next follow-up:** Can `write` succeed and the data still be lost?

**Answer:** Yes. `write` normally copies data into the page cache, and the device sees it later. A later device error is reported by `fsync`. Network file systems can also report errors at `close`, so I check both.

**Next follow-up:** Which permissions does each step need?

**Answer:** Reading needs read permission on the source and search permission on each folder in its path. The in-place method needs write permission on the target file. The rename method needs write and search permission on the target folder, and in a sticky folder such as `/tmp` the owner rules also apply.

### 4. Permissions, ownership and timestamps

**One-breath answer:** By default, a new file gets the source's permission bits filtered by the umask, and it belongs to the user who runs the copy. The `-p` option also keeps the mode, the owner and the timestamps. I set them on the descriptor with `fchown`, `fchmod` and `futimens`, in that order.

**Math:** The default mode of a newly created target is a bit operation:

$$
\text{mode}_{dst} = \text{mode}_{src} \mathbin{\&} {\sim}\text{umask}
$$

For source mode 0666 and umask 0022, the result is 0644.

**Intuition:** The order matters because the steps undo each other. Changing the owner can clear the set-user-ID bit, and writing data changes the modification time.

**Next follow-up:** Your sample copies the bits exactly. Is that what `cp` does?

**Answer:** No. The sample uses `fchmod`, which ignores the umask, so it behaves more like `cp -p` for the nine permission bits. To match the default, I would pass the source mode to `open` and let the kernel apply the umask. With `mkostemp`, I would apply the umask myself.

**Next follow-up:** What if you may not change the owner?

**Answer:** An ordinary user cannot give files away on Linux. That needs the `CAP_CHOWN` capability. When the owner cannot be kept, I must also drop the set-user-ID and set-group-ID bits. Otherwise the copy would run with the wrong user's rights.

**Next follow-up:** Can you keep all timestamps?

**Answer:** I can set the access and modification times with nanosecond fields. I cannot set the inode change time, because the kernel owns it.

### 5. Same source and destination

**One-breath answer:** I compare the pair of device number and inode number from `stat` on both paths. If both match, the paths name one file, and I refuse to copy. Comparing the path text is not enough, because hard links, symbolic links and `..` can give one file many names.

**Math:** The identity test is

$$
(\text{st\_dev}_s, \text{st\_ino}_s) = (\text{st\_dev}_d, \text{st\_ino}_d)
$$

An inode number is unique only inside one file system, so both parts are needed.

**Intuition:** `open` with `O_TRUNC` empties the file before the first read. If source and target are the same file, the copy reads 0 bytes, reports success and has destroyed the data.

**Next follow-up:** Does the rename method have the same danger?

**Answer:** It is much safer, because it never truncates the source. The data would survive, but a hard link would be split into two separate files. I still reject the case, because it is almost always a mistake.

**Next follow-up:** Where does the check belong in an in-place version?

**Answer:** I open the target without `O_TRUNC`, call `fstat` on both descriptors, compare them, and only then call `ftruncate`. The check then applies to the files that I really hold open.

### 6. Symbolic links

**One-breath answer:** A symbolic link is a small file that stores a path. `stat` follows it, and `lstat` describes the link itself. A plain copy follows the link and copies the data. A copy that keeps links reads the text with `readlink` and creates a new link with `symlink`.

**Math:** For a link, `lstat` reports `st_size` as the length $L$ of the stored path. I allocate $L + 1$ bytes and call `readlink`. If the call returns $L + 1$, the link changed or grew, so I double the buffer and try again. `readlink` does not add a zero byte at the end.

**Intuition:** A hard link is a second name for the same person. A symbolic link is a note that says where the person lives, and the note can be out of date.

**Next follow-up:** What breaks when you copy a relative link?

**Answer:** The text stays the same but the starting folder changes, so the new link may point to nothing. This is correct behavior for an archive copy, where the whole tree moves together.

**Next follow-up:** What are the GNU options?

**Answer:** `-P` never follows links in the source, `-L` always follows them, and `-H` follows only the links named on the command line. GNU `cp -R` keeps links by default.

### 7. Directories and recursive copies

**One-breath answer:** I walk the tree depth first. For each directory, I create the target directory, read the entries, skip `.` and `..`, and handle each entry by its type. I keep a descriptor for each open directory and use `openat`, `fstatat`, `mkdirat` and `fdopendir`, so a renamed parent cannot redirect me.

```text
copy_tree(src_dir_fd, dst_dir_fd):
    for entry in readdir(src_dir_fd), skipping "." and "..":
        st = fstatat(src_dir_fd, entry, AT_SYMLINK_NOFOLLOW)
        regular file -> openat both sides, copy_bytes, set metadata
        symlink      -> readlinkat, symlinkat
        directory    -> skip it if (dev, ino) is the root of the target tree
                        mkdirat with owner rwx, openat with O_NOFOLLOW | O_DIRECTORY
                        copy_tree(child fds)
                        set the final mode and times of the directory
        other type   -> apply the special-file rule
```

**Math:** For $N$ entries and depth $D$, the walk does $O(N)$ work and holds up to $2D$ directory descriptors. A process often has a soft limit of 1024 descriptors, so a very deep tree needs a scheme that closes and reopens parents.

**Intuition:** Set a directory's final mode and times after its children are done. A read-only directory would refuse new files, and each new file changes the directory's modification time.

**Next follow-up:** What happens with `cp -R a a/b`?

**Answer:** The walk could find its own output and never stop. I remember the device and inode of the target root and skip that directory when the walk meets it.

**Next follow-up:** Can a tree contain a loop?

**Answer:** Yes, if I follow symbolic links. I then keep the set of (device, inode) pairs of the ancestors and report a loop when one repeats.

**Next follow-up:** What do you do after one file fails?

**Answer:** I report it, continue with the other files, and return a nonzero exit code at the end. This matches what users expect from `cp`.

### 8. Special files and hard links

**One-breath answer:** I check the file type before I open anything. Opening a named pipe for reading can block forever, and reading a device such as `/dev/zero` never ends. In a recursive copy, I recreate the node with `mkfifo` or `mknod`, or I skip it with a message.

**Math:** To keep hard links, I store a map from (device, inode) to the first copied path. It needs entries only for files with $\text{st\_nlink} > 1$, so the memory is $O(H)$ for $H$ such files. A repeated key leads to `linkat` in place of a second copy.

**Intuition:** Without the map, one file with three names becomes three files, so the copy grows and the names stop sharing changes.

**Next follow-up:** You check the type and then open the path. Is that safe?

**Answer:** The file can be swapped between the two calls. I open with `O_NONBLOCK` and `O_NOFOLLOW`, call `fstat` on the descriptor, and trust only that result.

### 9. Large and sparse files

**One-breath answer:** I stream with a fixed buffer, so memory use does not depend on the file size. On 32-bit systems, I need a 64-bit `off_t`. For sparse files, I use `lseek` with `SEEK_DATA` and `SEEK_HOLE` to copy only the data regions, and I finish with `ftruncate` to set the full length.

**Math:** The unit of `st_blocks` is 512 bytes, so the share of the file that is holes is about

$$
1 - \frac{512 \cdot \text{st\_blocks}}{\text{st\_size}}
$$

A 100 GiB disk image with 5 GiB allocated is 95% holes. A plain loop would write all 100 GiB.

**Intuition:** A hole is a promise that reads return zeros. A simple loop turns the promise into real zeros on the disk.

**Next follow-up:** Can you tell the kernel about the access pattern?

**Answer:** `posix_fadvise` with `POSIX_FADV_SEQUENTIAL` asks for more read-ahead. `POSIX_FADV_DONTNEED` drops cached pages behind the copy, which protects other programs. Dirty pages must be written back before they can be dropped.

**Next follow-up:** What if the source grows while you copy?

**Answer:** A loop that runs until `read` returns 0 copies whatever it sees, so the result can mix old and new data. A consistent copy needs a snapshot, a reflink or cooperation from the writer.

### 10. Comparing the copy methods

**One-breath answer:** `read` with `write` works everywhere and is my fallback. `sendfile` keeps the data inside the kernel and is best known for sending files to sockets. `copy_file_range` is made for file-to-file copies, and it lets the file system share blocks or lets a server copy the data. Memory mapping saves one copy but adds page faults and awkward errors.

| Method | CPU copies when the data is cached | Strength | Weakness |
|---|---|---|---|
| `read` and `write` | Two: cache to user, then user to cache | It works on any descriptor and lets me hash or change the data. | It makes many calls and uses the extra copy. |
| `sendfile` | About one | It needs no user buffer. | The input must support mapping-like access, so it cannot be a socket. One call moves at most 0x7ffff000 bytes. |
| `copy_file_range` | One, or none when blocks are shared | It allows reflinks and server-side copies. | It fails with `EXDEV` or `EOPNOTSUPP` in some cases, so it needs a fallback. |
| `mmap` of the source, then `write` | One | It gives simple pointer access to the data. | It adds page faults, TLB work and `SIGBUS` if the file shrinks. |

**Math:** A simple model of the time is

$$
T \approx \frac{S}{R_{disk}} + c\,\frac{S}{R_{mem}} + n_{calls}\, t_{call}
$$

Here $c$ is the number of CPU copies. Assume $S = 10$ GiB, a disk rate of 2 GiB/s, a memory copy rate of 10 GiB/s and 0.5 microseconds per call. The disk term is 5 s. Two copies cost 2 s, and one copy costs 1 s. With a 256 KiB buffer, the calls cost only about 0.04 s. With a 4 KiB buffer, they cost about 2.6 s.

**Intuition:** After the buffer is large enough, the number of calls stops mattering. The remaining gains come from fewer copies or from sharing blocks.

**Next follow-up:** What is a reflink?

**Answer:** A reflink makes a second file that shares the same disk blocks, and the file system copies a block only when someone changes it. Btrfs and XFS support it. The `FICLONE` ioctl asks for it directly, and the copy then takes almost no data I/O.

**Next follow-up:** Why does your code fall back when the first `copy_file_range` returns 0?

**Answer:** Some files, such as those in `/proc`, report size 0 but still have content. On some kernels, the call returned 0 for them. A normal `read` settles the question, and it costs one extra call for a file that is truly empty.

**Next follow-up:** Which method would you ship?

**Answer:** I would ship `copy_file_range` with the loop as a fallback. I would measure before adding anything else, because the result depends on the file system, the cache state and the device.

### 11. Memory mapping in detail

**One-breath answer:** `mmap` makes file pages appear in the address space. The first touch of a page causes a fault, and the kernel connects the page-cache page to my page table. It works well for random access to data that several processes share. For one sequential copy, a buffered loop is often as fast and handles errors better.

**Math:** With 4 KiB pages, a file of $S$ bytes has $S / 4096$ pages, so 1 GiB has 262,144 pages. If the kernel maps $f$ neighbor pages per fault, the fault count is about

$$
\frac{S}{4096\, f}
$$

With $f = 16$, that is 16,384 faults per GiB.

**Intuition:** `read` reports trouble as a return value. A mapping reports trouble as a signal in the middle of a memory access, which is hard to handle well.

**Next follow-up:** When do you get `SIGBUS`, and when `SIGSEGV`?

**Answer:** `SIGBUS` comes when the mapping is valid but the page has no backing, for example after another process shortened the file. `SIGSEGV` comes when the address is not mapped or the access breaks the page's permissions.

**Next follow-up:** What does `msync` do?

**Answer:** With `MS_SYNC`, it writes the dirty pages of a shared mapping to the file and waits. A private mapping never writes back, because it uses copy-on-write.

### 12. Crash safety

**One-breath answer:** I write a temporary file in the same folder, call `fsync` on it, rename it over the target, and call `fsync` on the folder. The rename is atomic, so any reader sees the complete old file or the complete new file.

**Math:** The property is an invariant on what the target name shows at every time $t$:

$$
\text{content}(dst, t) \in \{\text{old}, \text{new}\}
$$

An in-place overwrite allows any prefix of the new data, plus an empty file. Without `fsync`, the invariant holds for other running processes but is not promised after a power loss.

**Intuition:** Write the new page on a separate sheet, check it, and then swap the sheets. Nobody ever reads a half-written page.

**Next follow-up:** Why call `fsync` before the rename?

**Answer:** The rename changes the folder, and the data belongs to the file. The file system may store the name change first. After a power loss, the name could then point to an empty or partial file. Some file systems reduce this risk for the rename pattern, but portable code does not depend on that.

**Next follow-up:** Why call `fsync` on the folder?

**Answer:** The new name is part of the folder's data. Without this call, the rename itself may be lost in a crash. The old file would then still be there, which is safe but not durable.

**Next follow-up:** What do you do if `fsync` fails?

**Answer:** I treat the copy as failed and start again from the source. On Linux, a failed write-back can leave the pages marked clean, so a second `fsync` can return success although the data never reached the disk.

**Next follow-up:** What if the temporary folder is on another file system?

**Answer:** `rename` fails there with `EXDEV`, because it only moves names within one file system. This is why the temporary file must sit next to the target.

**Next follow-up:** What are the costs of this method?

**Answer:** The target gets a new inode. Other hard links keep the old data, programs that hold the old file open keep reading the old data, and the owner and ACLs may change. The method also needs extra space and permission to write in the folder.

### 13. Races between check and use

**One-breath answer:** A path can point to a different file each time I use it. A check on a path followed by an action on the same path leaves a gap, which is called a time-of-check to time-of-use race. I open once and then work on the descriptor with `fstat`, `fchmod` and `fchown`.

**Math:** If changes to the path arrive at rate $\lambda$ and the gap lasts $w$, the chance of at least one change under a Poisson model is

$$
P = 1 - e^{-\lambda w}
$$

An attacker can raise $\lambda$ and repeat the attempt, so a small gap does not make the code safe. Only removing the gap does.

**Intuition:** A path is an address, and a descriptor is a hand on the object. The object under your hand cannot be swapped by changing the address book.

**Next follow-up:** Why is mode 0600 important for the temporary file?

**Answer:** The source may be private. If the temporary file started with wide permissions, another user could open it before `fchmod` ran. An open descriptor keeps working after the permissions change.

**Next follow-up:** What do `O_EXCL` and `O_NOFOLLOW` do?

**Answer:** `O_CREAT` with `O_EXCL` fails if the name already exists, even as a symbolic link. This stops an attacker who plants a link in advance. `O_NOFOLLOW` refuses a link in the last part of the path. Linux also has `openat2`, whose resolve flags cover every part of the path.

### 14. ACLs and extended attributes

**One-breath answer:** The nine mode bits are not the whole permission story. ACLs name extra users and groups, and extended attributes hold data such as security labels and capabilities. A full archive copy lists them with `flistxattr`, reads them with `fgetxattr` and writes them with `fsetxattr`.

**Math:** When a file has an extended ACL, the group bits in the mode show the ACL mask. A named user gets

$$
\text{effective} = \text{entry} \mathbin{\&} \text{mask}
$$

An entry of `rwx` with mask `r--` therefore gives only read access.

**Intuition:** The mode bits are the summary, and the ACL is the full guest list.

**Next follow-up:** What if the target file system does not support them?

**Answer:** The call fails with `ENOTSUP`. A best-effort mode warns and continues. A strict mode, which the user asked for by name, returns an error, because losing access rules can expose data.

## Part B: Operating system follow-ups

### 15. What a system call does

**One-breath answer:** A system call moves the thread from user mode to kernel mode through a special instruction. The kernel checks the arguments, does the work, and returns a value. The same thread continues, so a system call alone is not a context switch.

**Math:** If each call costs $t_c$ and moves $B$ bytes at copy rate $R$, the share of time lost to the call is

$$
\frac{t_c}{t_c + B/R}
$$

With an assumed 0.5 microseconds and 10 GiB/s, a 4 KiB buffer takes about 0.38 microseconds to copy, so the loss is about 57%. For 256 KiB, the copy takes about 24 microseconds, and the loss is about 2%.

**Intuition:** The call is a fixed delivery fee. Larger parcels spread the fee over more goods.

**Next follow-up:** How does `errno` work with threads?

**Answer:** The raw kernel return value is a negative error number. The C library turns it into $-1$ and stores the number in `errno`, which is separate for each thread. I read it at once, because the next library call may change it.

**Next follow-up:** What does stdio add?

**Answer:** `fread` and `fwrite` keep a buffer in user space, which reduces calls when the program handles small pieces. With a large block copy, the buffer brings little. `fflush` only moves data to the kernel, and `fsync` asks for it to reach the device.

### 16. Page cache and write-back

**One-breath answer:** The page cache keeps file pages in free memory. A `read` that hits the cache costs one memory copy. A `write` marks pages as dirty and returns, and kernel threads write them out later. This is why a copy can look finished while the disk is still busy.

**Math:** With hit rate $h$, cache time $t_c$ and disk time $t_d$, the average read time is

$$
T = h\,t_c + (1-h)\,t_d
$$

With $h = 0.99$, $t_c = 1$ microsecond and $t_d = 100$ microseconds, $T$ is about 2 microseconds. The 1% of misses doubles the time.

**Intuition:** The cache is a desk, and the disk is an archive in the basement. Notes pile up on the desk, and a clerk carries them down in batches.

**Next follow-up:** Why can a fast copy suddenly become slow?

**Answer:** When too many dirty pages collect, the kernel makes the writing process wait for write-back. The speed then falls from memory speed to disk speed.

**Next follow-up:** What does `O_DIRECT` change?

**Answer:** It skips the page cache for most file systems and moves data between the device and the user buffer. The buffer, offset and length usually need alignment. Databases use it because they have their own cache. It does not replace `fsync`, because the device can still hold data in its own cache and metadata may still be pending.

### 17. Virtual memory

**One-breath answer:** Each process has its own address space. Page tables map virtual pages to physical frames, and the TLB caches recent translations. This gives isolation, sharing and loading on demand.

**Math:** With 4 KiB pages, the low 12 bits are the offset. A 48-bit address leaves 36 bits of page number, and x86-64 splits them into four levels of 9 bits:

$$
48 = 9 + 9 + 9 + 9 + 12
$$

A TLB miss can therefore need up to 4 extra memory reads.

**Intuition:** The program uses apartment numbers, and the office keeps the list of real rooms. The list can change without telling the tenant.

**Next follow-up:** What kinds of page fault exist?

**Answer:** A minor fault only needs a mapping, because the page is already in memory or can be a new zero page. A major fault needs disk I/O. An illegal access ends in `SIGSEGV`.

**Next follow-up:** How does `fork` stay cheap?

**Answer:** Parent and child share the frames as read-only pages. The first write to a page causes a fault, and the kernel copies that one page. This is copy-on-write, and a reflink applies the same idea to disk blocks.

### 18. Processes, threads and a parallel copy

**One-breath answer:** Threads share the address space and the descriptors, while processes are isolated. One file on one disk gains little from threads. Many small files, network storage or fast SSDs can gain from several requests in flight.

**Math:** If a fraction $p$ of the work can overlap and there are $k$ workers, Amdahl's law gives

$$
\text{speedup} = \frac{1}{(1-p) + p/k}
$$

With $p = 0.8$ and $k = 8$, the speedup is about 3.3.

**Intuition:** With many small files, most time goes to waiting for metadata. Several waiters can stand in different lines at once.

**Next follow-up:** How do threads copy parts of one file safely?

**Answer:** They use `pread` and `pwrite` with explicit offsets, because `read` and `write` share one offset. Each thread owns a separate range. One thread sets the final size and metadata after all others finish.

**Next follow-up:** What does `io_uring` add?

**Answer:** The program and the kernel share a submission ring and a completion ring. The program queues many requests and enters the kernel rarely. It helps when many requests can be in flight, and it adds complexity that a simple copy does not need.

**Next follow-up:** How do you limit a parallel tree copy?

**Answer:** I use a bounded queue with a fixed number of workers. The bound limits memory and open descriptors, and it slows the directory reader when the copies fall behind.

## Part C: C++ follow-ups

### 19. RAII

**One-breath answer:** RAII ties a resource to the lifetime of an object. The constructor takes ownership and the destructor releases it. The release then happens on every exit path, including an early return or an exception.

**Math:** With $r$ resources and $e$ exit points, manual cleanup needs up to $r \cdot e$ release statements. RAII needs $r$ destructors, whatever $e$ is.

**Intuition:** A hotel door that locks itself is safer than a sign that asks guests to lock it.

**Next follow-up:** Why does `Fd` have `close_checked` when the destructor already closes?

**Answer:** A destructor should not throw, so it cannot report a failed `close`. The success path calls `close_checked` and sees the error. The destructor covers only the failure paths.

**Next follow-up:** Does RAII protect you from a crash?

**Answer:** No. `SIGKILL`, `_exit` and a power loss run no destructors. The kernel closes the descriptors when the process dies, but the temporary file stays. Linux offers `O_TMPFILE`, which creates a file without a name, and `linkat` gives it one later. `linkat` cannot replace an existing name, so an overwrite still needs a rename.

### 20. Move semantics and the rule of five

**One-breath answer:** A class that owns a resource must define what copying and moving mean. `Fd` deletes the copy operations, because two owners would close the same number twice. Its move operations transfer the number and leave $-1$ behind.

**Math:** Moving a `std::vector` copies three pointers, which is $O(1)$. Copying it touches all $n$ elements, which is $O(n)$.

**Intuition:** A copy makes a second house key. A move hands over the only key.

**Next follow-up:** What does `std::move` do at run time?

**Answer:** Nothing by itself. It is a cast to an rvalue reference, which lets overload resolution choose the move constructor. The moved-from object stays valid, and standard library types leave it in an unspecified state.

**Next follow-up:** Why mark the move constructor `noexcept`?

**Answer:** `std::vector` moves elements during growth only if the move cannot throw or if the type cannot be copied. Otherwise it copies them to keep its strong guarantee.

**Next follow-up:** What is the rule of zero?

**Answer:** Most classes should declare none of the five special functions. They hold members such as `std::vector` or `Fd` that already manage themselves.

### 21. Smart pointers

**One-breath answer:** `unique_ptr` has one owner and costs the same as a raw pointer with the default deleter. `shared_ptr` counts owners in a control block. `weak_ptr` observes without keeping the object alive, and it breaks cycles.

**Math:** On a typical 64-bit system, `unique_ptr` takes 8 bytes and `shared_ptr` takes 16 bytes, which hold an object pointer and a control-block pointer. The object dies when

$$
\text{strong count} = 0
$$

The control block lives until the weak count is also 0.

**Intuition:** `unique_ptr` is a personal ticket. `shared_ptr` is a room light that the last person switches off.

**Next follow-up:** Is `shared_ptr` thread-safe?

**Answer:** The counter updates are atomic, so separate copies in separate threads are safe. The object itself is not protected. Two threads that change the same `shared_ptr` variable also need a lock or `std::atomic<std::shared_ptr>` from C++20.

**Next follow-up:** Why prefer `make_shared`?

**Answer:** It makes one allocation for the object and the control block, which improves locality. The cost is that the memory stays allocated while any `weak_ptr` remains.

**Next follow-up:** Can `unique_ptr` manage a file?

**Answer:** Yes, for a `FILE*` with a deleter that calls `fclose`. A descriptor is an integer and not a pointer, so a small class such as `Fd` is clearer.

### 22. Virtual functions and object layout

**One-breath answer:** In common compilers, a class with virtual functions has one table of function pointers, and each object stores a hidden pointer to it. A virtual call loads that pointer, loads the function address and jumps to it. The larger cost is often that the compiler cannot inline the call.

**Math:** Alignment adds padding. On a typical 64-bit system, `struct { char a; int b; char c; }` takes

$$
1 + 3 + 4 + 1 + 3 = 12 \text{ bytes}
$$

The order `int, char, char` takes 8 bytes. One virtual function adds an 8-byte pointer per object.

**Intuition:** The hidden pointer is a card that says which instruction manual this object uses.

**Next follow-up:** Why should a base class have a virtual destructor?

**Answer:** Deleting a derived object through a base pointer is undefined behavior when the base destructor is not virtual. In practice, the derived part is often not cleaned up.

**Next follow-up:** Can a constructor call a virtual function?

**Answer:** It can, but the call reaches the version of the class under construction. The derived part does not exist yet.

### 23. Memory areas and allocation

**One-breath answer:** The stack holds local variables and return addresses, and it grows and shrinks with calls. The heap holds memory with a lifetime that I control. Static data lives for the whole program. The copy buffer goes on the heap, because a large local array can overflow the stack.

**Math:** The default main-thread stack on Linux is often 8 MiB. When a `vector` doubles its capacity, the total number of moves for $n$ insertions is at most

$$
1 + 2 + 4 + \dots < 2n
$$

Each insertion is therefore $O(1)$ on average.

**Intuition:** The stack is a pile of trays, and only the top one can go. The heap is a warehouse that needs a record of every shelf.

**Next follow-up:** What does `malloc` do under the surface?

**Answer:** The allocator serves small requests from lists of free blocks that it already holds. It asks the kernel for more memory with `brk` or `mmap`. New pages usually get physical frames only at the first touch.

**Next follow-up:** How do `new` and `malloc` differ?

**Answer:** `new` allocates and then runs the constructor, and it throws `std::bad_alloc` on failure. `malloc` returns raw memory or a null pointer. Each one needs its own matching release function.

### 24. Exceptions and error handling

**One-breath answer:** I throw `std::system_error` in the helpers and catch it in `main`. The error carries the number and the context. The destructors clean up while the stack unwinds.

**Math:** The strong guarantee says that a failed operation leaves the visible state unchanged:

$$
\text{fail} \Rightarrow \text{state}_{after} = \text{state}_{before}
$$

Before the rename, the target is untouched, so the sample gives this guarantee for the target content. If only the last folder `fsync` fails, the new file is already in place and the tool still reports an error.

**Intuition:** Do all risky work on the side, and finish with one step that either happens or does not.

**Next follow-up:** What are the other guarantees?

**Answer:** The basic guarantee says that nothing leaks and the objects stay valid. The no-throw guarantee says that the operation cannot fail, and destructors and swaps should give it.

**Next follow-up:** What happens if a destructor throws during unwinding?

**Answer:** The program calls `std::terminate`. Destructors are `noexcept` by default since C++11, so an exception that leaves one ends the program even without unwinding.

### 25. Undefined behavior

**One-breath answer:** Undefined behavior means that the standard places no limits on the result. The compiler assumes that it never happens and optimizes on that basis. Common cases are out-of-range access, use after free, signed overflow, data races and access through an unrelated pointer type.

**Math:** For a signed 32-bit `int`, $2^{31} - 1 + 1$ is undefined. For an unsigned 32-bit value, arithmetic is defined modulo $2^{32}$. This matters in `n -= w`: a mistake that makes `w` larger than `n` wraps the unsigned `n` to a huge value.

**Intuition:** A contract says what happens if you follow it. It says nothing about the result when you break it.

**Next follow-up:** How do you find such bugs?

**Answer:** I compile with warnings and run tests with AddressSanitizer and UndefinedBehaviorSanitizer. ThreadSanitizer finds data races in a separate build. A fuzzer helps with parsers.

**Next follow-up:** How do you read an integer from a byte buffer?

**Answer:** I use `std::memcpy` into an integer variable. A `reinterpret_cast` can break the alignment and aliasing rules. Compilers normally turn the small `memcpy` into one load.

### 26. Atomics and the standard library copy

**One-breath answer:** A data race happens when two threads access one location, at least one writes, and nothing orders them. A mutex or an atomic gives that order. A release store publishes earlier writes, and an acquire load that reads the stored value sees them.

**Math:** The rule is a chain of ordering:

$$
\text{write data} \rightarrow \text{store}_{rel}(f) \rightarrow \text{load}_{acq}(f) \rightarrow \text{read data}
$$

**Intuition:** The flag is a seal on a parcel. When you see the seal, everything packed before it is inside.

**Next follow-up:** Does `volatile` make a variable thread-safe?

**Answer:** No. It stops the compiler from removing accesses, which device memory needs. It gives no atomicity and no ordering between threads.

**Next follow-up:** Why not call `std::filesystem::copy_file`?

**Answer:** In real C++17 code, I would start there. It handles the byte copy and offers overwrite options. It makes no promise about crash safety, owner or timestamps, so those needs still lead to the system calls.

## Rapid-fire questions

1. **What does `read` return at the end of a file?** It returns 0. An error returns $-1$.
2. **What is an inode?** It is the record of a file's metadata and data location. It does not hold the name.
3. **Where is the file name stored?** The name is stored in the directory entry, which maps it to an inode number.
4. **When is deleted data really freed?** It is freed when the link count is 0 and no process holds the file open.
5. **What does `O_TRUNC` do?** It sets an existing file's length to 0 when the file is opened.
6. **Why not use `access` before `open`?** The answer can be out of date, and `access` checks the real user ID. I open the file and handle the error.
7. **How do `fsync` and `fdatasync` differ?** `fdatasync` skips metadata that is not needed to read the data back, such as the modification time.
8. **Can a hard link cross file systems?** No. It refers to an inode number, which has meaning only inside one file system.
9. **Can you hard link a directory on Linux?** No. The kernel refuses, because the tree could then contain loops.
10. **What does the umask do?** It removes permission bits from newly created files. It never adds bits.
11. **What does the execute bit mean on a directory?** It allows a process to pass through the directory and reach its entries.
12. **What does `cp -a` do?** It copies recursively, keeps links and keeps all attributes that it can.
13. **How does `mv` work across file systems?** It copies the file and then deletes the source, because `rename` fails with `EXDEV`.
14. **Which signal does writing to a closed pipe raise?** It raises `SIGPIPE`. If the signal is ignored, `write` fails with `EPIPE`.
15. **What does `SA_RESTART` do?** It restarts many interrupted calls automatically. Some calls still return `EINTR`, so the loop remains necessary.
16. **How do `lseek` and `pread` differ?** `lseek` changes the shared offset. `pread` takes its own offset and leaves the shared one alone.
17. **Which tool shows the system calls of a process?** `strace` shows them, and `strace -c` counts them.
18. **What does `explicit` prevent on a constructor?** It prevents silent conversions, such as an `int` becoming an `Fd`.
19. **In which order are members destroyed?** They are destroyed in the reverse of the order in which they are declared.
20. **What is the difference between `vector::reserve` and `resize`?** `reserve` changes the capacity only. `resize` changes the size and creates elements.
21. **What is iterator invalidation?** An operation such as vector growth moves the elements, so old iterators and pointers no longer work.
22. **What does `static` mean for a function in a `.cpp` file?** It gives the function internal linkage, so other files cannot see it.

## Mistakes that cost points

- The candidate ignores the return value of `write` or assumes that it wrote everything.
- The candidate truncates the target before the same-file check.
- The candidate says that `rename` alone makes the data survive a power loss.
- The candidate places the temporary file in `/tmp`, where the rename may fail with `EXDEV`.
- The candidate claims that `mmap` is always faster, or that one method always wins.
- The candidate describes the rename method as what GNU `cp` does by default.
- The candidate reads the whole file into memory.
- The candidate starts with rare features and never finishes the basic loop.
