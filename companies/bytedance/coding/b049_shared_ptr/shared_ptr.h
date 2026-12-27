// b049 base problem: a simple shared pointer with reference counting (C++17).
//
// Every handle holds two pointers: the target and a heap control block with the owner count.
// All handles that share a target point to the same control block.
// Invariant: ptr_ and control_ are both null, or both are not null and control_->count is the
// number of handles that point to this control block.
//
// This version is for one thread. shared_ptr_ext.h adds atomic counts, deleters and WeakPtr.
#pragma once
#include <cassert>
#include <type_traits>
#include <utility>

template <typename T>
class SharedPtr {
    static_assert(!std::is_array<T>::value, "arrays need delete[], which this class does not call");

public:
    SharedPtr() noexcept = default;

    // Takes ownership of raw. It is explicit, so a raw pointer never becomes an owner by accident.
    explicit SharedPtr(T* raw) : ptr_(raw), control_(make_control(raw)) {}

    SharedPtr(const SharedPtr& other) noexcept : ptr_(other.ptr_), control_(other.control_) {
        if (control_) ++control_->count;
    }

    SharedPtr(SharedPtr&& other) noexcept
        : ptr_(std::exchange(other.ptr_, nullptr)),
          control_(std::exchange(other.control_, nullptr)) {}

    ~SharedPtr() { release(); }

    // Both assignments build a temporary first and swap it in. The temporary then destroys the
    // old target last. This order is safe for self-assignment, and it is also safe when `other`
    // lives inside the old target, as in head = std::move(head->next).
    SharedPtr& operator=(const SharedPtr& other) noexcept {
        SharedPtr(other).swap(*this);
        return *this;
    }

    SharedPtr& operator=(SharedPtr&& other) noexcept {
        SharedPtr(std::move(other)).swap(*this);
        return *this;
    }

    // Drops the current target and takes over raw. Passing the pointer that is already held is
    // a caller error, because a second control block would lead to a second delete.
    void reset(T* raw = nullptr) {
        assert((raw == nullptr || raw != ptr_) && "reset with the pointer that is already held");
        SharedPtr(raw).swap(*this);
    }

    void swap(SharedPtr& other) noexcept {
        std::swap(ptr_, other.ptr_);
        std::swap(control_, other.control_);
    }

    T* get() const noexcept { return ptr_; }
    long use_count() const noexcept { return control_ ? control_->count : 0; }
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
    struct Control {
        long count;
    };

    // The caller has already given raw away, so raw must not leak when this allocation throws.
    static Control* make_control(T* raw) {
        if (!raw) return nullptr;
        try {
            return new Control{1};
        } catch (...) {
            delete raw;
            throw;
        }
    }

    // Clears the members before the delete, so this handle is already a valid empty handle
    // if the destructor of T reaches it again.
    void release() noexcept {
        T* old_ptr = std::exchange(ptr_, nullptr);
        Control* old_control = std::exchange(control_, nullptr);
        if (old_control && --old_control->count == 0) {
            delete old_ptr;
            delete old_control;
        }
    }

    T* ptr_ = nullptr;
    Control* control_ = nullptr;
};
