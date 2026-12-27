// c008 in C++17: print the lines of a file from last to first, and the last n.
// Build: c++ -std=c++17 -O2 -Wall -Wextra tac.cpp -o tac
// The rules match question.md: every printed line ends with exactly one '\n'.

#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

constexpr std::size_t kDefaultBufferSize = std::size_t{1} << 20;

// A file opened for random access. It never holds file content itself.
class FileReader {
public:
    explicit FileReader(const std::string& path) : in_(path, std::ios::binary) {
        if (!in_) throw std::runtime_error("cannot open " + path);
        in_.seekg(0, std::ios::end);  // Move the read position to the end.
        size_ = in_.tellg();          // The position now equals the size.
        if (!in_ || size_ < 0) throw std::runtime_error("cannot seek in " + path);
    }

    std::streamoff size() const { return size_; }

    // Fill dst with exactly count bytes that start at offset.
    void read_at(std::streamoff offset, char* dst, std::streamsize count) {
        in_.seekg(offset, std::ios::beg);
        in_.read(dst, count);
        if (in_.gcount() != count) throw std::runtime_error("short read");
    }

    // The end of the last line, without its newline if it has one.
    std::streamoff content_end() {
        if (size_ == 0) return 0;
        char last = 0;
        read_at(size_ - 1, &last, 1);
        return last == '\n' ? size_ - 1 : size_;
    }

private:
    std::ifstream in_;
    std::streamoff size_ = 0;
};

inline void check_buffer(std::size_t buffer_size) {
    if (buffer_size == 0) throw std::invalid_argument("buffer_size must be >= 1");
}

// Return the index of the last '\n' in data[0, end), or -1.
inline std::ptrdiff_t rfind_newline(const char* data, std::ptrdiff_t end) {
    while (end > 0) {
        if (data[--end] == '\n') return end;
    }
    return -1;
}

inline void copy_range(FileReader& file, std::ostream& out, std::streamoff start,
                       std::streamoff end, std::vector<char>& buffer) {
    while (start < end) {
        const auto count = std::min<std::streamoff>(
            static_cast<std::streamoff>(buffer.size()), end - start);
        file.read_at(start, buffer.data(), count);
        out.write(buffer.data(), count);
        start += count;
    }
}

// Two fixed buffers: one scans backwards, one copies the tail of long lines.
inline void print_reversed(const std::string& path, std::ostream& out,
                           std::size_t buffer_size = kDefaultBufferSize) {
    check_buffer(buffer_size);
    FileReader file(path);
    if (file.size() == 0) return;

    std::vector<char> scan(buffer_size), copy(buffer_size);
    std::streamoff line_end = file.content_end();
    std::streamoff block_end = line_end;

    while (block_end > 0) {
        const auto length = std::min<std::streamoff>(
            static_cast<std::streamoff>(buffer_size), block_end);
        const std::streamoff block_start = block_end - length;
        file.read_at(block_start, scan.data(), length);

        // Write the line that starts at scan[first] and ends at line_end.
        const auto emit = [&](std::ptrdiff_t first) {
            const std::streamoff last = std::min(line_end, block_end) - block_start;
            out.write(scan.data() + first, last - first);
            copy_range(file, out, block_end, line_end, copy);
            out.put('\n');
        };

        std::ptrdiff_t cut = length;
        for (std::ptrdiff_t at; (at = rfind_newline(scan.data(), cut)) != -1; cut = at) {
            emit(at + 1);
            line_end = block_start + at;
        }
        if (block_start == 0) {  // The first line has no newline before it.
            emit(0);
            return;
        }
        block_end = block_start;
    }
    out.put('\n');  // Only the file "\n" gets here.
}

inline void print_last_lines(const std::string& path, std::uint64_t n, std::ostream& out,
                             std::size_t buffer_size = kDefaultBufferSize) {
    check_buffer(buffer_size);
    FileReader file(path);
    if (file.size() == 0 || n == 0) return;

    std::vector<char> buffer(buffer_size);
    const std::streamoff content_end = file.content_end();
    std::streamoff start = 0, block_end = content_end;
    while (block_end > 0 && n > 0) {
        const auto length = std::min<std::streamoff>(
            static_cast<std::streamoff>(buffer_size), block_end);
        const std::streamoff block_start = block_end - length;
        file.read_at(block_start, buffer.data(), length);
        std::ptrdiff_t at = length;
        while (n > 0 && (at = rfind_newline(buffer.data(), at)) != -1) {
            if (--n == 0) start = block_start + at + 1;
        }
        block_end = block_start;
    }
    copy_range(file, out, start, content_end, buffer);
    out.put('\n');
}

// The mmap version. The kernel pages the file in and out on demand.
inline void print_reversed_mapped(const std::string& path, std::ostream& out) {
    struct Descriptor {
        int fd;
        ~Descriptor() { if (fd >= 0) ::close(fd); }
    } file{::open(path.c_str(), O_RDONLY)};
    if (file.fd < 0) throw std::runtime_error("cannot open " + path);
    struct stat info {};
    if (::fstat(file.fd, &info) != 0) throw std::runtime_error("cannot stat " + path);
    if (info.st_size == 0) return;  // mmap rejects a length of zero.

    const auto size = static_cast<std::size_t>(info.st_size);
    void* const address = ::mmap(nullptr, size, PROT_READ, MAP_PRIVATE, file.fd, 0);
    if (address == MAP_FAILED) throw std::runtime_error("cannot map " + path);
    struct Mapping {
        void* address;
        std::size_t size;
        ~Mapping() { ::munmap(address, size); }
    } mapping{address, size};

    const char* const data = static_cast<const char*>(address);
    std::ptrdiff_t line_end = static_cast<std::ptrdiff_t>(size);
    if (data[line_end - 1] == '\n') --line_end;
    for (;;) {
        const std::ptrdiff_t at = rfind_newline(data, line_end);
        out.write(data + at + 1, line_end - at - 1);
        out.put('\n');
        if (at == -1) return;
        line_end = at;
    }
}

#ifndef TAC_NO_MAIN
int main(int argc, char** argv) {
    if (argc != 2) {
        std::cerr << "usage: tac FILE\n";
        return 2;
    }
    try {
        std::ios::sync_with_stdio(false);
        print_reversed(argv[1], std::cout);
        std::cout.flush();
        return std::cout ? 0 : 1;
    } catch (const std::exception& error) {
        std::cerr << "tac: " << error.what() << '\n';
        return 1;
    }
}
#endif
