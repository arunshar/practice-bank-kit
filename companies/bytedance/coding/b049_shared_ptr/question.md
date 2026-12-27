# b049: Build a simple shared pointer in C++

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** SWE (search and recommendation infrastructure). **Level:** 2026 summer intern. **Round:** one of three technical interviews, and the report does not say which one. **Reported month:** Sep 2026 (interview between Jan and Mar 2026). **Mentions:** 1. **Difficulty:** untagged.

**Source:** a reported ByteDance interview (Sep 2026). The report itself says only that one round asked for a shared pointer library. The interface below comes from an expanded question card, so the real round may have used a different one.

## Problem

Write a C++ class template `SharedPtr<T>`. Several `SharedPtr` objects can own one heap object together, and the class counts the owners. When the last owner goes away, the class deletes the object exactly once.

You may not use `std::shared_ptr`, `std::weak_ptr` or any other ready-made smart pointer.

The class must support these operations:

| Operation | Behavior |
|---|---|
| Construct from a raw pointer | The new handle becomes the only owner. |
| Copy construct, copy assign | Both handles own the same object afterward. |
| Move construct, move assign | Ownership passes to the destination, and the source becomes empty. |
| Destructor | This owner leaves. The last owner deletes the object. |
| `reset(T* ptr = nullptr)` | This handle drops its object and can take over a new raw pointer. |
| `get()` | It returns the raw pointer. |
| `use_count()` | It returns the number of owners. |
| `operator*`, `operator->` | They reach the object. |
| `explicit operator bool` | It is true when the handle is not empty. The source has it only in its suggested code. |

Self-assignment and null pointers must work, and no memory may leak.

**Python drill:** The interview answer is C++. The tests in this folder also check a Python model of the same rules, because Python has no destructor that runs at a fixed point. A target is any object with a `delete()` method. Write the class `SharedPtr` with these methods:

| C++ | Python model |
|---|---|
| `SharedPtr<T> p(raw);` | `p = SharedPtr(raw)`, where `None` is the null pointer |
| `SharedPtr<T> q(p);` | `q = p.copy()` |
| `SharedPtr<T> q(std::move(p));` | `q = p.move()` |
| `q = p;` | `q.copy_assign(p)`, which returns `q` |
| `q = std::move(p);` | `q.move_assign(p)`, which returns `q` |
| `*p`, `p->` | `p.deref()`, which raises `ValueError` for an empty handle |
| `p.~SharedPtr()` at the end of the scope | `p.destroy()` |
| `p.get()`, `p.use_count()`, `p.reset(raw)`, `if (p)` | the same names and `bool(p)` |

## Examples

**Example 1 (from the source):** `SharedPtr<int> p(new int(42));` is a valid construction. It leaves one owner, and `*p` is `42`.

**Example 2 (from the source):** This run follows one integer from its creation to its delete.

| Step | Result |
|---|---|
| `SharedPtr<int> a(new int(10));` | `a.use_count()` is `1` |
| `SharedPtr<int> b(a);` | `a.use_count()` is `2`, and `*b` is `10` |
| `b.reset();` | `a.use_count()` is `1` |
| `a.reset();` | the integer is deleted, and this happens exactly once |

**Example 3 (mine):** Each row continues from the row above it.

| Step | Result |
|---|---|
| `SharedPtr<int> a(new int(1));` | `a.use_count()` is `1` |
| `SharedPtr<int> b(std::move(a));` | `a` is empty with count `0`, and `b.use_count()` is `1` |
| `b = b;` | nothing changes |
| `b = SharedPtr<int>(new int(2));` | the integer 1 is deleted, and `*b` is `2` |

**Example 4 (mine):** Let `Node` have a member `SharedPtr<Node> next`, and let `head` own the list 1, 2, 3. After `head = std::move(head->next);`, node 1 is deleted once. `head` then owns node 2, and node 2 still owns node 3.

## Constraints

- The code is C++ only.
- Each operation takes $O(1)$ time, without the cost of the destructor of `T`.
- One thread uses the class in the base problem.
- Weak pointers, custom deleters and thread-safe counts are out of scope unless the interviewer asks for them.

## Variants

1. **Thread safety (from the source):** Handles in different threads share one object. Make the count updates atomic, and explain the memory order of each one.
2. **Custom deleter (implied by the source):** The constructor and `reset` also take a callable that replaces `delete`.
3. **Weak pointer (implied by the source):** Add `WeakPtr<T>`, which watches an object without owning it. It needs `lock()`, `expired()` and `use_count()`.

The Python model has two more classes for these variants. `ExtSharedPtr(raw, deleter)` has every method of `SharedPtr`, and its `reset(raw, deleter)` takes a deleter too. `WeakPtr(owner)` has `lock`, `expired`, `use_count`, `copy` and `reset`.

## Follow-ups

The source names only the three extensions as possible follow-ups. I added the rest.

1. How would you make the count safe across threads? Which memory orders do you need?
2. How do you store a custom deleter without changing the type `SharedPtr<T>`?
3. How does a weak pointer work, and which problem does it solve?
4. (Mine) What happens in `p.reset(p.get())`, or when two handles are built from one raw pointer?
5. (Mine) What happens if the allocation of the count throws an exception?
6. (Mine) What does `std::make_shared` improve?
7. (Mine) What happens when a very long linked list of shared pointers is destroyed?

## Assumptions

1. An empty handle has a null pointer and a count of 0. A handle built from a null pointer is empty.
2. The constructor from a raw pointer is `explicit`.
3. Self-copy and self-move change nothing. The standard only promises a valid state for most types after a self-move, so this is a stated choice.
4. `reset` with the pointer that the handle already holds is a caller error. The C++ code has an `assert` for it, and the Python model raises `ValueError` and changes nothing. `reset(nullptr)` on an empty handle is fine.
5. Two handles built separately from one raw pointer are a caller error that the class does not detect. The second group of owners deletes the object again.
6. Access through an empty handle is a caller error. The C++ code has an `assert`, and the Python model raises `ValueError`.
7. If the allocation of the count throws, the constructor deletes the raw pointer and passes the exception on. `reset` then leaves the handle as it was.
8. A handle is already empty when it triggers the delete of its object, so the destructor of the object can safely reach that handle.
9. A custom deleter is not called for a null pointer. `std::shared_ptr` differs here, because it does own a null pointer when it gets one with a deleter.
10. The destructor of `T` and the deleter do not throw. Array types such as `T[]` are not supported.
11. `use_count()` is only a snapshot when several threads are active.
