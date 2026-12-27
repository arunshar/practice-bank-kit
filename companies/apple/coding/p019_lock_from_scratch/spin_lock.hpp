// p019: two locks on std::atomic, C++17. Neither uses std::mutex.
#pragma once
#include <atomic>
#include <cstdint>
#include <thread>

class SpinLock {
 public:
  bool try_lock() noexcept {
    bool expected = false;
    // acquire: nothing in the critical section may move above this point.
    return held_.compare_exchange_strong(expected, true, std::memory_order_acquire,
                                         std::memory_order_relaxed);
  }

  void lock() noexcept {
    while (!try_lock()) {
      // Wait with plain loads. A failed compare-and-swap would keep pulling the
      // cache line away from the holder.
      for (int spins = 0; held_.load(std::memory_order_relaxed); ++spins) {
        if (spins >= 64) std::this_thread::yield();
      }
    }
  }

  // release: nothing in the critical section may move below this point.
  void unlock() noexcept { held_.store(false, std::memory_order_release); }

 private:
  std::atomic<bool> held_{false};
};

class TicketLock {
 public:
  void lock() noexcept {
    const std::uint32_t mine = next_.fetch_add(1, std::memory_order_relaxed);
    for (int spins = 0; serving_.load(std::memory_order_acquire) != mine; ++spins) {
      if (spins >= 64) std::this_thread::yield();
    }
  }

  void unlock() noexcept {
    // Only the holder writes serving_, so a load and a store are enough.
    serving_.store(serving_.load(std::memory_order_relaxed) + 1,
                   std::memory_order_release);
  }

 private:
  std::atomic<std::uint32_t> next_{0};  // wraps around, which is harmless
  std::atomic<std::uint32_t> serving_{0};
};
