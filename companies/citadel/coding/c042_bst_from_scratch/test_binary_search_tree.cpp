// Build and run from this folder. The small stack shows that teardown does not recurse.
//   c++ -std=c++17 -Wall -Wextra -O2 test_binary_search_tree.cpp -o "$TMPDIR/bst_test"
//   (ulimit -s 512; "$TMPDIR/bst_test")
#include "binary_search_tree.hpp"

#include <iostream>
#include <random>
#include <set>
#include <string>

static int checks = 0;
static int failures = 0;

static void expect(bool ok, const char* what) {
    ++checks;
    if (!ok) {
        ++failures;
        std::cout << "FAILED: " << what << "\n";
    }
}

int main() {
    using Values = std::vector<int>;
    BinarySearchTree<int> tree;
    expect(!tree.search(1) && !tree.erase(1) && tree.size() == 0, "empty tree");
    for (int v : {50, 30, 70, 20, 40, 60, 80}) expect(tree.insert(v), "insert");
    expect(!tree.insert(40) && tree.size() == 7, "repeated value");
    expect(tree.search(60) && !tree.search(65), "search");
    expect(tree.erase(20) && tree.erase(30) && tree.erase(50), "three delete cases");
    expect(!tree.erase(50), "delete a missing value");
    expect(tree.to_vector() == Values({40, 60, 70, 80}), "contents after deletes");

    BinarySearchTree<int> moved(std::move(tree));
    expect(moved.size() == 4 && tree.size() == 0 && !tree.search(40), "move constructor");
    expect(tree.insert(1) && tree.size() == 1, "a moved-from tree works again");
    tree = std::move(moved);
    expect(tree.to_vector() == Values({40, 60, 70, 80}), "move assignment");

    BinarySearchTree<std::string> words;
    for (const char* w : {"m", "c", "x", "p", "z"}) words.insert(w);
    expect(words.erase("m") && !words.search("m") && words.search("p"), "string values");

    std::mt19937 rng(42);
    for (int span : {8, 60, 400}) {
        BinarySearchTree<int> t;
        std::set<int> model;
        for (int i = 0; i < 4000; ++i) {
            const int v = static_cast<int>(rng() % static_cast<unsigned>(span)) - span / 2;
            switch (rng() % 3) {
                case 0: expect(t.insert(v) == model.insert(v).second, "random insert"); break;
                case 1: expect(t.erase(v) == (model.erase(v) == 1), "random erase"); break;
                default: expect(t.search(v) == (model.count(v) == 1), "random search");
            }
            expect(t.size() == model.size(), "random size");
            if (i % 50 == 0)
                expect(t.to_vector() == Values(model.begin(), model.end()), "random contents");
        }
    }

    for (int sign : {1, -1}) {
        BinarySearchTree<int> deep;
        for (int i = 0; i < 20000; ++i) deep.insert(sign * i);
        expect(deep.size() == 20000, "deep tree");
    }  // the destructor runs here

    std::cout << checks << " checks, " << failures << " failures\n";
    return failures == 0 ? 0 : 1;
}
