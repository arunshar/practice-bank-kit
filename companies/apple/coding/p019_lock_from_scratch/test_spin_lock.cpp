// Build: c++ -std=c++17 -Wall -Wextra -pthread test_spin_lock.cpp -o "$TMPDIR/test_spin_lock"
#include <cstdio>
#include <cstdlib>
#include <mutex>  // std::lock_guard only
#include <thread>
#include <vector>

#include "spin_lock.hpp"

static void check(bool ok, const char* what) {
  if (!ok) {
    std::printf("FAILED: %s\n", what);
    std::exit(1);
  }
}

template <class Lock>
static void count_with(const char* name) {
  Lock lock;
  long total = 0;  // a plain variable, so only the lock protects it
  std::vector<std::thread> threads;
  for (int t = 0; t < 4; ++t) {
    threads.emplace_back([&] {
      for (int i = 0; i < 50000; ++i) {
        std::lock_guard<Lock> guard(lock);
        ++total;
      }
    });
  }
  for (auto& thread : threads) thread.join();
  check(total == 200000, name);
}

int main() {
  SpinLock lock;
  check(lock.try_lock(), "try_lock takes a free lock");
  check(!lock.try_lock(), "try_lock fails on a held lock");
  lock.unlock();
  check(lock.try_lock(), "try_lock works again after unlock");
  lock.unlock();
  count_with<SpinLock>("SpinLock keeps every update");
  count_with<TicketLock>("TicketLock keeps every update");
  std::printf("all C++ checks passed\n");
}
