// Build and run: c++ -std=c++17 -Wall -Wextra detection_store_test.cpp -o "$TMPDIR/z001" && "$TMPDIR/z001"
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <random>
#include <vector>

#include "detection_store.hpp"

#define CHECK(condition)                                           \
    do {                                                           \
        if (!(condition)) {                                        \
            std::fprintf(stderr, "failed at line %d\n", __LINE__); \
            std::exit(1);                                          \
        }                                                          \
    } while (0)

int main() {
    const std::uint64_t top = std::numeric_limits<std::uint64_t>::max();
    {
        DetectionStore store;
        CHECK(store.GetNext() == nullptr);
        store.Put({"a", 3, "low"});
        store.Put({"b", 9, "high"});
        CHECK(store.GetNext()->data == "high");
        CHECK(store.GetNext()->data == "low");
        CHECK(store.GetNext() == nullptr);
        store.Put({"a", 5, "old"});
        store.Put({"b", 5, "x"});
        store.Put({"a", 5, "new"});
        CHECK(store.GetNext()->unique_id == "b");
        CHECK(store.GetNext()->data == "new");
        CHECK(store.GetNext() == nullptr);
        store.Put({"low", top - 1, ""});
        store.Put({"top", top, ""});
        store.Put({"zero", 0, ""});
        CHECK(store.GetNext()->unique_id == "top");
        CHECK(store.GetNext()->unique_id == "low");
        CHECK(store.GetNext()->unique_id == "zero");
        bool threw = false;
        try {
            store.Put({"", 1, ""});
        } catch (const std::invalid_argument&) {
            threw = true;
        }
        CHECK(threw);
        CHECK(store.GetNext() == nullptr);
    }
    // Seeded random test against a plain vector kept in put order.
    std::mt19937 rng(7);
    for (int round = 0; round < 300; ++round) {
        DetectionStore store;
        std::vector<Detection> brute;
        for (int step = 0; step < 100; ++step) {
            if (rng() % 3 != 0) {
                Detection record{std::to_string(rng() % 12), rng() % 4, std::to_string(step)};
                brute.erase(std::remove_if(brute.begin(), brute.end(),
                                           [&](const Detection& d) { return d.unique_id == record.unique_id; }),
                            brute.end());
                brute.push_back(record);
                store.Put(record);
            } else {
                auto got = store.GetNext();
                if (brute.empty()) {
                    CHECK(got == nullptr);
                    continue;
                }
                auto best = std::max_element(brute.begin(), brute.end(), [](const Detection& a, const Detection& b) {
                    return a.risk_score < b.risk_score;
                });
                CHECK(got != nullptr && got->unique_id == best->unique_id && got->data == best->data);
                brute.erase(best);
            }
        }
    }
    std::puts("C++ tests passed");
    return 0;
}
