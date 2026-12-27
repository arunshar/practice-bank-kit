// Two bounded queues in C++17: SpscQueue for one producer and one consumer, and
// MpmcQueue for any number of each. Neither one locks or allocates after construction.
#pragma once

#include <array>
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <type_traits>
#include <utility>

// Most x86-64 cores use 64-byte lines, and Apple silicon uses 128-byte lines.
#if defined(__APPLE__) && defined(__aarch64__)
inline constexpr std::size_t kCacheLine = 128;
#else
inline constexpr std::size_t kCacheLine = 64;
#endif

template <class T, std::size_t N>
class SpscQueue {
    static_assert(N > 0 && (N & (N - 1)) == 0, "N must be a power of two");
    static_assert(std::is_default_constructible_v<T> && std::is_nothrow_move_assignable_v<T>);
    static_assert(std::atomic<std::size_t>::is_always_lock_free);

public:
    // `first` sets the start of both counters. Tests use it to reach the integer wraparound.
    explicit SpscQueue(std::size_t first = 0)
        : tail_(first), cached_head_(first), head_(first), cached_tail_(first) {}
    SpscQueue(const SpscQueue&) = delete;
    SpscQueue& operator=(const SpscQueue&) = delete;

    // Producer thread only. The value is moved from only when the push succeeds.
    bool try_push(T&& value) noexcept {
        const std::size_t tail = tail_.load(std::memory_order_relaxed);  // we are its only writer
        if (tail - cached_head_ == N) {  // looks full, so refresh the cached copy
            cached_head_ = head_.load(std::memory_order_acquire);
            if (tail - cached_head_ == N) return false;
        }
        slots_[tail & (N - 1)] = std::move(value);
        tail_.store(tail + 1, std::memory_order_release);  // publishes the slot
        return true;
    }

    bool try_push(const T& value) {
        T copy(value);
        return try_push(std::move(copy));
    }

    // Consumer thread only.
    bool try_pop(T& out) noexcept {
        const std::size_t head = head_.load(std::memory_order_relaxed);
        if (head == cached_tail_) {  // looks empty, so refresh the cached copy
            cached_tail_ = tail_.load(std::memory_order_acquire);
            if (head == cached_tail_) return false;
        }
        out = std::move(slots_[head & (N - 1)]);
        head_.store(head + 1, std::memory_order_release);  // hands the slot back
        return true;
    }

private:
    // Each side writes only its own line.
    alignas(kCacheLine) std::atomic<std::size_t> tail_;
    std::size_t cached_head_;
    alignas(kCacheLine) std::atomic<std::size_t> head_;
    std::size_t cached_tail_;
    alignas(kCacheLine) std::array<T, N> slots_{};
};

// Each slot has a stamp. Stamp 2t means "free for ticket t", and 2t + 1 means "holds ticket t".
template <class T, std::size_t N>
class MpmcQueue {
    static_assert(N > 0 && (N & (N - 1)) == 0, "N must be a power of two");
    static_assert(std::is_default_constructible_v<T> && std::is_nothrow_move_assignable_v<T>);

public:
    MpmcQueue() {
        for (std::size_t i = 0; i < N; ++i) slots_[i].stamp.store(2 * i, std::memory_order_relaxed);
    }
    MpmcQueue(const MpmcQueue&) = delete;
    MpmcQueue& operator=(const MpmcQueue&) = delete;

    bool try_push(T value) noexcept {
        std::uint64_t t = push_.load(std::memory_order_relaxed);
        for (;;) {
            Slot& slot = slots_[t & (N - 1)];
            const auto gap = static_cast<std::int64_t>(slot.stamp.load(std::memory_order_acquire) - 2 * t);
            if (gap < 0) return false;  // the item from the previous lap is still here
            if (gap > 0) {              // another producer took ticket t
                t = push_.load(std::memory_order_relaxed);
            } else if (push_.compare_exchange_weak(t, t + 1, std::memory_order_relaxed)) {
                slot.item = std::move(value);
                slot.stamp.store(2 * t + 1, std::memory_order_release);
                return true;
            }  // a failed exchange has already loaded the new value into t
        }
    }

    bool try_pop(T& out) noexcept {
        std::uint64_t t = pop_.load(std::memory_order_relaxed);
        for (;;) {
            Slot& slot = slots_[t & (N - 1)];
            const auto gap = static_cast<std::int64_t>(slot.stamp.load(std::memory_order_acquire) - (2 * t + 1));
            if (gap < 0) return false;  // ticket t is not published yet
            if (gap > 0) {
                t = pop_.load(std::memory_order_relaxed);
            } else if (pop_.compare_exchange_weak(t, t + 1, std::memory_order_relaxed)) {
                out = std::move(slot.item);
                slot.stamp.store(2 * (t + N), std::memory_order_release);
                return true;
            }
        }
    }

private:
    struct alignas(kCacheLine) Slot {
        std::atomic<std::uint64_t> stamp{0};
        T item{};
    };
    alignas(kCacheLine) std::atomic<std::uint64_t> push_{0};
    alignas(kCacheLine) std::atomic<std::uint64_t> pop_{0};
    std::array<Slot, N> slots_;
};
