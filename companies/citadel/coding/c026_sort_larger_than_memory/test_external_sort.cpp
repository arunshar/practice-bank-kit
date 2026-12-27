// Build and run:
//   c++ -std=c++17 -Wall -Wextra test_external_sort.cpp -o "$TMPDIR/c026" && "$TMPDIR/c026" "$TMPDIR"
#include "external_sort.hpp"

#include <cstdint>
#include <iostream>
#include <limits>
#include <random>

using extsort::sortFile;
using extsort::sortWithLimit;
using extsort::Value;
namespace fs = std::filesystem;

static int failures = 0;

static void check(bool ok, const std::string& name) {
    if (!ok) {
        ++failures;
        std::cout << "FAIL " << name << '\n';
    }
}

template <typename Action>
static bool rejects(Action action) {
    try {
        action();
    } catch (const std::invalid_argument&) {
        return true;
    }
    return false;
}

static void writeText(const fs::path& path, const std::string& text) { std::ofstream(path) << text; }

static std::vector<Value> readAll(const fs::path& path) {
    std::ifstream in(path);
    std::vector<Value> values;
    for (Value value; in >> value;) values.push_back(value);
    return values;
}

int main(int argc, char** argv) {
    const fs::path folder = fs::path(argc > 1 ? argv[1] : ".") / "c026_cpp_test";
    fs::remove_all(folder);
    fs::create_directories(folder);
    const fs::path in = folder / "in.txt", out = folder / "out.txt";

    const std::vector<Value> sample{5, 1, 9, 2, 8, 3, 7, 4}, sorted{1, 2, 3, 4, 5, 7, 8, 9};
    check(sortWithLimit(sample, 3) == sorted, "source example");
    check(sortWithLimit({}, 1).empty(), "empty");
    check(sortWithLimit(sample, std::numeric_limits<std::size_t>::max()) == sorted, "huge m");
    check(rejects([&] { sortWithLimit(sample, 0); }), "m = 0");

    writeText(in, "5 1 9\n2 8 3 7 4");
    sortFile(in, out, 3);
    check(readAll(out) == sorted, "file example");
    writeText(in, "");
    sortFile(in, out, 2);
    check(fs::exists(out) && readAll(out).empty(), "empty file");
    for (const char* bad : {"1\nx\n", "1 2 3 4x", "-", "1 -", "1 +", "1.5", "1 99999999999999999999"}) {
        writeText(in, bad);
        check(rejects([&] { sortFile(in, out, 2); }), std::string("bad text ") + bad);
    }
    check(rejects([&] { sortFile(in, out, 1); }), "file m = 1");
    check(rejects([&] { sortFile(in, out, 2, 2); }), "maxOpen = 2");

    std::mt19937 rng(26);
    for (int trial = 0; trial < 200; ++trial) {
        std::vector<Value> values(rng() % 60);
        std::string text;
        for (Value& value : values) {
            value = static_cast<Value>(rng() % 41) - 20;
            text += std::to_string(value) + "\n";
        }
        std::vector<Value> expected = values;
        std::sort(expected.begin(), expected.end());
        check(sortWithLimit(values, 1 + rng() % 12) == expected, "random simulation");
        writeText(in, text);
        sortFile(in, out, 2 + rng() % 10, 3 + rng() % 5);
        check(readAll(out) == expected, "random files");
    }
    check(std::distance(fs::directory_iterator(folder), fs::directory_iterator()) == 2, "no leftovers");
    fs::remove_all(folder);
    std::cout << (failures ? "FAILED\n" : "all C++ checks passed\n");
    return failures ? 1 : 0;
}
