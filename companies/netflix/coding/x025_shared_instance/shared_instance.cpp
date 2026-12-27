// x025 in C++17: four ways to create one shared object, with a small test.
// c++ -std=c++17 -Wall -Wextra -pthread shared_instance.cpp -o "$TMPDIR/x025" && "$TMPDIR/x025"
#include <atomic>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <memory>
#include <mutex>
#include <set>
#include <stdexcept>
#include <thread>
#include <utility>
#include <vector>

// 1. Double-checked locking with explicit memory order. The factory must not call
// get_instance() on the same holder, because the mutex is not recursive.
template <typename T>
class LazyShared {
 public:
  explicit LazyShared(std::function<std::unique_ptr<T>()> factory)
      : factory_(std::move(factory)) {}
  LazyShared(const LazyShared&) = delete;
  LazyShared& operator=(const LazyShared&) = delete;

  T& get_instance() {
    // The acquire load pairs with the release store below. A thread that sees
    // the pointer also sees every write that the constructor made.
    T* p = published_.load(std::memory_order_acquire);
    if (p == nullptr) {
      std::lock_guard<std::mutex> hold(mutex_);
      // The mutex already orders this read, so relaxed is enough.
      p = published_.load(std::memory_order_relaxed);
      if (p == nullptr) {
        owner_ = factory_();  // If this throws, nothing is published.
        p = owner_.get();
        if (p == nullptr) throw std::runtime_error("factory returned null");
        published_.store(p, std::memory_order_release);
      }
    }
    return *p;
  }

 private:
  std::function<std::unique_ptr<T>()> factory_;
  std::mutex mutex_;
  std::unique_ptr<T> owner_;
  std::atomic<T*> published_{nullptr};
};

// 2. Compare-and-swap. The factory may run more than once, and losers are deleted.
template <typename T>
class CasShared {
 public:
  explicit CasShared(std::function<std::unique_ptr<T>()> factory)
      : factory_(std::move(factory)) {}
  ~CasShared() { delete published_.load(std::memory_order_acquire); }
  CasShared(const CasShared&) = delete;
  CasShared& operator=(const CasShared&) = delete;

  T& get_instance() {
    T* p = published_.load(std::memory_order_acquire);
    if (p != nullptr) return *p;
    std::unique_ptr<T> candidate = factory_();
    if (!candidate) throw std::runtime_error("factory returned null");
    T* expected = nullptr;
    if (published_.compare_exchange_strong(expected, candidate.get(),
                                           std::memory_order_release,
                                           std::memory_order_acquire)) {
      return *candidate.release();
    }
    return *expected;  // On failure, expected holds the winner's pointer.
  }

 private:
  std::function<std::unique_ptr<T>()> factory_;
  std::atomic<T*> published_{nullptr};
};

struct Thing {
  static std::atomic<int> built;
  static std::atomic<int> alive;
  int a = 0;
  int b = 0;
  Thing() {
    ++built;
    ++alive;
    std::this_thread::sleep_for(std::chrono::milliseconds(2));
    a = 7;
    b = 11;
  }
  ~Thing() { --alive; }
};
std::atomic<int> Thing::built{0};
std::atomic<int> Thing::alive{0};

// 3. A function-local static. The language has made this safe since C++11.
Thing& local_static_instance() {
  static Thing thing;
  return thing;
}

// 4. std::call_once.
Thing& call_once_instance() {
  static std::once_flag flag;
  static std::unique_ptr<Thing> thing;
  std::call_once(flag, [] { thing = std::make_unique<Thing>(); });
  return *thing;
}

static void check(bool ok, const char* what) {
  if (!ok) {
    std::printf("FAILED: %s\n", what);
    std::exit(1);
  }
}

// Return the set of addresses that 16 threads received.
static std::set<Thing*> race(const std::function<Thing&()>& get) {
  std::atomic<bool> go{false};
  std::vector<Thing*> seen(16, nullptr);
  std::atomic<bool> complete{true};
  std::vector<std::thread> threads;
  for (std::size_t i = 0; i < seen.size(); ++i) {
    threads.emplace_back([&, i] {
      while (!go.load()) std::this_thread::yield();
      Thing& t = get();
      if (t.a != 7 || t.b != 11) complete = false;
      seen[i] = &t;
    });
  }
  go = true;
  for (auto& t : threads) t.join();
  check(complete, "every thread sees a complete object");
  return std::set<Thing*>(seen.begin(), seen.end());
}

int main() {
  auto make = [] { return std::make_unique<Thing>(); };
  for (int round = 0; round < 50; ++round) {
    Thing::built = 0;
    {
      LazyShared<Thing> lazy(make);
      check(Thing::built == 0, "lazy: nothing is built early");
      check(race([&]() -> Thing& { return lazy.get_instance(); }).size() == 1, "lazy: one address");
      check(Thing::built == 1, "lazy: one build");
    }
    check(Thing::alive == 0, "lazy: no leak");
    {
      CasShared<Thing> cas(make);
      check(race([&]() -> Thing& { return cas.get_instance(); }).size() == 1, "cas: one address");
      check(Thing::alive == 1, "cas: losers are deleted");
    }
    check(Thing::alive == 0, "cas: no leak");
  }

  int attempts = 0;
  LazyShared<Thing> flaky([&]() -> std::unique_ptr<Thing> {
    if (++attempts == 1) throw std::runtime_error("not ready");
    return std::make_unique<Thing>();
  });
  bool threw = false;
  try {
    flaky.get_instance();
  } catch (const std::runtime_error&) {
    threw = true;
  }
  check(threw, "lazy: the failure reaches the caller");
  check(flaky.get_instance().b == 11 && attempts == 2, "lazy: the next call retries");

  Thing::built = 0;
  check(race(local_static_instance).size() == 1 && Thing::built == 1, "local static");
  check(race(call_once_instance).size() == 1 && Thing::built == 2, "call_once");
  std::puts("all C++ checks passed");
}
