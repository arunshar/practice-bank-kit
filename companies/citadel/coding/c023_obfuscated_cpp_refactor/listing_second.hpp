// A second practice stand-in for root_node, written for this bank. It uses the
// kinds of tricks and names that the fuller report lists. It is not the code
// from the reported interview. Values must lie in 0..1,000,000,000.
#pragma once

#include <algorithm>
#include <cmath>
#include <iterator>
#include <limits>
#include <vector>

namespace second_listing {

inline int root_node(std::vector<int> output) {
    constexpr int kWidth = std::numeric_limits<int>::digits;
    constexpr int kStep = kWidth / kWidth;
    int leaf = kWidth - kWidth;
    for (auto node = output.begin(); node != output.end(); ++node) {
        auto vertex = std::find_if(node, output.end(), [node](int edge) {
            return (static_cast<unsigned>(edge - *node) >> kWidth) != 0u;
        });
        for (int edge = 0; edge < std::distance(node, vertex); ++edge) {
            int gap = *(node + edge) - static_cast<int>(std::pow(*node, kStep));
            leaf ^= (leaf ^ gap) & -static_cast<int>(static_cast<unsigned>(leaf - gap) >> kWidth);
        }
    }
    for (int ff = 0; ff <= leaf / std::max(ff, kStep); ++ff) {
        if (ff * ff == leaf) {
            return ff * ff;
        }
    }
    return leaf;
}

}  // namespace second_listing
