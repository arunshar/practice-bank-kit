// b049 extensions: atomic counts, custom deleters and WeakPtr (C++17).
//
// The control block now has two counts:
//   strong  the number of SharedPtr owners. The target is destroyed when it reaches 0.
//   weak    the number of WeakPtr handles, plus 1 while any strong owner is left.
//           The control block itself is freed when it reaches 0.
//
// Different threads may use different handles that share one target. Two threads that use the
// same handle still need a lock when one of them changes it.
#pragma once
#include <atomic>
#include <cassert>
#include <type_traits>
#include <utility>

namespace ext {

class ControlBase {
public:
    ControlBase() = default;
    ControlBase(const ControlBase&) = delete;
    ControlBase& operator=(const ControlBase&) = delete;

    // The caller already holds an owner, so the count is at least 1 and no order is needed.
    void add_strong() noexcept { strong_.fetch_add(1, std::memory_order_relaxed); }
    void add_weak() noexcept { weak_.fetch_add(1, std::memory_order_relaxed); }

    // The release half publishes this owner's writes to the target. The acquire half lets the
    // last owner see the writes of all the others before it destroys the target.
    void drop_strong() noexcept {
        if (strong_.fetch_sub(1, std::memory_order_acq_rel) == 1) {
            dispose();
            drop_weak();  // gives back the one weak count that all strong owners share
        }
    }
    void drop_weak() noexcept {
        if (weak_.fetch_sub(1, std::memory_order_acq_rel) == 1) delete this;
    }

    // Adds an owner only when one still exists. The check and the increment are one atomic step.
    bool try_add_strong() noexcept {
        long seen = strong_.load(std::memory_order_relaxed);
        while (seen != 0) {
            if (strong_.compare_exchange_weak(seen, seen + 1, std::memory_order_acq_rel,
                                              std::memory_order_relaxed)) {
                return true;
            }
        }
        return false;
    }

    long strong_count() const noexcept { return strong_.load(std::memory_order_relaxed); }

protected:
    virtual ~ControlBase() = default;

private:
    virtual void dispose() noexcept = 0;

    std::atomic<long> strong_{1};
    std::atomic<long> weak_{1};
};

// Keeps the deleter in the control block, so the type of SharedPtr<T> does not depend on it.
template <typename T, typename Deleter>
class Control final : public ControlBase {
public:
    Control(T* raw, Deleter&& deleter) : raw_(raw), deleter_(std::move(deleter)) {}

private:
    void dispose() noexcept override { deleter_(raw_); }

    T* raw_;
    Deleter deleter_;
};

template <typename T>
struct DefaultDelete {
    void operator()(T* raw) const noexcept { delete raw; }
};

template <typename T>
class WeakPtr;

template <typename T>
class SharedPtr {
    static_assert(!std::is_array<T>::value, "arrays are not supported");

public:
    SharedPtr() noexcept = default;
    explicit SharedPtr(T* raw) : SharedPtr(raw, DefaultDelete<T>{}) {}

    // The deleter must not throw when it is moved or called. It is not called for a null raw.
    template <typename Deleter>
    SharedPtr(T* raw, Deleter deleter) : ptr_(raw) {
        if (!raw) return;
        try {
            control_ = new Control<T, Deleter>(raw, std::move(deleter));
        } catch (...) {
            deleter(raw);  // operator new threw before the deleter was moved
            throw;
        }
    }

    SharedPtr(const SharedPtr& other) noexcept : ptr_(other.ptr_), control_(other.control_) {
        if (control_) control_->add_strong();
    }
    SharedPtr(SharedPtr&& other) noexcept
        : ptr_(std::exchange(other.ptr_, nullptr)),
          control_(std::exchange(other.control_, nullptr)) {}

    ~SharedPtr() {
        ptr_ = nullptr;
        if (ControlBase* old = std::exchange(control_, nullptr)) old->drop_strong();
    }

    SharedPtr& operator=(const SharedPtr& other) noexcept {
        SharedPtr(other).swap(*this);
        return *this;
    }
    SharedPtr& operator=(SharedPtr&& other) noexcept {
        SharedPtr(std::move(other)).swap(*this);
        return *this;
    }

    void reset() noexcept { SharedPtr().swap(*this); }
    void reset(T* raw) { reset(raw, DefaultDelete<T>{}); }
    template <typename Deleter>
    void reset(T* raw, Deleter deleter) {
        assert((raw == nullptr || raw != ptr_) && "reset with the pointer that is already held");
        SharedPtr(raw, std::move(deleter)).swap(*this);
    }

    void swap(SharedPtr& other) noexcept {
        std::swap(ptr_, other.ptr_);
        std::swap(control_, other.control_);
    }

    T* get() const noexcept { return ptr_; }
    // Only a snapshot when other threads are active.
    long use_count() const noexcept { return control_ ? control_->strong_count() : 0; }
    explicit operator bool() const noexcept { return ptr_ != nullptr; }

    T& operator*() const {
        assert(ptr_ && "dereference of an empty SharedPtr");
        return *ptr_;
    }
    T* operator->() const {
        assert(ptr_ && "dereference of an empty SharedPtr");
        return ptr_;
    }

private:
    friend class WeakPtr<T>;

    // Used by WeakPtr::lock after it has already raised the strong count.
    struct AlreadyCounted {};
    SharedPtr(T* raw, ControlBase* control, AlreadyCounted) noexcept
        : ptr_(raw), control_(control) {}

    T* ptr_ = nullptr;
    ControlBase* control_ = nullptr;
};

// Watches a target without owning it.
template <typename T>
class WeakPtr {
public:
    WeakPtr() noexcept = default;
    WeakPtr(const SharedPtr<T>& owner) noexcept : ptr_(owner.ptr_), control_(owner.control_) {
        if (control_) control_->add_weak();
    }
    WeakPtr(const WeakPtr& other) noexcept : ptr_(other.ptr_), control_(other.control_) {
        if (control_) control_->add_weak();
    }
    WeakPtr(WeakPtr&& other) noexcept
        : ptr_(std::exchange(other.ptr_, nullptr)),
          control_(std::exchange(other.control_, nullptr)) {}

    ~WeakPtr() {
        if (control_) control_->drop_weak();
    }

    // One by-value parameter covers copy, move and assignment from a SharedPtr.
    WeakPtr& operator=(WeakPtr other) noexcept {
        std::swap(ptr_, other.ptr_);
        std::swap(control_, other.control_);
        return *this;
    }

    void reset() noexcept { *this = WeakPtr(); }

    // Returns an owner, or an empty SharedPtr when the target is already gone.
    SharedPtr<T> lock() const noexcept {
        if (control_ && control_->try_add_strong()) {
            return SharedPtr<T>(ptr_, control_, typename SharedPtr<T>::AlreadyCounted{});
        }
        return SharedPtr<T>();
    }

    long use_count() const noexcept { return control_ ? control_->strong_count() : 0; }
    bool expired() const noexcept { return use_count() == 0; }

private:
    T* ptr_ = nullptr;
    ControlBase* control_ = nullptr;
};

}  // namespace ext
