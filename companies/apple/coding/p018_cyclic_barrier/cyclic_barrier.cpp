// Two reusable barriers in C++17, with their own test in main().
// Build: c++ -std=c++17 -Wall -Wextra -pthread cyclic_barrier.cpp -o cyclic_barrier
#include <atomic>
#include <condition_variable>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <mutex>
#include <stdexcept>
#include <thread>
#include <vector>

// Waiting threads sleep in the kernel. Any number of threads may call wait().
class CyclicBarrier {
 public:
  explicit CyclicBarrier(int parties) : parties_(parties) {
    if (parties < 1) throw std::invalid_argument("parties must be at least 1");
  }

  void wait() {
    std::unique_lock<std::mutex> lock(mutex_);
    const std::uint64_t my_generation = generation_;
    if (++arrived_ == parties_) {
      arrived_ = 0;
      ++generation_;
      released_.notify_all();
      return;
    }
    released_.wait(lock, [&] { return generation_ != my_generation; });
  }

 private:
  const int parties_;
  int arrived_ = 0;
  std::uint64_t generation_ = 0;
  std::mutex mutex_;
  std::condition_variable released_;
};

// Waiting threads poll. The same fixed team of `parties` threads must join every round.
class SpinBarrier {
 public:
  explicit SpinBarrier(int parties) : parties_(parties), remaining_(parties) {
    if (parties < 1) throw std::invalid_argument("parties must be at least 1");
  }

  void wait() {
    // This thread has not arrived yet, so the phase cannot move before the fetch_sub.
    const std::uint32_t my_phase = phase_.load(std::memory_order_relaxed);
    if (remaining_.fetch_sub(1, std::memory_order_acq_rel) == 1) {
      // Refill the counter first. The release store then publishes it with the new phase.
      remaining_.store(parties_, std::memory_order_relaxed);
      phase_.store(my_phase + 1, std::memory_order_release);
      return;
    }
    while (phase_.load(std::memory_order_acquire) == my_phase) std::this_thread::yield();
  }

 private:
  const int parties_;
  // Separate cache lines keep arrivals from disturbing the threads that poll the phase.
  alignas(128) std::atomic<int> remaining_;
  alignas(128) std::atomic<std::uint32_t> phase_{0};
};

// Each thread writes a plain int before wait() and reads all of them after it. The barrier
// alone must order those accesses, so ThreadSanitizer can check the memory ordering.
template <class Barrier>
bool run(int parties, int rounds) {
  Barrier barrier(parties);
  std::vector<int> stamp(static_cast<std::size_t>(parties), -1);
  std::atomic<bool> valid{true};
  std::atomic<long> passed{0};
  std::vector<std::thread> team;
  for (int id = 0; id < parties; ++id) {
    team.emplace_back([&, id] {
      for (int r = 0; r < rounds; ++r) {
        stamp[static_cast<std::size_t>(id)] = r;
        barrier.wait();
        for (int value : stamp)
          if (value != r) valid = false;
        ++passed;
        barrier.wait();  // Nobody may write the next stamp while others still read.
      }
    });
  }
  for (std::thread& t : team) t.join();
  return valid && passed == static_cast<long>(parties) * rounds;
}

template <class Barrier>
bool rejects_bad_parties() {
  for (int parties : {0, -1}) {
    try {
      Barrier barrier(parties);
      return false;
    } catch (const std::invalid_argument&) {
    }
  }
  return true;
}

int main() {
  bool ok = rejects_bad_parties<CyclicBarrier>() && rejects_bad_parties<SpinBarrier>();
  for (int parties : {1, 2, 3, 8, 32}) {
    ok = run<CyclicBarrier>(parties, 200) && ok;
    ok = run<SpinBarrier>(parties, 200) && ok;
  }
  ok = run<CyclicBarrier>(3, 0) && run<SpinBarrier>(3, 0) && ok;
  std::cout << (ok ? "all C++ checks passed" : "a C++ check FAILED") << "\n";
  return ok ? 0 : 1;
}
