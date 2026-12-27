// Build: c++ -std=c++17 -Wall -Wextra -pthread test_lock_fix.cpp -o "$TMPDIR/test_lock_fix"
#include "lock_fix.hpp"

#include <atomic>
#include <cerrno>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <thread>
#include <type_traits>
#include <vector>

#define CHECK(condition)                                                    \
    do {                                                                    \
        if (!(condition)) {                                                 \
            std::printf("FAILED line %d: %s\n", __LINE__, #condition);      \
            std::exit(1);                                                   \
        }                                                                   \
    } while (0)

static_assert(!std::is_copy_constructible<MutexGuard>::value, "guard must not be copied");
static_assert(!std::is_copy_assignable<MutexGuard>::value, "guard must not be assigned");

static bool is_free(pthread_mutex_t* lock) {
    if (pthread_mutex_trylock(lock) != 0) return false;
    pthread_mutex_unlock(lock);
    return true;
}

// The first attempt at a fix: the pointer is right, but one path keeps the lock.
static bool half_fixed_move(int* counts, int capacity, int source, int target, int amount,
                            pthread_mutex_t* lock) {
    pthread_mutex_lock(lock);
    if (counts[source] < amount || counts[target] > capacity - amount) return false;
    counts[source] -= amount;
    counts[target] += amount;
    pthread_mutex_unlock(lock);
    return true;
}

static void test_examples() {
    struct Case { int source, target, amount; bool result; std::vector<int> after; };
    const std::vector<Case> cases = {
        {0, 1, 3, true, {2, 5, 0}},  {2, 1, 1, false, {5, 2, 0}},
        {0, 1, 5, false, {5, 2, 0}}, {0, 1, 4, true, {1, 6, 0}},
        {0, 0, 5, true, {5, 2, 0}},  {0, 0, 6, false, {5, 2, 0}},
    };
    for (const Case& c : cases) {
        std::vector<int> counts = {5, 2, 0};
        pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
        CHECK(move_vehicles(counts.data(), 3, 6, c.source, c.target, c.amount, &lock) == c.result);
        CHECK(counts == c.after);
        CHECK(is_free(&lock));

        counts = {5, 2, 0};
        pthread_mutex_t locks[3];
        for (auto& one : locks) pthread_mutex_init(&one, nullptr);
        CHECK(move_vehicles_per_depot(counts.data(), 3, 6, c.source, c.target, c.amount, locks) ==
              c.result);
        CHECK(counts == c.after);
        for (auto& one : locks) {
            CHECK(is_free(&one));
            pthread_mutex_destroy(&one);
        }
    }
}

static void test_bad_arguments() {
    int counts[2] = {1, 1};
    pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
    const int bad[][4] = {{5, -1, 0, 1}, {5, 2, 0, 1}, {5, 0, -1, 1},
                          {5, 0, 2, 1},  {5, 0, 1, -1}, {-1, 0, 1, 1}};
    for (const auto& b : bad) {
        bool thrown = false;
        try {
            move_vehicles(counts, 2, b[0], b[1], b[2], b[3], &lock);
        } catch (const std::invalid_argument&) {
            thrown = true;
        }
        CHECK(thrown);
        CHECK(is_free(&lock));
    }
}

static void test_half_fix_keeps_the_lock() {
    int counts[2] = {1, 5};
    pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
    CHECK(!half_fixed_move(counts, 5, 0, 1, 1, &lock));
    CHECK(pthread_mutex_trylock(&lock) == EBUSY);  // the next caller would wait forever
    pthread_mutex_unlock(&lock);
    CHECK(!move_vehicles(counts, 2, 5, 0, 1, 1, &lock));
    CHECK(is_free(&lock));
}

static void test_waits_for_the_callers_lock() {
    int counts[2] = {5, 0};
    pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
    std::atomic<bool> done{false};
    pthread_mutex_lock(&lock);
    std::thread worker([&] {
        move_vehicles(counts, 2, 9, 0, 1, 5, &lock);
        done = true;
    });
    std::this_thread::sleep_for(std::chrono::milliseconds(50));
    CHECK(!done);
    CHECK(counts[0] == 5);
    pthread_mutex_unlock(&lock);
    worker.join();
    CHECK(counts[0] == 0 && counts[1] == 5);
}

template <typename Move>
static void stress(Move move) {
    std::vector<int> counts(4, 10);
    std::vector<std::thread> threads;
    for (int seed = 0; seed < 4; ++seed) {
        threads.emplace_back([&, seed] {
            std::mt19937 rng(static_cast<unsigned>(seed));
            for (int i = 0; i < 20000; ++i) {
                const int source = static_cast<int>(rng() % 4);
                const int target = static_cast<int>(rng() % 4);
                move(counts.data(), source, target, static_cast<int>(rng() % 6));
            }
        });
    }
    for (auto& thread : threads) thread.join();
    int total = 0;
    for (int value : counts) {
        CHECK(value >= 0 && value <= 15);
        total += value;
    }
    CHECK(total == 40);
}

int main() {
    test_examples();
    test_bad_arguments();
    test_half_fix_keeps_the_lock();
    test_waits_for_the_callers_lock();

    pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
    stress([&](int* counts, int source, int target, int amount) {
        move_vehicles(counts, 4, 15, source, target, amount, &lock);
    });
    pthread_mutex_t locks[4];
    for (auto& one : locks) pthread_mutex_init(&one, nullptr);
    stress([&](int* counts, int source, int target, int amount) {
        move_vehicles_per_depot(counts, 4, 15, source, target, amount, locks);
    });
    for (auto& one : locks) pthread_mutex_destroy(&one);

    std::puts("all C++ tests passed");
    return 0;
}
