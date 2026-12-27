# b049: Build a simple shared pointer in C++, solution

The interview answer is `shared_ptr.h`, and `test_shared_ptr.cpp` tests it. `shared_ptr_ext.h` holds the extensions. `solution.py` is a Python model of the same rules for drills. The source examples are correct, and both versions pass them.

**Clarifying questions:**

1. Does one thread use the pointer, or several? I assume one thread first, and I offer atomic counts as an extension.
2. Do you want weak pointers or custom deleters? I leave them out until you ask.
3. What should `*p` do on an empty handle? I use an `assert`, as a debug check.
4. What should `p.reset(p.get())` do? I treat it as a caller error and assert.
5. May the class allocate a small block for each object? I assume yes. If `T` could hold its own count, no extra block would be needed.

**Brute force:** Keep one global list of all live handles. To drop an owner, remove its handle and scan the list for another handle with the same target. Delete the target when none is left. With $H$ live handles, a scan costs $O(H)$ time, and the list takes $O(H)$ space. The randomized Python test uses this owner scan as its reference.

**Optimal approach:** Give each target one small heap block, the control block, that stores the owner count. Each handle holds two pointers: one to the target and one to the control block.

The key insight is about where the count lives. A count stored inside a handle would be a private copy, and it would go stale when another handle leaves. All owners need to read and change the same number, so that number sits in one shared place outside of them.

The invariant is short. Both members are null, or both are set and the count equals the number of handles that point to the block. Each operation keeps it:

- **Construct from raw:** Allocate a block with count 1. A null pointer gets no block.
- **Copy construct:** Copy both pointers and add 1.
- **Move construct:** Take both pointers and set the source to null. The count stays the same, because one owner replaced another.
- **Release:** Save both pointers, clear the members, and subtract 1. At 0, delete the target and the block. The destructor calls this helper.
- **Assign and reset:** Build a temporary handle with the new value, swap it with `*this`, and let the temporary release the old target.

The swap is the part that removes most bugs. The new state is complete before the old target is touched, so self-assignment needs no special case. It also handles a source that lives inside the old target:

```cpp
SharedPtr& operator=(SharedPtr&& other) noexcept {
    SharedPtr(std::move(other)).swap(*this);
    return *this;
}
```

Here is `head = std::move(head->next)` on the list 1, 2, 3:

| Step | `head` | Temporary | `next` in node 1 |
|---|---|---|---|
| start | node 1 | none | node 2 |
| build the temporary from `other` | node 1 | node 2 | empty |
| swap | node 2 | node 1 | empty |
| the temporary is destroyed | node 2 | gone | deleted with node 1 |

A common version checks `this != &other`, releases the old target, and then reads `other`. In this example the release deletes node 1, so `other` is already freed memory. I ran that version under AddressSanitizer, and it reported a heap use after free on that line.

**Why it is optimal:** Each operation does a fixed number of steps, and no operation can take less than constant time. For memory, the handles could avoid the extra block only if the information about owners lived somewhere else. An intrusive count puts it inside `T`, which means that `T` must change. Links between the handles also work, but then `use_count()` has to walk the links unless a count is stored too. The control block costs one allocation for each target and works for any `T`.

The object is deleted exactly once for a simple reason. The count goes up only through an existing owner, so it cannot rise again after it reaches 0. It therefore reaches 0 once, and only that step deletes.

**Complexity:** Each operation takes $O(1)$ time, without the allocator and the destructor of `T`. Each target needs $O(1)$ extra space for its block. Each handle holds two pointers, which is 16 bytes on my 64-bit machine. Dropping the head of a list can start a chain of $n$ destructor calls, so that one call can cost $O(n)$ time and $O(n)$ stack.

**Variants:**

- **Thread safety:** `ext::SharedPtr` uses `std::atomic<long>`. An increment is relaxed, and a decrement uses `memory_order_acq_rel`. Follow-up 1 gives the reasons.
- **Custom deleter:** The control block becomes a small class template that holds the raw pointer and the deleter. A base class with a virtual `dispose()` hides the deleter type.
- **Weak pointer:** The control block gets a second count. The target dies when the strong count reaches 0, and the block dies when the weak count reaches 0.
- **Python model:** `ExtSharedPtr` and `WeakPtr` follow the same rules, with a lock in place of the atomics. Python frees the control block itself, so only the C++ test checks that no block leaks.

**Follow-ups:**

1. **How do you make the count thread-safe?** Make it atomic. The increment can be relaxed, because the caller already holds an owner, so the target cannot die during the copy. The decrement needs release order, so that this thread's writes to the target are visible to whichever thread deletes it. The last decrement also needs acquire order, so that the deleting thread sees the writes of all the others. `acq_rel` on `fetch_sub` covers both. Use the value that `fetch_sub` returns, because a separate load after it could show 0 to two threads. This protects the count and not the target. Two threads that touch the same handle also need a lock or an atomic handle when one of them writes.

2. **How do you store a custom deleter?** Put it in the control block and hide its type behind a virtual function. The type `SharedPtr<T>` then stays the same for every deleter, so handles with different deleters fit in one container. `std::unique_ptr` makes the opposite choice. Its deleter is part of the type, and that avoids the virtual call and the block.

3. **How does a weak pointer work?** It points to the same control block but does not raise the strong count. It solves ownership cycles. If a parent and a child own each other, neither count reaches 0, and both objects leak. A weak back link from the child breaks the cycle. The block must outlive the target, because a weak pointer still reads the strong count from it. That is the job of the second count. All strong owners together hold one weak count, and they return it after the target is destroyed. `lock()` must raise the strong count only when it is not 0, and it must do the check and the increment as one atomic step. A compare-and-swap loop does that.

4. **What about `p.reset(p.get())` or two handles from one raw pointer?** Both cases create a second control block for one object, so the object is deleted twice. The first case is easy to catch with an `assert`. The class cannot see the second case without a global table, so I document it. The usual advice is to wrap the result of `new` at once and to copy handles after that. `std::enable_shared_from_this` helps an object that must hand out handles to itself.

5. **What if the allocation of the count throws?** The caller has already given up the raw pointer, so a simple constructor leaks it. My constructor catches the exception, deletes the raw pointer, and throws again. `reset` builds its temporary first, so a failure leaves the old target in place. The C++ test makes this allocation fail and checks both facts.

6. **What does `std::make_shared` improve?** It puts the object and the control block in one allocation, which saves an allocation and improves locality. The cost is that a live weak pointer keeps the memory of the whole joint block, although the object itself is already destroyed. It also does not accept a custom deleter.

7. **What happens with a very long list?** Each node's destructor destroys the next handle, so the calls nest once for each node. The safe length depends on the compiler flags. On my machine, with an 8 MB stack, an unoptimized build handled 30,000 nodes and crashed at 50,000. The same program with `-O2` handled 100,000 nodes and crashed at 1,000,000. The fix is a loop: `while (head) head = std::move(head->next);`. It deletes one node at a time, and the C++ test runs it on 1,000,000 nodes. The Python model nests calls in the same way, and Python's default recursion limit is 1000.

**Pitfalls:**

- Do not release the old target before you read `other`. It may live inside the old target.
- A forgotten `delete` on the control block leaks a few bytes for each object. The tests count live allocations to catch it.
- Mark the move operations `noexcept`. `std::vector` copies the elements when it grows if their move can throw.
- Clear the members before the delete. The destructor of the object may reach the same handle.
- Keep the raw constructor `explicit`. An implicit one could take ownership of a pointer in a plain function call.
- A `lock()` that runs inside the destructor of the target must return an empty handle. The strong count is already 0 at that point, and the C++ test checks it.
- `assert` disappears when `NDEBUG` is defined, so it is a debug check and not a promise.
- `delete` on a base class pointer needs a virtual destructor. `std::shared_ptr<Base>(new Derived)` avoids this because it stores the original type, and my version does not.

**How to say it in the interview:**

1. "I will ask first whether you want thread safety, weak pointers or deleters. I will start with the single-thread version."
2. "Each handle has two pointers, one to the object and one to a shared control block with the count. The count must be shared, because a copy inside each handle would go stale."
3. "I write one release helper. It clears the members, lowers the count, and deletes at zero."
4. "Copy adds one owner. Move takes the pointers and leaves null behind, and it is `noexcept`. Both assignments build a temporary and swap, so self-assignment is safe, and so is `head = std::move(head->next)`."
5. "Now I trace the test: the count is 2 after a copy, then 1 after `b.reset()`, and the object is deleted once after `a.reset()`. I also check null, self-assignment, and a failed allocation of the block."
6. "If you want more, I would make the count atomic with relaxed increments and acquire-release decrements. Then I would add a weak count for `WeakPtr` and a virtual `dispose` for deleters."

**Run the C++ test:**

```bash
c++ -std=c++17 -Wall -Wextra test_shared_ptr.cpp -o "$TMPDIR/b049" && "$TMPDIR/b049"
```

It ran 75 checks with no failure and no warning. It also passed with `-fsanitize=address,undefined` and with `-fsanitize=thread`.
