// Build from this folder and run:
//   c++ -std=c++17 -Wall -Wextra test_value_counts.cpp -o "$TMPDIR/w013" && "$TMPDIR/w013"
#include "value_counts.hpp"

#include <algorithm>
#include <iostream>
#include <random>
#include <utility>

using Pairs = std::vector<std::pair<std::uint16_t, std::size_t>>;

static int failures = 0;

static void check(bool ok, const char* name) {
    std::cout << (ok ? "ok   " : "FAIL ") << name << "\n";
    if (!ok) ++failures;
}

static Pairs run(const std::uint16_t* nums, std::size_t n) {
    Pairs pairs;
    for (const ValueCount& item : count_values(nums, n)) {
        pairs.emplace_back(item.value, item.count);
    }
    return pairs;
}

// Sorts a copy and measures runs, so it shares no logic with the solution.
static Pairs by_sorting(std::vector<std::uint16_t> nums) {
    std::sort(nums.begin(), nums.end());
    Pairs pairs;
    for (std::uint16_t value : nums) {
        if (pairs.empty() || pairs.back().first != value) pairs.emplace_back(value, 0);
        ++pairs.back().second;
    }
    return pairs;
}

int main() {
    const std::uint16_t source[] = {5, 1, 5, 65535, 1, 0, 5, 65535};
    check(run(source, 8) == Pairs{{0, 1}, {1, 2}, {5, 3}, {65535, 2}}, "source example");
    check(run(source, 3) == Pairs{{1, 1}, {5, 2}}, "reads only n items");
    check(run(source, 0).empty(), "n is 0");
    check(run(nullptr, 0).empty(), "null pointer with n = 0");

    bool threw = false;
    try {
        count_values(nullptr, 1);
    } catch (const std::invalid_argument&) {
        threw = true;
    }
    check(threw, "null pointer with n = 1");

    const std::vector<std::uint16_t> many(65536, 8);
    check(run(many.data(), many.size()) == Pairs{{8, 65536}}, "count above 65535");

    std::mt19937 rng(13);
    bool same = true;
    for (int round = 0; round < 50; ++round) {
        const unsigned span = round % 2 == 0 ? 10u : 65536u;
        std::vector<std::uint16_t> nums(rng() % 500);
        for (auto& x : nums) x = static_cast<std::uint16_t>(rng() % span);
        same = same && run(nums.data(), nums.size()) == by_sorting(nums);
    }
    check(same, "random against sorting");

    return failures == 0 ? 0 : 1;
}
