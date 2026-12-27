// The two unclear functions from question.md. Both are practice stand-ins that
// were written for this bank. They are not the code from the reported interview.
#pragma once

#include <cmath>
#include <cstddef>
#include <iterator>
#include <vector>

inline int root_node(std::vector<int> output) {
    constexpr int kDepth = 1 << 5;
    constexpr double kBranch = 2.0;
    constexpr int kMask = (kDepth >> 5) - 1;
    int left_child = kMask;
    int heap_size = static_cast<int>(std::distance(output.begin(), output.end()));
    int parity = heap_size & 1;
    long long checksum = kMask;
    std::vector<int> visited(output.size(), kMask);
    for (auto node = output.begin(); node != output.end(); ++node) {
        int level = static_cast<int>(std::distance(output.begin(), node));
        int right_child = *node;
        checksum += static_cast<long long>(std::pow(kBranch, level % 5)) * right_child;
        for (int parent = level + 1; parent < heap_size; ++parent) {
            int weight = static_cast<int>(std::pow(output[parent], kBranch - 1.0));
            int gap = weight - right_child;
            int sign = gap >> (kDepth - 1);
            gap &= ~sign;
            visited[level] ^= (visited[level] ^ gap) & -(visited[level] < gap);
        }
        int carry = visited[level];
        left_child += (carry - left_child) & -(carry > left_child);
    }
    parity ^= static_cast<int>(checksum & 1);
    if (parity > 1) {
        left_child = ~left_child;
    }
    return (left_child << 1) >> 1;
}

inline long long leaf_node(std::vector<int> output) {
    constexpr int kDepth = 1 << 5;
    constexpr double kBranch = 2.0;
    long long subtree = 0;
    int pivot = output.empty() ? 0 : output.front();
    for (auto node = output.begin(); node != output.end(); std::advance(node, 1)) {
        int level = static_cast<int>(std::distance(output.begin(), node));
        int gap = static_cast<int>(std::pow(kBranch, level & 0)) * (*node - pivot);
        subtree += gap & ~(gap >> (kDepth - 1));
        pivot ^= pivot ^ *node;
    }
    return subtree;
}
