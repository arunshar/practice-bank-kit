// c++ -std=c++17 -Wall -Wextra -O2 -pthread low_latency_queue_test.cpp -o "$TMPDIR/llq_test" && "$TMPDIR/llq_test"
// Add -fsanitize=thread to let ThreadSanitizer check for data races.
#include "low_latency_queue.hpp"

#include <cstdlib>
#include <deque>
#include <iostream>
#include <limits>
#include <memory>
#include <new>
#include <random>
#include <thread>
#include <vector>

static int failures = 0;
#define CHECK(x) do { if (!(x)) { ++failures; std::cerr << "line " << __LINE__ << ": " #x "\n"; } } while (0)

// Count every plain heap allocation, so that a test can show the data path makes none.
static std::atomic<long> allocations{0};
void* operator new(std::size_t size) {
    ++allocations;
    if (void* p = std::malloc(size ? size : 1)) return p;
    throw std::bad_alloc();
}
void operator delete(void* p) noexcept { std::free(p); }
void operator delete(void* p, std::size_t) noexcept { std::free(p); }

template <class Queue>
void against_deque(Queue& q, std::size_t capacity, unsigned seed) {
    std::mt19937 rng(seed);
    std::deque<int> model;
    for (int step = 0; step < 20000; ++step) {
        if (rng() % 100 < 52) {
            const bool fits = model.size() < capacity;
            CHECK(q.try_push(int(step)) == fits);
            if (fits) model.push_back(step);
        } else {
            int out = -1;
            const bool found = q.try_pop(out);
            CHECK(found == !model.empty());
            if (found && !model.empty()) { CHECK(out == model.front()); model.pop_front(); }
        }
    }
}

// Fill, pop and refill while the counters pass their largest value at every possible point.
void counter_wraparound() {
    for (std::size_t back = 0; back <= 12; ++back) {
        SpscQueue<int, 4> q(std::numeric_limits<std::size_t>::max() - back);
        int in = 0, want = 0, out = -1;
        for (; in < 4; ++in) CHECK(q.try_push(int(in)));
        for (int round = 0; round < 16; ++round) {
            CHECK(!q.try_push(-1));
            CHECK(q.try_pop(out) && out == want++);
            CHECK(q.try_push(int(in++)));
        }
        while (want < in) CHECK(q.try_pop(out) && out == want++);
        CHECK(!q.try_pop(out));
    }
}

void failed_push_keeps_the_value() {
    SpscQueue<std::unique_ptr<int>, 1> q;
    CHECK(q.try_push(std::make_unique<int>(1)));
    auto second = std::make_unique<int>(2);
    CHECK(!q.try_push(std::move(second)));
    CHECK(second != nullptr && *second == 2);
    std::unique_ptr<int> out;
    CHECK(q.try_pop(out) && *out == 1);
    CHECK(!q.try_pop(out));
}

void spsc_threads() {
    constexpr int kTotal = 1000000;
    // Start close to the largest counter value, so the counters wrap during the run.
    auto q = std::make_unique<SpscQueue<int, 1024>>(std::numeric_limits<std::size_t>::max() - 5000);
    std::thread producer([&] {
        for (int i = 0; i < kTotal; ++i)
            while (!q->try_push(i)) std::this_thread::yield();
    });
    int wrong = 0;
    for (int want = 0, got = -1; want < kTotal; ++want) {
        while (!q->try_pop(got)) std::this_thread::yield();
        wrong += got != want;
    }
    producer.join();
    CHECK(wrong == 0);
}

void mpmc_threads() {
    constexpr int kProducers = 3, kConsumers = 3, kEach = 50000;
    auto q = std::make_unique<MpmcQueue<int, 256>>();
    std::vector<std::atomic<int>> seen(kProducers * kEach);
    std::atomic<int> taken{0}, out_of_order{0};
    std::vector<std::thread> threads;
    for (int p = 0; p < kProducers; ++p)
        threads.emplace_back([&, p] {
            for (int i = 0; i < kEach; ++i)
                while (!q->try_push(p * kEach + i)) std::this_thread::yield();
        });
    for (int c = 0; c < kConsumers; ++c)
        threads.emplace_back([&] {
            int last[kProducers];
            for (int& x : last) x = -1;
            while (taken.load() < kProducers * kEach) {
                int v = -1;
                if (!q->try_pop(v)) { std::this_thread::yield(); continue; }
                ++taken;
                ++seen[v];
                // One consumer must see the items of one producer in order.
                if (v <= last[v / kEach]) ++out_of_order;
                last[v / kEach] = v;
            }
        });
    for (auto& t : threads) t.join();
    int wrong = 0;
    for (auto& s : seen) wrong += s.load() != 1;
    CHECK(wrong == 0);
    CHECK(out_of_order.load() == 0);
}

int main() {
    SpscQueue<int, 1> s1;  against_deque(s1, 1, 1);
    SpscQueue<int, 8> s8;  against_deque(s8, 8, 2);
    SpscQueue<int, 8> near_max(std::numeric_limits<std::size_t>::max() - 3);
    against_deque(near_max, 8, 3);
    MpmcQueue<int, 1> m1;  against_deque(m1, 1, 4);
    MpmcQueue<int, 8> m8;  against_deque(m8, 8, 5);
    counter_wraparound();
    failed_push_keeps_the_value();

    const long before = allocations.load();
    int out = 0;
    for (int i = 0; i < 100000; ++i) { s8.try_push(i); s8.try_pop(out); m8.try_push(i); m8.try_pop(out); }
    CHECK(allocations.load() == before);

    spsc_threads();
    mpmc_threads();
    if (failures == 0) std::cout << "all C++ tests passed\n";
    return failures == 0 ? 0 : 1;
}
