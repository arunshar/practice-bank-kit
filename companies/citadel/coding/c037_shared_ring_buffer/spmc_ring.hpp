// Three ring buffers in C++17 for one producer and several consumers.
//   BlockingRing:  mutex and condition variables, each item goes to one consumer.
//   SpmcRing:      atomics, each item goes to one consumer.
//   BroadcastRing: atomics, each item goes to every consumer.
// Storage is allocated once, in the constructor.
#pragma once

#include <algorithm>
#include <atomic>
#include <condition_variable>
#include <cstddef>
#include <cstdint>
#include <mutex>
#include <optional>
#include <stdexcept>
#include <type_traits>
#include <utility>
#include <vector>

// Most x86-64 cores use 64-byte lines, and Apple silicon uses 128-byte lines.
#if defined(__APPLE__) && defined(__aarch64__)
inline constexpr std::size_t kCacheLine = 128;
#else
inline constexpr std::size_t kCacheLine = 64;
#endif

inline std::size_t at_least_one(std::size_t n) {
    if (n == 0) throw std::invalid_argument("size must be at least 1");
    return n;
}

template <class T>
class BlockingRing {
public:
    explicit BlockingRing(std::size_t capacity) : slots_(at_least_one(capacity)) {}

    // Waits for a free place. Returns false if the ring is closed.
    bool push(T value) {
        {
            std::unique_lock lock(mutex_);
            not_full_.wait(lock, [&] { return closed_ || tail_ - head_ < slots_.size(); });
            if (closed_) return false;
            slots_[tail_ % slots_.size()] = std::move(value);
            ++tail_;
        }
        not_empty_.notify_one();  // after unlocking, so the woken thread can take the lock
        return true;
    }

    // Waits for an item. Returns nullopt once the ring is closed and empty.
    std::optional<T> pop() {
        std::optional<T> out;
        {
            std::unique_lock lock(mutex_);
            not_empty_.wait(lock, [&] { return closed_ || tail_ != head_; });
            if (tail_ == head_) return out;
            out.emplace(std::move(slots_[head_ % slots_.size()]));
            ++head_;
        }
        not_full_.notify_one();
        return out;
    }

    void close() {
        {
            std::lock_guard lock(mutex_);
            closed_ = true;
        }
        not_empty_.notify_all();
        not_full_.notify_all();
    }

private:
    std::mutex mutex_;
    std::condition_variable not_empty_, not_full_;
    std::vector<T> slots_;
    std::uint64_t head_ = 0, tail_ = 0;
    bool closed_ = false;
};

template <class T>
class SpmcRing {
    static_assert(std::is_default_constructible_v<T> && std::is_nothrow_move_assignable_v<T>);
    static_assert(std::atomic<std::uint64_t>::is_always_lock_free);

    // Stamp 2t means "free for ticket t". Stamp 2t + 1 means "holds the item of ticket t".
    struct alignas(kCacheLine) Slot {
        std::atomic<std::uint64_t> stamp{0};
        T value{};
    };

public:
    explicit SpmcRing(std::size_t capacity) : slots_(at_least_one(capacity)) {
        for (std::size_t i = 0; i < capacity; ++i)
            slots_[i].stamp.store(2 * i, std::memory_order_relaxed);
    }

    // Producer thread only. The value is moved from only when the push succeeds.
    bool try_push(T&& value) noexcept {
        Slot& slot = slots_[tail_ % slots_.size()];
        // Acquire pairs with the consumer that freed the slot, so its read is over.
        if (slot.stamp.load(std::memory_order_acquire) != 2 * tail_) return false;
        slot.value = std::move(value);
        slot.stamp.store(2 * tail_ + 1, std::memory_order_release);  // publishes the item
        ++tail_;  // a plain integer, because only the producer touches it
        return true;
    }

    // Any consumer thread.
    bool try_pop(T& out) noexcept {
        std::uint64_t ticket = head_.load(std::memory_order_relaxed);
        for (;;) {
            Slot& slot = slots_[ticket % slots_.size()];
            const std::uint64_t stamp = slot.stamp.load(std::memory_order_acquire);
            if (stamp == 2 * ticket + 1) {
                // The item is ready. Claim the ticket, or learn the new head and retry.
                if (head_.compare_exchange_weak(ticket, ticket + 1, std::memory_order_relaxed)) {
                    out = std::move(slot.value);
                    slot.stamp.store(2 * (ticket + slots_.size()), std::memory_order_release);
                    return true;
                }
            } else if (stamp < 2 * ticket + 1) {
                return false;  // the producer has not published this ticket yet
            } else {
                ticket = head_.load(std::memory_order_relaxed);  // another consumer took it
            }
        }
    }

private:
    std::vector<Slot> slots_;
    alignas(kCacheLine) std::uint64_t tail_ = 0;
    alignas(kCacheLine) std::atomic<std::uint64_t> head_{0};
};

template <class T>
class BroadcastRing {
    static_assert(std::is_default_constructible_v<T> && std::is_nothrow_copy_assignable_v<T>);

    struct alignas(kCacheLine) Cursor {
        std::atomic<std::uint64_t> next{0};
        std::uint64_t cached_tail = 0;  // used only by the consumer that owns this cursor
    };

public:
    BroadcastRing(std::size_t capacity, std::size_t consumers)
        : slots_(at_least_one(capacity)), cursors_(at_least_one(consumers)) {}

    // Producer thread only.
    bool try_push(const T& value) noexcept {
        const std::uint64_t tail = tail_.load(std::memory_order_relaxed);
        if (tail - slowest_ >= slots_.size()) {  // looks full, so read the real cursors
            std::uint64_t slowest = tail;
            for (const Cursor& c : cursors_)
                slowest = std::min(slowest, c.next.load(std::memory_order_acquire));
            slowest_ = slowest;
            if (tail - slowest_ >= slots_.size()) return false;
        }
        slots_[tail % slots_.size()] = value;
        tail_.store(tail + 1, std::memory_order_release);
        return true;
    }

    // Each consumer index belongs to one thread. An index out of range throws.
    bool try_pop(std::size_t consumer, T& out) {
        Cursor& cursor = cursors_.at(consumer);
        const std::uint64_t next = cursor.next.load(std::memory_order_relaxed);
        if (next == cursor.cached_tail) {
            cursor.cached_tail = tail_.load(std::memory_order_acquire);
            if (next == cursor.cached_tail) return false;
        }
        out = slots_[next % slots_.size()];  // a copy, because the others read it too
        cursor.next.store(next + 1, std::memory_order_release);  // the read is over
        return true;
    }

private:
    std::vector<T> slots_;
    std::vector<Cursor> cursors_;
    alignas(kCacheLine) std::atomic<std::uint64_t> tail_{0};
    alignas(kCacheLine) std::uint64_t slowest_ = 0;  // producer's cached minimum
};
