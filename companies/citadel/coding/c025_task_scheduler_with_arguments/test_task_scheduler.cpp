// Tests for task_scheduler.hpp. The checks do not use assert, so NDEBUG cannot disable them.
#include "task_scheduler.hpp"

#include <atomic>
#include <chrono>
#include <iostream>
#include <string>

static int checks = 0;
static int failures = 0;
#define CHECK(cond)                                                              \
    do {                                                                         \
        ++checks;                                                                \
        if (!(cond)) {                                                           \
            ++failures;                                                          \
            std::cerr << "line " << __LINE__ << " failed: " #cond << std::endl;  \
        }                                                                        \
    } while (0)

template <class Error, class Fn>
bool throws(Fn fn) {
    try {
        fn();
    } catch (const Error&) {
        return true;
    } catch (...) {
    }
    return false;
}

struct Account {
    int balance = 10;
    int add(int amount) { return balance += amount; }
};

int main() {
    using namespace std::chrono_literals;
    {  // the source example
        TaskScheduler scheduler(2);
        bool effect = false;
        auto f1 = scheduler.submit([](int a, int b) { return a + b; }, 3, 4);
        auto f2 = scheduler.submit([&effect] { effect = true; });
        static_assert(std::is_same_v<decltype(f2), std::future<void>>);
        CHECK(f1.get() == 7);
        f2.get();
        CHECK(effect);
        scheduler.shutdown();
        scheduler.shutdown();
        CHECK(throws<std::runtime_error>([&] { scheduler.submit([] {}); }));
    }
    {  // move-only argument and result, std::ref, member function, exception
        TaskScheduler scheduler(1);
        auto moved = scheduler.submit(
            [](std::unique_ptr<int> p) { ++*p; return p; }, std::make_unique<int>(41));
        CHECK(*moved.get() == 42);
        auto own = std::make_unique<int>(5);
        CHECK(scheduler.submit([p = std::move(own)] { return *p; }).get() == 5);
        int counter = 0;
        scheduler.submit([](int& x) { x = 9; }, std::ref(counter)).get();
        CHECK(counter == 9);
        Account account;
        CHECK(scheduler.submit(&Account::add, &account, 5).get() == 15);
        std::string text = "abc";
        auto copied = scheduler.submit([](const std::string& s) { return s.size(); }, text);
        text = "changed";
        CHECK(copied.get() == 3);
        // One argument that is itself a tuple must arrive whole, and an array must be copied safely.
        CHECK(scheduler.submit([](std::tuple<int, int> t) { return std::get<1>(t); },
                               std::make_tuple(3, 4)).get() == 4);
        CHECK(scheduler.submit([](std::string s) { return s.size(); }, "four").get() == 4);
        auto bad = scheduler.submit([]() -> int { throw std::out_of_range("bad"); });
        CHECK(throws<std::out_of_range>([&] { (void)bad.get(); }));
        CHECK(scheduler.submit([] { return 1; }).get() == 1);
    }
    CHECK(throws<std::invalid_argument>([] { TaskScheduler scheduler(0); }));
    {  // the destructor drains, in arrival order with one worker
        std::vector<int> order;
        {
            TaskScheduler scheduler(1);
            for (int i = 0; i < 500; ++i) scheduler.submit([&order, i] { order.push_back(i); });
        }
        bool sorted = order.size() == 500;
        for (std::size_t i = 0; i < order.size(); ++i) sorted = sorted && order[i] == int(i);
        CHECK(sorted);
    }
    {  // a task may not shut down its own scheduler, and the refusal changes nothing
        TaskScheduler scheduler(2);
        auto self = scheduler.submit([&scheduler] { scheduler.shutdown(); });
        CHECK(throws<std::logic_error>([&] { self.get(); }));
        CHECK(scheduler.submit([] { return 2; }).get() == 2);
    }
    {  // every concurrent shutdown waits for running work
        TaskScheduler scheduler(2);
        std::promise<void> started, release;
        std::atomic<bool> finished{false};
        scheduler.submit([&] {
            started.set_value();
            release.get_future().wait();
            finished = true;
        });
        started.get_future().wait();
        std::atomic<int> early{0};
        std::vector<std::thread> closers;
        for (int i = 0; i < 3; ++i) {
            closers.emplace_back([&] {
                scheduler.shutdown();
                if (!finished) ++early;
            });
        }
        std::this_thread::sleep_for(50ms);
        release.set_value();
        for (auto& closer : closers) closer.join();
        CHECK(early == 0);
    }
    for (int trial = 0; trial < 100; ++trial) {  // submit races with shutdown
        TaskScheduler scheduler(3);
        std::atomic<int> ran{0}, accepted{0}, rejected{0};
        std::vector<std::thread> producers;
        for (int p = 0; p < 4; ++p) {
            producers.emplace_back([&] {
                for (int i = 0; i < 200; ++i) {
                    try {
                        scheduler.submit([&ran] { ++ran; });
                        ++accepted;
                    } catch (const std::runtime_error&) {
                        ++rejected;
                    }
                }
            });
        }
        std::this_thread::sleep_for(std::chrono::microseconds(20 * (trial % 10)));
        scheduler.shutdown();
        for (auto& producer : producers) producer.join();
        CHECK(ran == accepted);
        CHECK(accepted + rejected == 800);
    }
    std::cout << checks - failures << " of " << checks << " checks passed" << std::endl;
    return failures == 0 ? 0 : 1;
}
