// b057: a queue from scratch in C++17, with no standard library container.
//
// CircularQueue : fixed capacity ring of int, the base problem.
// RingQueue<T>  : ring that doubles when full and halves at one quarter.
// BlockQueue<T> : linked list of fixed-size blocks, so elements never move.
//
// std::allocator only hands out raw memory here. It is not a container.
// Copying is disabled in all three classes to keep ownership simple.
#pragma once

#include <cstddef>
#include <memory>
#include <new>
#include <stdexcept>
#include <type_traits>
#include <utility>

class CircularQueue {
 public:
  explicit CircularQueue(int k) : capacity_(k) {
    if (k < 1) throw std::invalid_argument("k must be at least 1");
    cells_ = new int[static_cast<std::size_t>(k)];
  }
  ~CircularQueue() { delete[] cells_; }
  CircularQueue(const CircularQueue&) = delete;
  CircularQueue& operator=(const CircularQueue&) = delete;

  bool enQueue(int value) {
    if (isFull()) return false;
    cells_[wrap(size_)] = value;
    ++size_;
    return true;
  }
  bool deQueue() {
    if (isEmpty()) return false;
    head_ = wrap(1);
    --size_;
    return true;
  }
  int Front() const { return isEmpty() ? -1 : cells_[head_]; }
  int Rear() const { return isEmpty() ? -1 : cells_[wrap(size_ - 1)]; }
  bool isEmpty() const { return size_ == 0; }
  bool isFull() const { return size_ == capacity_; }

 private:
  // The subtraction form cannot overflow int, unlike head_ + offset.
  int wrap(int offset) const {
    const int room = capacity_ - head_;
    return offset < room ? head_ + offset : offset - room;
  }

  int capacity_;
  int head_ = 0;
  int size_ = 0;
  int* cells_ = nullptr;
};

template <class T>
class RingQueue {
  // With a move that cannot throw, a resize can fail only while it allocates,
  // and at that point the old array is still intact.
  static_assert(std::is_nothrow_move_constructible<T>::value,
                "RingQueue needs a T with a noexcept move constructor");

 public:
  RingQueue() : cells_(std::allocator<T>{}.allocate(kMinCapacity)) {}
  ~RingQueue() {
    for (std::size_t i = 0; i < size_; ++i) at(i)->~T();
    std::allocator<T>{}.deallocate(cells_, capacity_);
  }
  RingQueue(const RingQueue&) = delete;
  RingQueue& operator=(const RingQueue&) = delete;

  // The value parameter is a separate object, so q.push(q.front()) is safe
  // even when this call replaces the array.
  void push(T value) {
    if (size_ == capacity_) resize(capacity_ * 2);
    ::new (static_cast<void*>(at(size_))) T(std::move(value));
    ++size_;
  }

  T pop() {
    if (size_ == 0) throw std::out_of_range("pop from an empty queue");
    T* cell = at(0);
    T value(std::move(*cell));
    cell->~T();
    head_ = (head_ + 1) & (capacity_ - 1);
    --size_;
    if (capacity_ > kMinCapacity && size_ <= capacity_ / 4) {
      // Shrinking is optional. The larger array still works without it.
      try {
        resize(capacity_ / 2);
      } catch (const std::bad_alloc&) {
      }
    }
    return value;
  }

  T& front() {
    if (size_ == 0) throw std::out_of_range("front of an empty queue");
    return *at(0);
  }
  T& rear() {
    if (size_ == 0) throw std::out_of_range("rear of an empty queue");
    return *at(size_ - 1);
  }
  bool empty() const { return size_ == 0; }
  std::size_t size() const { return size_; }
  std::size_t capacity() const { return capacity_; }

 private:
  static constexpr std::size_t kMinCapacity = 4;  // a power of two

  // The capacity stays a power of two, so a mask replaces the modulo.
  T* at(std::size_t offset) const {
    return cells_ + ((head_ + offset) & (capacity_ - 1));
  }

  void resize(std::size_t new_capacity) {
    T* fresh = std::allocator<T>{}.allocate(new_capacity);
    for (std::size_t i = 0; i < size_; ++i) {
      ::new (static_cast<void*>(fresh + i)) T(std::move(*at(i)));
      at(i)->~T();
    }
    std::allocator<T>{}.deallocate(cells_, capacity_);
    cells_ = fresh;
    capacity_ = new_capacity;
    head_ = 0;
  }

  std::size_t capacity_ = kMinCapacity;
  std::size_t head_ = 0;
  std::size_t size_ = 0;
  T* cells_;
};

template <class T, std::size_t BlockSize = 64>
class BlockQueue {
  static_assert(BlockSize >= 1, "a block needs at least one cell");

 public:
  BlockQueue() : head_(new Block), tail_(head_) {}
  ~BlockQueue() {
    while (size_ > 0) drop_front();
    delete head_;  // an empty queue has exactly one block in its chain
    delete spare_;
  }
  BlockQueue(const BlockQueue&) = delete;
  BlockQueue& operator=(const BlockQueue&) = delete;

  void push(T value) {
    if (tail_index_ == BlockSize) {
      // Build the element first, so that a throwing constructor leaves the
      // chain unchanged. The chain never holds an unused tail block.
      Block* block = spare_ != nullptr ? spare_ : new Block;
      spare_ = block;
      ::new (block->raw(0)) T(std::move(value));
      spare_ = nullptr;
      tail_->next = block;
      tail_ = block;
      tail_index_ = 0;
    } else {
      ::new (tail_->raw(tail_index_)) T(std::move(value));
    }
    ++tail_index_;
    ++size_;
  }

  T pop() {
    if (size_ == 0) throw std::out_of_range("pop from an empty queue");
    T value(std::move(*head_->cell(head_index_)));
    drop_front();
    return value;
  }

  T& front() {
    if (size_ == 0) throw std::out_of_range("front of an empty queue");
    return *head_->cell(head_index_);
  }
  T& rear() {
    if (size_ == 0) throw std::out_of_range("rear of an empty queue");
    return *tail_->cell(tail_index_ - 1);
  }
  bool empty() const { return size_ == 0; }
  std::size_t size() const { return size_; }

 private:
  struct Block {
    Block* next = nullptr;
    alignas(T) unsigned char bytes[sizeof(T) * BlockSize];
    void* raw(std::size_t i) { return bytes + i * sizeof(T); }
    T* cell(std::size_t i) { return std::launder(reinterpret_cast<T*>(raw(i))); }
  };

  void drop_front() {
    head_->cell(head_index_)->~T();
    ++head_index_;
    --size_;
    if (size_ == 0) {
      head_index_ = tail_index_ = 0;  // head_ and tail_ are the same block
    } else if (head_index_ == BlockSize) {
      Block* emptied = head_;
      head_ = head_->next;
      head_index_ = 0;
      emptied->next = nullptr;
      if (spare_ == nullptr) {
        spare_ = emptied;
      } else {
        delete emptied;
      }
    }
  }

  Block* head_;
  Block* tail_;
  Block* spare_ = nullptr;
  std::size_t head_index_ = 0;
  std::size_t tail_index_ = 0;
  std::size_t size_ = 0;
};
