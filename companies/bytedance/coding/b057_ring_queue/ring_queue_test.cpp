// Build: c++ -std=c++17 -Wall -Wextra ring_queue_test.cpp -o ring_queue_test
// std::deque appears only in this test, as the trusted answer to compare with.
#include "ring_queue.h"

#include <cstdio>
#include <cstdlib>
#include <deque>
#include <memory>
#include <random>
#include <string>

#define CHECK(condition)                                               \
  do {                                                                 \
    if (!(condition)) {                                                \
      std::printf("FAILED line %d: %s\n", __LINE__, #condition);       \
      std::exit(1);                                                    \
    }                                                                  \
  } while (false)

template <class Call>
bool throws_out_of_range(Call call) {
  try {
    call();
  } catch (const std::out_of_range&) {
    return true;
  }
  return false;
}

void test_fixed() {
  CircularQueue q(3);
  CHECK(q.enQueue(10) && q.enQueue(20) && q.enQueue(30) && !q.enQueue(40));
  CHECK(q.Front() == 10 && q.Rear() == 30);
  CHECK(q.deQueue() && q.enQueue(40));
  CHECK(q.Front() == 20 && q.Rear() == 40 && q.isFull());
  CircularQueue one(1);
  CHECK(one.isEmpty() && one.Front() == -1 && one.Rear() == -1 && !one.deQueue());
  CHECK(one.enQueue(7) && !one.enQueue(8) && one.Rear() == 7 && one.deQueue() && one.isEmpty());
  for (int bad : {0, -1}) {
    bool rejected = false;
    try {
      CircularQueue broken(bad);
    } catch (const std::invalid_argument&) {
      rejected = true;
    }
    CHECK(rejected);
  }
}

template <class Queue>
void test_unbounded(unsigned seed) {
  std::mt19937 rng(seed);
  for (int round = 0; round < 200; ++round) {
    Queue q;
    std::deque<std::string> model;
    CHECK(throws_out_of_range([&] { q.pop(); }));
    CHECK(throws_out_of_range([&] { q.front(); }));
    CHECK(throws_out_of_range([&] { q.rear(); }));
    for (int phase = 0; phase < 4; ++phase) {
      const unsigned push_percent = 15 + 35 * (rng() % 3);
      for (int step = 0; step < 100; ++step) {
        if (rng() % 100 < push_percent) {
          // Long strings live on the heap, so a missed destructor is a leak.
          std::string text = "a long enough string to need the heap " + std::to_string(rng());
          q.push(text);
          model.push_back(text);
        } else if (!model.empty()) {
          CHECK(q.pop() == model.front());
          model.pop_front();
        }
        CHECK(q.size() == model.size() && q.empty() == model.empty());
        if (!model.empty()) CHECK(q.front() == model.front() && q.rear() == model.back());
      }
    }
  }  // most rounds end with elements still inside, which tests the destructor
}

template <class Queue>
void test_move_only() {
  Queue q;
  for (int i = 0; i < 50; ++i) q.push(std::make_unique<int>(i));
  for (int i = 0; i < 50; ++i) CHECK(*q.pop() == i);
}

// Counts live objects, so a missed or repeated destructor call is visible.
struct Counted {
  static int live;
  Counted() { ++live; }
  Counted(Counted&&) noexcept { ++live; }
  ~Counted() { --live; }
};
int Counted::live = 0;

template <class Queue>
void test_every_object_is_destroyed() {
  {
    Queue q;
    for (int i = 0; i < 50; ++i) q.push(Counted());
    CHECK(Counted::live == 50);
    for (int i = 0; i < 43; ++i) q.pop();
    CHECK(Counted::live == 7);
  }
  CHECK(Counted::live == 0);
}

void test_push_own_front() {
  RingQueue<std::string> q;
  for (int i = 0; i < 4; ++i) q.push("a long enough string to need the heap " + std::to_string(i));
  const std::string expected = q.front();
  q.push(q.front());  // this push replaces the array
  CHECK(q.rear() == expected && q.front() == expected && q.capacity() == 8);
}

int main() {
  test_fixed();
  test_unbounded<RingQueue<std::string>>(57);
  test_unbounded<BlockQueue<std::string, 4>>(58);
  test_unbounded<BlockQueue<std::string, 1>>(59);
  test_move_only<RingQueue<std::unique_ptr<int>>>();
  test_move_only<BlockQueue<std::unique_ptr<int>, 4>>();
  test_every_object_is_destroyed<RingQueue<Counted>>();
  test_every_object_is_destroyed<BlockQueue<Counted, 4>>();
  test_push_own_front();
  std::puts("all C++ checks passed");
}
