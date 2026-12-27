// Compile and run with:
//   c++ -std=c++17 -Wall -Wextra test_word_exists.cpp -o "$TMPDIR/a013" && "$TMPDIR/a013"
#include "word_exists.hpp"

#include <iostream>

static int failures = 0;

static void expect(const Board& board, const std::string& word, bool want) {
    if (word_exists(board, word) != want) {
        std::cout << "FAIL: " << word << "\n";
        ++failures;
    }
}

static void expect_throw(const Board& board, const std::string& word) {
    try {
        word_exists(board, word);
    } catch (const std::invalid_argument&) {
        return;
    }
    std::cout << "FAIL: no exception for word '" << word << "'\n";
    ++failures;
}

int main() {
    const Board note = {"NOTE", "LAST", "PINE"};
    expect({"Q"}, "Q", true);
    expect(note, "NOASTE", true);
    expect(note, "NON", false);
    expect(note, "NA", false);
    expect({"AAB", "ACB"}, "AACAB", true);
    expect({"ABC", "DEF"}, "CD", false);
    expect({"AAA", "AAA", "AAA"}, "AAAAAAAAA", true);
    expect({"AAA", "AAA", "AAA"}, "AAAAAAAAAA", false);
    expect({"XAX", "AAA"}, "AAAA", false);
    expect_throw({}, "A");
    expect_throw({""}, "A");
    expect_throw({"AB", "A"}, "A");
    expect_throw({"A"}, "");
    std::cout << (failures == 0 ? "all C++ checks passed" : "C++ checks failed") << "\n";
    return failures == 0 ? 0 : 1;
}
