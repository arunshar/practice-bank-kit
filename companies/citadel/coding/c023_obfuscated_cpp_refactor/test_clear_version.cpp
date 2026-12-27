// Checks that the clear functions return the same numbers as the listing.
// Build and run:
//   c++ -std=c++17 -O2 -Wall -Wextra test_clear_version.cpp -o "$TMPDIR/c023_test" && "$TMPDIR/c023_test"
#include "clear_version.hpp"
#include "listing.hpp"
#include "listing_second.hpp"

#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>

namespace {

int checks = 0;

void expect_equal(long long got, long long want, const char* what) {
    ++checks;
    if (got != want) {
        std::printf("FAIL %s: got %lld, want %lld\n", what, got, want);
        std::exit(1);
    }
}

void check_case(const std::vector<int>& prices, long long one, long long many) {
    expect_equal(root_node(prices), one, "listing root_node");
    expect_equal(max_single_trade_profit(prices), one, "clear root_node");
    expect_equal(leaf_node(prices), many, "listing leaf_node");
    expect_equal(max_total_profit(prices), many, "clear leaf_node");
    expect_equal(second_listing::root_node(prices), one, "second listing");
}

}  // namespace

int main() {
    const int top = 1000000000;
    check_case({1, 5, 3, 6, 4}, 5, 7);
    check_case({2, 8, 1, 5}, 6, 10);
    check_case({1, 5}, 4, 4);    // the answer is a perfect square
    check_case({1, 10}, 9, 9);   // the answer is a perfect square
    check_case({0, 961000000}, 961000000, 961000000);  // a large square
    check_case({4, 9, 2, 6, 11, 3}, 9, 14);
    check_case({12, 8, 5, 1}, 0, 0);
    check_case({7, 7, 7}, 0, 0);
    check_case({}, 0, 0);
    check_case({6}, 0, 0);
    check_case({3, 10, 1, 5}, 7, 11);
    check_case({0, top, 0, top, 0, top}, top, 3LL * top);
    check_case({top, 0}, 0, 0);
    check_case({2, 9, 0, 6}, 7, 13);
    check_case({20, 3, 11, 1, 8}, 8, 15);

    std::mt19937 rng(23);
    for (int round = 0; round < 20000; ++round) {
        const int limit = round % 2 == 0 ? 6 : top;
        std::uniform_int_distribution<int> length(0, 14);
        std::uniform_int_distribution<int> price(0, limit);
        std::vector<int> prices(static_cast<std::size_t>(length(rng)));
        for (int& p : prices) p = price(rng);
        expect_equal(max_single_trade_profit(prices), root_node(prices), "random root_node");
        expect_equal(max_total_profit(prices), leaf_node(prices), "random leaf_node");
        expect_equal(second_listing::root_node(prices), root_node(prices), "random second listing");
    }
    std::printf("all %d checks passed\n", checks);
    return 0;
}
