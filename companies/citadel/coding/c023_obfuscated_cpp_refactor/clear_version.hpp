// Clear C++17 rewrites of the two functions in listing.hpp.
// Prices must lie in 0..1,000,000,000, which is the range stated in question.md.
#pragma once

#include <algorithm>
#include <cstddef>
#include <vector>

// Best profit from buying once and selling once on a later day, or 0.
inline int max_single_trade_profit(const std::vector<int>& prices) {
    if (prices.empty()) return 0;
    int lowest = prices.front();
    int best = 0;
    for (int price : prices) {
        best = std::max(best, price - lowest);
        lowest = std::min(lowest, price);
    }
    return best;
}

// Best total profit from any number of trades, holding at most one share.
// The total can pass the 32-bit limit, so it is a long long.
inline long long max_total_profit(const std::vector<int>& prices) {
    long long total = 0;
    for (std::size_t day = 1; day < prices.size(); ++day) {
        total += std::max(0, prices[day] - prices[day - 1]);
    }
    return total;
}
