// Tests for tac.cpp. Run from this folder:
//   c++ -std=c++17 -Wall -Wextra test_tac.cpp -o "$TMPDIR/test_tac"
//   "$TMPDIR/test_tac" "$TMPDIR/tac_input.txt"
// The program overwrites the file named by its argument and then deletes it.

#define TAC_NO_MAIN
#include "tac.cpp"

#include <cstdio>
#include <random>
#include <sstream>

static int failures = 0;
static int checks = 0;

static void expect(const std::string& got, const std::string& want, const char* what) {
    ++checks;
    if (got != want) {
        ++failures;
        std::cerr << "FAIL " << what << ": got [" << got << "] want [" << want << "]\n";
    }
}

static std::vector<std::string> brute_lines(const std::string& data) {
    std::vector<std::string> lines;
    std::string current;
    bool open_line = false;
    for (char c : data) {
        if (c == '\n') {
            lines.push_back(current);
            current.clear();
            open_line = false;
        } else {
            current += c;
            open_line = true;
        }
    }
    if (open_line) lines.push_back(current);
    return lines;
}

static void check_all(const std::string& path, const std::string& data) {
    {
        std::ofstream file(path, std::ios::binary | std::ios::trunc);
        file << data;
    }
    const auto lines = brute_lines(data);
    std::string backwards;
    for (auto it = lines.rbegin(); it != lines.rend(); ++it) backwards += *it + "\n";

    std::ostringstream mapped;
    print_reversed_mapped(path, mapped);
    expect(mapped.str(), backwards, "mapped");
    for (std::size_t size : {1, 2, 3, 5, 8, 4096}) {
        std::ostringstream out;
        print_reversed(path, out, size);
        expect(out.str(), backwards, "reversed");
        for (std::size_t n : {0, 1, 2, 3, 7, 1000}) {
            std::string want;
            for (std::size_t i = lines.size() - std::min(n, lines.size()); i < lines.size(); ++i)
                want += lines[i] + "\n";
            std::ostringstream last;
            print_last_lines(path, n, last, size);
            expect(last.str(), want, "last");
        }
    }
}

template <typename Error, typename Call>
static void expect_throw(Call call, const char* what) {
    ++checks;
    try {
        call();
    } catch (const Error&) {
        return;
    }
    ++failures;
    std::cerr << "FAIL no exception: " << what << '\n';
}

int main(int argc, char** argv) {
    if (argc != 2) {
        std::cerr << "usage: test_tac SCRATCH_FILE\n";
        return 2;
    }
    const std::string path = argv[1];
    for (const char* data : {"red\ngreen\nblue\n", "red\ngreen\nblue", "a\n\nb\n", "\n", "",
                             "\n\n\n", "x", "\na", "a\r\nb\r\n", "a much longer first line\nb"})
        check_all(path, data);

    std::mt19937 rng(8);
    for (int round = 0; round < 200; ++round) {
        std::string data;
        const unsigned length = rng() % 30;
        for (unsigned i = 0; i < length; ++i) data += "ab\nc\n"[rng() % 5];
        check_all(path, data);
    }

    std::ostringstream sink;
    expect_throw<std::invalid_argument>([&] { print_reversed(path, sink, 0); }, "zero buffer");
    expect_throw<std::invalid_argument>([&] { print_last_lines(path, 1, sink, 0); }, "zero buffer");
    std::remove(path.c_str());
    expect_throw<std::runtime_error>([&] { print_reversed(path, sink); }, "missing file");
    expect_throw<std::runtime_error>([&] { print_reversed_mapped(path, sink); }, "missing file");
    std::cout << checks << " checks, " << failures << " failures\n";
    return failures == 0 ? 0 : 1;
}
