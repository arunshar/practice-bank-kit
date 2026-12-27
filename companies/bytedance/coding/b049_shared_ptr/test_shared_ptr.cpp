// b049: tests for shared_ptr.h and shared_ptr_ext.h. Run this in the folder of the headers:
//   c++ -std=c++17 -Wall -Wextra test_shared_ptr.cpp -o "$TMPDIR/b049" && "$TMPDIR/b049"
// Add -fsanitize=address,undefined for memory errors, or -fsanitize=thread for data races.
// std::shared_ptr appears only here, as the reference for the randomized test.
#include <sys/wait.h>
#include <unistd.h>

#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <new>
#include <random>
#include <thread>
#include <type_traits>
#include <vector>

#include "shared_ptr.h"
#include "shared_ptr_ext.h"

// The test replaces operator new and delete to count live blocks and to inject failures.
static std::atomic<long> live_blocks{0};
static std::atomic<long> fail_after{-1};  // the allocation that sees 0 throws, and -1 means never

void* operator new(std::size_t size) {
    if (fail_after.load() >= 0 && fail_after.fetch_sub(1) == 0) throw std::bad_alloc();
    void* block = std::malloc(size ? size : 1);
    if (!block) throw std::bad_alloc();
    ++live_blocks;
    return block;
}
void operator delete(void* block) noexcept {
    if (block) --live_blocks;
    std::free(block);
}
void operator delete(void* block, std::size_t) noexcept { operator delete(block); }

static int checks = 0, failures = 0;
#define CHECK(condition)                                                    \
    do {                                                                    \
        ++checks;                                                           \
        if (!(condition)) {                                                 \
            ++failures;                                                     \
            std::printf("line %d failed: %s\n", __LINE__, #condition);      \
        }                                                                   \
    } while (0)

struct Counted {
    static inline std::atomic<int> alive{0};
    static inline std::atomic<int> deleted{0};
    int value;
    explicit Counted(int v = 0) : value(v) { ++alive; }
    ~Counted() {
        --alive;
        ++deleted;
    }
};

// Compile-time rules.
static_assert(!std::is_convertible<int*, SharedPtr<int>>::value, "raw construction is explicit");
static_assert(std::is_nothrow_move_constructible<SharedPtr<int>>::value, "move is noexcept");
static_assert(std::is_nothrow_move_assignable<SharedPtr<int>>::value, "move is noexcept");
static_assert(!std::is_convertible<int*, ext::SharedPtr<int>>::value, "raw construction is explicit");

// Returns true when f aborts in a child process. Only meaningful when assert is active.
template <typename F>
bool aborts(F f) {
    std::fflush(stdout);
    pid_t child = fork();
    if (child == 0) {
        close(2);
        f();
        _exit(0);
    }
    int status = 0;
    waitpid(child, &status, 0);
    return WIFSIGNALED(status) && WTERMSIG(status) == SIGABRT;
}

// The base rules, run for both classes.
template <template <typename> class Ptr>
void test_rules() {
    const long blocks_before = live_blocks;
    {   // Source examples.
        Ptr<int> p(new int(42));
        CHECK(*p == 42 && p.use_count() == 1);
        Counted::deleted = 0;
        Ptr<Counted> a(new Counted(10));
        Ptr<Counted> b(a);
        CHECK(a.use_count() == 2 && b->value == 10 && (*b).value == 10);
        b.reset();
        CHECK(a.use_count() == 1 && Counted::deleted == 0);
        a.reset();
        CHECK(a.use_count() == 0 && Counted::deleted == 1);
    }
    CHECK(Counted::deleted == 1);
    {   // Empty handles.
        Ptr<int> a, b(nullptr), c(a), d(std::move(b));
        a = c;
        a = std::move(d);
        a.reset();
        a.reset(nullptr);
        CHECK(!a && !b && !c && !d && a.get() == nullptr && a.use_count() == 0);
    }
    {   // Moves, and assignments that drop an old target.
        Counted::deleted = 0;
        Ptr<Counted> a(new Counted(1));
        Ptr<Counted> b(std::move(a));
        CHECK(!a && a.use_count() == 0 && b.use_count() == 1 && b->value == 1);
        Ptr<Counted> c(new Counted(2));
        c = std::move(b);
        CHECK(Counted::deleted == 1 && !b && c->value == 1 && c.use_count() == 1);
        Ptr<Counted> d(new Counted(3));
        d = c;
        CHECK(Counted::deleted == 2 && d.get() == c.get() && d.use_count() == 2);
        d = c;  // both sides already share the target
        CHECK(Counted::deleted == 2 && d.use_count() == 2);
        d.reset(new Counted(4));
        CHECK(Counted::deleted == 2 && c.use_count() == 1 && d.use_count() == 1);
    }
    {   // A const target, and a moved-from handle that is used again.
        Ptr<const Counted> a(new Counted(8));
        Ptr<const Counted> b(std::move(a));
        a.reset(new Counted(9));
        CHECK(a->value == 9 && b->value == 8 && a.use_count() == 1 && b.use_count() == 1);
    }
    {   // Self-assignment. The alias avoids a compiler warning.
        Counted::deleted = 0;
        Ptr<Counted> a(new Counted(5));
        Ptr<Counted>& same = a;
        a = same;
        CHECK(a.use_count() == 1 && a->value == 5);
        a = std::move(same);
        CHECK(a.use_count() == 1 && a->value == 5 && Counted::deleted == 0);
    }
    {   // The new value lives inside the old target.
        struct Node {
            int value;
            Ptr<Node> next;
        };
        for (bool by_move : {false, true}) {
            Ptr<Node> head;
            for (int v = 3; v >= 1; --v) head = Ptr<Node>(new Node{v, head});
            if (by_move) head = std::move(head->next);
            else head = head->next;
            CHECK(head->value == 2 && head.use_count() == 1 && head->next->value == 3);
        }
        // A long list is taken apart one node at a time, so the call stack stays flat.
        Ptr<Node> head;
        for (int v = 0; v < 1000000; ++v) head = Ptr<Node>(new Node{v, std::move(head)});
        while (head) head = std::move(head->next);
        CHECK(!head);
    }
    {   // The destructor of the target reaches the handle that owns it.
        struct Self {
            Ptr<Self>* handle;
            bool* was_empty;
            ~Self() {
                *was_empty = !*handle && handle->use_count() == 0;
                handle->reset();
            }
        };
        bool after_reset = false, after_scope = false;
        {
            Ptr<Self> a, b;
            a.reset(new Self{&a, &after_reset});
            a.reset();
            b.reset(new Self{&b, &after_scope});
        }
        CHECK(after_reset && after_scope);
    }
    {   // The control block allocation fails. The raw pointer is deleted and a keeps its target.
        Counted::deleted = 0;
        Ptr<Counted> a(new Counted(6));
        Counted* raw = new Counted(7);
        bool threw = false;
        fail_after = 0;
        try {
            a.reset(raw);
        } catch (const std::bad_alloc&) {
            threw = true;
        }
        fail_after = -1;
        CHECK(threw && Counted::deleted == 1 && a->value == 6 && a.use_count() == 1);
    }
#ifndef NDEBUG
    CHECK(aborts([] { Ptr<int> a; *a = 1; }));
    CHECK(aborts([] { Ptr<Counted> a; a->value = 1; }));
    // The child leaves right after reset, so only the assert can abort it, not a double delete.
    CHECK(aborts([] { Ptr<int> a(new int(1)); a.reset(a.get()); _exit(0); }));
#endif
    CHECK(live_blocks == blocks_before);
    CHECK(Counted::alive == 0);
}

// The same random operations run on Ptr and on std::shared_ptr.
template <template <typename> class Ptr>
void test_random() {
    std::mt19937 rng(49);
    const long blocks_before = live_blocks;
    {
        std::vector<Ptr<Counted>> mine(6);
        std::vector<std::shared_ptr<int>> reference(6);
        bool same = true;
        for (int step = 0; step < 100000; ++step) {
            std::size_t i = rng() % 6, j = rng() % 6;
            switch (rng() % 6) {
                case 0: mine[i] = mine[j]; reference[i] = reference[j]; break;
                case 1:
                    // std::shared_ptr also keeps its value on a self-move.
                    mine[i] = std::move(mine[j]);
                    reference[i] = std::move(reference[j]);
                    break;
                case 2: mine[i].reset(); reference[i].reset(); break;
                case 3:
                    mine[i].reset(new Counted(step));
                    reference[i].reset(new int(step));
                    break;
                case 4: {
                    Ptr<Counted> a(mine[j]);
                    std::shared_ptr<int> b(reference[j]);
                    mine[i] = a;
                    reference[i] = b;
                    break;
                }
                default: mine[i].swap(mine[j]); reference[i].swap(reference[j]);
            }
            int distinct = 0;
            for (std::size_t k = 0; k < 6; ++k) {
                same = same && mine[k].use_count() == reference[k].use_count() &&
                       bool(mine[k]) == bool(reference[k]) &&
                       (!mine[k] || mine[k]->value == *reference[k]);
                bool first = bool(reference[k]);
                for (std::size_t m = 0; m < k; ++m) first = first && reference[m] != reference[k];
                distinct += first;
            }
            same = same && Counted::alive == distinct;
        }
        CHECK(same);
    }
    CHECK(live_blocks == blocks_before);
    CHECK(Counted::alive == 0);
}

void test_deleter_and_weak() {
    const long blocks_before = live_blocks;
    {   // The deleter replaces delete, runs once, and is skipped for null.
        int storage = 7, calls = 0;
        auto deleter = [&calls](int*) { ++calls; };
        {
            ext::SharedPtr<int> a(&storage, deleter);
            ext::SharedPtr<int> b = a;
            a.reset();
            CHECK(calls == 0 && *b == 7);
        }
        CHECK(calls == 1);
        { ext::SharedPtr<int> none(nullptr, deleter); CHECK(!none && none.use_count() == 0); }
        CHECK(calls == 1);
        ext::SharedPtr<int> c(&storage, deleter);
        c.reset(new int(8));
        CHECK(calls == 2 && *c == 8);
        fail_after = 0;
        bool threw = false;
        try {
            ext::SharedPtr<int> d(&storage, deleter);
        } catch (const std::bad_alloc&) {
            threw = true;
        }
        fail_after = -1;
        CHECK(threw && calls == 3);
    }
    {   // WeakPtr sees the target only while an owner is left.
        Counted::deleted = 0;
        ext::WeakPtr<Counted> w;
        CHECK(w.expired() && !w.lock());
        {
            ext::SharedPtr<Counted> a(new Counted(9));
            w = a;
            CHECK(a.use_count() == 1 && w.use_count() == 1);
            ext::SharedPtr<Counted> b = w.lock();
            CHECK(b.get() == a.get() && a.use_count() == 2);
        }
        CHECK(Counted::deleted == 1 && w.expired() && !w.lock());
        ext::WeakPtr<Counted> v(w), u(std::move(v));
        CHECK(u.expired() && v.expired());
        ext::WeakPtr<Counted>& same = w;
        w = same;
        w.reset();
        CHECK(w.use_count() == 0);
    }
    {   // The target is already expired while its destructor runs, so lock gives nothing.
        struct Watcher {
            ext::WeakPtr<Watcher>* weak;
            bool* was_expired;
            ~Watcher() { *was_expired = weak->expired() && !weak->lock(); }
        };
        ext::WeakPtr<Watcher> weak;
        bool was_expired = false;
        {
            ext::SharedPtr<Watcher> owner(new Watcher{&weak, &was_expired});
            weak = owner;
        }
        CHECK(was_expired && weak.expired());
    }
    {   // One deleter object per target, kept alive by a weak handle and freed with the block.
        int storage = 1;
        ext::WeakPtr<int> weak;
        {
            std::shared_ptr<int> state = std::make_shared<int>(0);
            ext::SharedPtr<int> owner(&storage, [state](int*) { ++*state; });
            weak = owner;
            owner = ext::SharedPtr<int>();
            CHECK(*state == 1 && state.use_count() == 2);
            weak.reset();
            CHECK(state.use_count() == 1);
        }
    }
    {   // A weak back link breaks a parent and child cycle.
        struct Tree {
            ext::SharedPtr<Tree> child;
            ext::WeakPtr<Tree> parent;
            Counted counted;
        };
        ext::SharedPtr<Tree> root(new Tree);
        root->child.reset(new Tree);
        root->child->parent = root;
        CHECK(root.use_count() == 1 && root->child->parent.lock().get() == root.get());
    }
    CHECK(live_blocks == blocks_before);
    CHECK(Counted::alive == 0);
}

// Each thread writes its own plain slot, and the destructor reads all of them. Those reads are
// free of data races only when drop_strong uses release and acquire order.
struct Slots {
    int slot[4] = {};
    std::atomic<int>* total;
    explicit Slots(std::atomic<int>* t) : total(t) {}
    ~Slots() { *total += slot[0] + slot[1] + slot[2] + slot[3]; }
};

void test_threads() {
    const long blocks_before = live_blocks;
    std::atomic<int> wrong{0}, total{0};
    const int rounds = 300, copies = 50;
    for (int round = 0; round < rounds; ++round) {
        ext::SharedPtr<Slots> root(new Slots(&total));
        ext::WeakPtr<Slots> weak(root);
        std::atomic<bool> go{false};
        std::vector<std::thread> threads;
        for (int t = 0; t < 4; ++t) {
            // Each thread gets its own handles.
            threads.emplace_back([mine = root, weak, t, &go, &wrong]() mutable {
                while (!go.load(std::memory_order_relaxed)) std::this_thread::yield();
                for (int k = 0; k < copies; ++k) {
                    ext::SharedPtr<Slots> copy = mine;
                    ++copy->slot[t];
                }
                mine.reset();
                // This lock races with the last owner. It gives a live target or nothing.
                if (ext::SharedPtr<Slots> late = weak.lock()) {
                    if (late->slot[t] != copies) ++wrong;
                }
            });
        }
        root.reset();
        go.store(true, std::memory_order_relaxed);
        for (std::thread& t : threads) t.join();
        if (!weak.expired()) ++wrong;
    }
    CHECK(wrong == 0);
    CHECK(total == rounds * 4 * copies);  // each target was destroyed once, after every write
    CHECK(live_blocks == blocks_before);
}

int main() {
    test_rules<SharedPtr>();
    test_rules<ext::SharedPtr>();
    test_random<SharedPtr>();
    test_random<ext::SharedPtr>();
    test_deleter_and_weak();
    test_threads();
    std::printf("%d checks, %d failures\n", checks, failures);
    return failures ? 1 : 0;
}
