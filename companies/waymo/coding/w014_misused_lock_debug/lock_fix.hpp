// w014: the corrected C++ code. Practice code written for this bank.
#pragma once

#include <pthread.h>

#include <stdexcept>
#include <system_error>

// Takes the lock in the constructor and releases it in the destructor.
class MutexGuard {
public:
    explicit MutexGuard(pthread_mutex_t* lock) : lock_(lock) {
        const int error = pthread_mutex_lock(lock_);
        if (error != 0) {
            // The destructor does not run when the constructor throws,
            // so a lock that we never took is never released.
            throw std::system_error(error, std::generic_category(), "pthread_mutex_lock");
        }
    }
    ~MutexGuard() { pthread_mutex_unlock(lock_); }

    // A copy would release the same lock twice.
    MutexGuard(const MutexGuard&) = delete;
    MutexGuard& operator=(const MutexGuard&) = delete;

private:
    pthread_mutex_t* lock_;
};

inline void check_move(int size, int capacity, int source, int target, int amount) {
    if (source < 0 || source >= size || target < 0 || target >= size ||
        amount < 0 || capacity < 0) {
        throw std::invalid_argument("bad move");
    }
}

// The caller must hold every lock that protects the two counts.
inline bool move_while_held(int* counts, int capacity, int source, int target, int amount) {
    if (counts[source] < amount) return false;
    if (source == target) return true;
    // capacity - amount cannot overflow, because both values are at least 0.
    if (counts[target] > capacity - amount) return false;
    counts[source] -= amount;
    counts[target] += amount;
    return true;
}

// The lock is now a pointer, so all threads use the same mutex.
inline bool move_vehicles(int* counts, int size, int capacity,
                          int source, int target, int amount,
                          pthread_mutex_t* lock) {
    check_move(size, capacity, source, target, amount);  // reads no shared count
    MutexGuard guard(lock);
    return move_while_held(counts, capacity, source, target, amount);
}

// Variant 3: locks[i] protects counts[i]. The lower index always comes first.
inline bool move_vehicles_per_depot(int* counts, int size, int capacity,
                                    int source, int target, int amount,
                                    pthread_mutex_t* locks) {
    check_move(size, capacity, source, target, amount);
    if (source == target) {
        MutexGuard guard(&locks[source]);
        return move_while_held(counts, capacity, source, target, amount);
    }
    const int first = source < target ? source : target;
    const int second = source < target ? target : source;
    MutexGuard first_guard(&locks[first]);
    MutexGuard second_guard(&locks[second]);
    return move_while_held(counts, capacity, source, target, amount);
}
