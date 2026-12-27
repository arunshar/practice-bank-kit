// w013: Count 16-bit values without a hash table (C++17).
#pragma once

#include <cstddef>
#include <cstdint>
#include <stdexcept>
#include <vector>

struct ValueCount {
    std::uint16_t value;
    std::size_t count;
};

// Returns one entry per value that occurs, in ascending order of value.
// The caller must make sure that nums points to at least n readable items.
inline std::vector<ValueCount> count_values(const std::uint16_t* nums, std::size_t n) {
    if (nums == nullptr && n > 0) {
        throw std::invalid_argument("nums is null but n is positive");
    }

    constexpr std::size_t kValueLimit = std::size_t{1} << 16;

    // The vector keeps the table on the heap. Every slot starts at 0.
    std::vector<std::size_t> counts(kValueLimit);
    for (std::size_t i = 0; i < n; ++i) {
        ++counts[nums[i]];  // A uint16_t index cannot leave the table.
    }

    // The loop variable is wider than 16 bits. A uint16_t would wrap from
    // 65535 to 0, and the loop would never end.
    std::vector<ValueCount> result;
    for (std::size_t value = 0; value < kValueLimit; ++value) {
        if (counts[value] != 0) {
            result.push_back({static_cast<std::uint16_t>(value), counts[value]});
        }
    }
    return result;
}
