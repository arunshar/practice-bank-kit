// c++ -std=c++17 -Wall -Wextra -O2 -pthread spmc_ring_test.cpp -o "$TMPDIR/spmc_test" && "$TMPDIR/spmc_test"
// Add -fsanitize=thread to let ThreadSanitizer check for data races.
#include "spmc_ring.hpp"

#include <deque>
#include <iostream>
#include <memory>
#include <random>
#include <thread>

static int failures = 0;
#define CHECK(x) do { if (!(x)) { ++failures; std::cerr << "line " << __LINE__ << ": " #x "\n"; } } while (0)

void spmc_against_deque() {
    std::mt19937 rng(37);
    for (std::size_t capacity : {1, 2, 3, 5, 8}) {
        SpmcRing<int> ring(capacity);
        std::deque<int> model;
        for (int step = 0; step < 20000; ++step) {
            if (rng() % 100 < 52) {
                const bool fits = model.size() < capacity;
                CHECK(ring.try_push(int(step)) == fits);
                if (fits) model.push_back(step);
            } else {
                int out = -1;
                CHECK(ring.try_pop(out) == !model.empty());
                if (!model.empty()) {
                    CHECK(out == model.front());
                    model.pop_front();
                }
            }
        }
    }
}

void broadcast_against_deques() {
    std::mt19937 rng(38);
    for (std::size_t capacity : {1, 2, 3, 5}) {
        BroadcastRing<int> ring(capacity, 3);
        std::vector<std::deque<int>> model(3);
        for (int step = 0; step < 20000; ++step) {
            const std::size_t who = rng() % 4;
            if (who == 3) {
                bool fits = true;
                for (auto& q : model) fits = fits && q.size() < capacity;
                CHECK(ring.try_push(step) == fits);
                if (fits) for (auto& q : model) q.push_back(step);
            } else {
                int out = -1;
                CHECK(ring.try_pop(who, out) == !model[who].empty());
                if (!model[who].empty()) {
                    CHECK(out == model[who].front());
                    model[who].pop_front();
                }
            }
        }
    }
}

// Every item must reach exactly one consumer, and each consumer sees rising values.
void check_partition(const std::vector<std::vector<int>>& parts, int count) {
    std::vector<int> seen(count, 0);
    for (const auto& part : parts) {
        CHECK(std::is_sorted(part.begin(), part.end()));
        for (int x : part) ++seen[x];
    }
    CHECK(std::all_of(seen.begin(), seen.end(), [](int n) { return n == 1; }));
}

void spmc_threads(std::size_t capacity, int count) {
    SpmcRing<std::unique_ptr<int>> ring(capacity);  // a move-only item
    std::atomic<int> left{count};
    std::vector<std::vector<int>> parts(4);
    std::vector<std::thread> threads;
    for (auto& part : parts) threads.emplace_back([&] {
        std::unique_ptr<int> item;
        while (left.load() > 0) {
            if (ring.try_pop(item)) { part.push_back(*item); --left; }
            else std::this_thread::yield();
        }
    });
    for (int i = 0; i < count; ++i) {
        auto item = std::make_unique<int>(i);
        while (!ring.try_push(std::move(item))) std::this_thread::yield();
    }
    for (auto& t : threads) t.join();
    check_partition(parts, count);
}

void blocking_threads(std::size_t capacity, int count) {
    BlockingRing<int> ring(capacity);
    std::vector<std::vector<int>> parts(4);
    std::vector<std::thread> threads;
    for (auto& part : parts) threads.emplace_back([&] {
        while (auto item = ring.pop()) part.push_back(*item);
    });
    for (int i = 0; i < count; ++i) CHECK(ring.push(i));
    ring.close();
    CHECK(!ring.push(0));
    for (auto& t : threads) t.join();
    check_partition(parts, count);
}

void broadcast_threads(std::size_t capacity, int count) {
    BroadcastRing<int> ring(capacity, 3);
    std::vector<int> wrong(3, 0);
    std::vector<std::thread> threads;
    for (std::size_t who = 0; who < 3; ++who) threads.emplace_back([&, who] {
        for (int want = 0; want < count; ++want) {
            int out = -1;
            while (!ring.try_pop(who, out)) std::this_thread::yield();
            wrong[who] += out != want;
        }
    });
    for (int i = 0; i < count; ++i)
        while (!ring.try_push(i)) std::this_thread::yield();
    for (auto& t : threads) t.join();
    for (int w : wrong) CHECK(w == 0);
}

template <class F>
bool throws(F f) {
    try { f(); } catch (const std::logic_error&) { return true; }
    return false;
}

int main() {
    spmc_against_deque();
    broadcast_against_deques();
    for (std::size_t capacity : {1, 3, 64}) {
        spmc_threads(capacity, 50000);
        blocking_threads(capacity, 20000);
        broadcast_threads(capacity, 50000);
    }
    CHECK(throws([] { SpmcRing<int> r(0); }));
    CHECK(throws([] { BlockingRing<int> r(0); }));
    CHECK(throws([] { BroadcastRing<int> r(1, 0); }));
    CHECK(throws([] { BroadcastRing<int> r(1, 2); int x; r.try_pop(2, x); }));
    std::cout << (failures ? "FAILED" : "all C++ tests passed") << "\n";
    return failures != 0;
}
