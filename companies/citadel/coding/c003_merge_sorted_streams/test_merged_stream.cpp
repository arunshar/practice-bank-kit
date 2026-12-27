// Build and run (see solution.md):
//   c++ -std=c++17 -Wall -Wextra test_merged_stream.cpp -o "$TMPDIR/c003" && "$TMPDIR/c003"
#include "merged_stream.hpp"

#include <algorithm>
#include <iostream>
#include <random>

static int failures = 0;
static int checks = 0;
#define CHECK(condition)                                                        \
    do {                                                                        \
        ++checks;                                                               \
        if (!(condition)) {                                                     \
            ++failures;                                                         \
            std::cerr << "line " << __LINE__ << " failed: " #condition "\n";    \
        }                                                                       \
    } while (0)

template <class Error, class Action>
bool throws(Action action) {
    try {
        action();
    } catch (const Error&) {
        return true;
    }
    return false;
}

static StreamPtr make(Array values) {
    return std::make_shared<ArrayStream>(std::make_shared<const Array>(std::move(values)));
}

static Array drain(Stream& stream) {
    Array out;
    while (stream.hasNext()) out.push_back(stream.next());
    return out;
}

static Array merge(const std::vector<Array>& lists) {
    std::vector<StreamPtr> streams;
    for (const Array& list : lists) streams.push_back(make(list));
    MergedStream merged(std::move(streams));
    return drain(merged);
}

int main() {
    CHECK((merge({{1, 4, 9}, {2, 4}, {}, {0, 10}}) == Array{0, 1, 2, 4, 4, 9, 10}));
    CHECK(merge({}).empty());
    CHECK(merge({{}, {}}).empty());

    MergedStream merged({make({5, 7}), make({6})});
    CHECK(merged.peek() == 5 && merged.peek() == 5 && merged.next() == 5);
    CHECK(merged.next() == 6 && merged.next() == 7 && !merged.hasNext());
    CHECK(throws<std::out_of_range>([&] { merged.peek(); }));
    CHECK(throws<std::out_of_range>([&] { merged.next(); }));

    CHECK(throws<std::invalid_argument>([] { merge({{2, 1}}); }));
    CHECK(throws<std::invalid_argument>([] { MergedStream bad({nullptr}); }));
    CHECK(throws<std::invalid_argument>([] { ArrayStream bad(nullptr); }));
    StreamPtr twice = make({1});
    CHECK(throws<std::invalid_argument>([&] { MergedStream bad({twice, twice}); }));

    // Ownership: a copy adds an owner, and a move hands the same ownership over.
    ArrayPtr data = std::make_shared<const Array>(Array{1, 2});
    CHECK(data.use_count() == 1);
    {
        ArrayStream copied(data);
        CHECK(data.use_count() == 2);
    }
    CHECK(data.use_count() == 1);
    ArrayStream moved(std::move(data));
    CHECK(data == nullptr);
    CHECK((drain(moved) == Array{1, 2}));

    std::mt19937 rng(3);
    for (int round = 0; round < 500; ++round) {
        std::vector<Array> lists(rng() % 7);
        Array expected;
        for (Array& list : lists) {
            list.resize(rng() % 8);
            for (Value& value : list) value = static_cast<Value>(rng() % 19) - 9;
            std::sort(list.begin(), list.end());
            expected.insert(expected.end(), list.begin(), list.end());
        }
        std::sort(expected.begin(), expected.end());
        CHECK(merge(lists) == expected);
    }

    std::cout << checks - failures << " of " << checks << " checks passed\n";
    return failures == 0 ? 0 : 1;
}
