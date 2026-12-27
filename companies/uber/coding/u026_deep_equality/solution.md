# u026: Solution

**Clarifying questions:**

1. Does "identical" mean the same object in memory or the same contents? I assume the same contents.
2. Must the types match exactly? Can a child class equal its parent? I assume an exact match.
3. Do all fields count, including private ones, caches and timestamps?
4. Is a missing field different from a null field? I assume yes.
5. Do lists compare in order? Do dicts and sets ignore order?
6. Are floats exact, or is there a tolerance? Does NaN equal NaN?
7. Should a class's own equality method be used?
8. Can objects form a cycle, and does it matter whether a reference is shared?

**Brute force:** Recurse over both values together. Check the type, then the field names, then each child. This is short and right for small trees. It has three problems. It never ends on a cycle. It passes Python's default limit of 1000 frames on deep input. It also repeats work when one object is reachable by many paths. A chain of $k$ lists that each hold the next list twice has $2^k$ paths, so the time is $O(2^k)$.

**Optimal approach:** Walk both values in step, with an explicit stack of pairs still to compare.

1. Pop a pair. If the types differ, return False.
2. If the value has no parts, compare it directly.
3. If this pair is already known to need no more work, skip it.
4. Otherwise mark the pair first, and then push its children. A difference in length, keys or field names returns False.
5. When the stack is empty, return True.

Marking before visiting ends the walk on cycles. The key insight is that we may assume that a pair is equal while we check it. If the assumption is wrong, some pair on the stack will show the difference.

A plain set of visited pairs is right, but it can be slow. A ring of 9,999 equal nodes against a ring of 10,000 forces 99,990,000 pairs, because the two lengths share no factor. Equality is transitive, so union-find does better. If A matches B and B matches C, then A and C need no check of their own. Each new pair joins two groups, so at most $V - 1$ pairs are expanded for $V$ objects.

**Why it is correct:** Every pair on the stack was reached by following the same steps from both inputs, so a returned False always comes from a real mismatch. For True, look at the final groups. Every joined pair agreed on type, size, keys and simple values, and its children landed in the same groups. These local checks are transitive, so any two objects in one group agree locally and have children in matching groups. No path of steps can then lead from the two inputs to a difference.

**Why it is optimal:** Take two separate lists of $k$ integers that are equal. If an algorithm answers True without reading one of the $2k$ slots, changing that slot makes the answer wrong. So $\Omega(n)$ reads are needed in the worst case. The walk is within the inverse Ackermann factor $\alpha(n)$ of that bound, and $\alpha(n)$ is at most 4 for any real input.

**Complexity:** Let $n$ be the number of objects, fields and items reachable from both inputs. The time is $O(n\,\alpha(n))$ expected, because dicts are used, and the space is $O(n)$. This counts the comparison of two scalars as one step, although a long string costs its length. An object may be expanded more than once, but matched objects have equal sizes. A group of $g$ objects of size $L$ therefore creates at most $(g-1)L$ child pairs, which is below the total size of the group.

**Variants:**

1. **Shallow comparison:** Compare the type and the field names, then each direct part. A nested part must be the same object. The time is linear in the number of direct parts.
2. **Changed contract:** The walk is the same, with three hooks. The trap is the tolerance. "Close enough" is not transitive: with tolerance 1, 0 is close to 1 and 1 is close to 2, but 0 is not close to 2. Union-find would then skip a pair that really differs. The code switches to the set of exact pairs whenever a tolerance or a rule is given. The worst case becomes the number of distinct pairs that meet, which is at most $V_1 V_2$.
3. **Repeated references count:** Keep two maps, left to right and right to left. When a pair meets an object that is already matched to another partner, return False. The shortcut "the same object equals itself" must go. In `[s, s[0]]` against `[s, [1]]`, the child of `s` has to be matched when `s` is visited, or the mismatch is missed. Each object is matched once, so the walk is linear, apart from tuples shared in different ways.
4. **Explain the answer:** Store with each stack entry a link to its parent path and one step. Extending a path then takes $O(1)$, and the text is built only once, for the difference that is returned.

**Follow-ups:**

1. **When is shallow equality right?** It fits when nested objects are immutable or shared by design, such as a user interface that redraws only when a reference changes. It is also right when nested objects are entities with their own identity. I would put "shallow" in the function name, so that nobody mistakes it for the deep version.
2. **Should a class's own method be used?** It knows the business meaning, for example that a cached value does not matter. It can also be wrong or shallow, and it can recurse without end on a cycle. In Python and Java the inherited default compares identity, so a blind call gives False for equal copies. I ignore it by default and let the caller name the types to trust through `rules`.
3. **Null, NaN and negative zero:** Null equals only null, and a missing field is not null. IEEE 754 says that NaN is not equal to itself. I treat NaN as equal to NaN, because an object that differs from its own copy is a poor result for tests and caches. Negative zero equals zero under `==`. A caller who needs bit equality should compare the bits.
4. **What happens to the hash?** Equal objects must have equal hashes. The hash must use only fields that equality uses, and those fields must not change while the object is a key. Python sets `__hash__` to None when a class defines `__eq__` alone. A tolerance cannot be combined with a useful hash, because chains of close values would all need one hash.
5. **One object against millions:** Compute a digest of a canonical form of each object and store it. Compare digests first, and run the deep walk only when they match. A different digest proves a difference, provided that the canonical form follows the same contract. The digest must be updated when an object changes. Cheap checks such as type and size come first.
6. **No reflection:** Write or generate one comparison per type. C++20 can do this with `bool operator==(const T&) const = default;`. That default compares pointer members by address, so owned pointers need their own code. Comparing raw bytes with `memcmp` is unsafe, because padding bytes and pointers may differ and floats have special cases. Generated code usually runs faster than reflection.
7. **Which tests first?** I would start with equal copies, one nested difference, null against missing, reordered fields and different types. Then I would add a self reference, a shared reference and a very deep value. I would also check that swapping the inputs never changes the result.

**Pitfalls:**

- Python says `1 == 1.0 == True`, and dict lookup agrees. Keys need a type check too, which is why the code builds a token for each key.
- Comparing only the fields of the left object misses extra fields on the right.
- A test such as `getattr(obj, name, None)` hides the gap between a null field and a missing one.
- `__dict__` is absent on classes with `__slots__`, so reading only `__dict__` would call any two such objects equal.
- Types written in C, such as `functools.partial`, show no useful fields. Comparing their visible fields would call two different values equal.
- `types.SimpleNamespace` is also written in C, but its fields are its whole state. Its own `==` says that a field of 1 matches 1.0, and it fails with a `RecursionError` on a cycle. The code walks its fields like those of any other object.
- A subclass of `int` or `date` has both a hidden value and visible fields. Both must be compared.
- An id is only unique while its object is alive. The walk keeps each visited object until the end, because a freed object could pass its id to a new one.
- `functools.cached_property` stores its result as a field, so a copy with a filled cache differs from one without it. A `pathlib.Path` also caches its text in a slot. Use `ignored_fields`, or give a rule for the type.
- Locks and open files are compared by identity here, so two objects that each own a lock differ. Ignore that field.
- Keys that are tuples nested to a great depth are outside this design. Python already hashes such a tuple recursively when it builds the dict.

**How to say it in the interview:**

1. "The hard part is the contract, so I will settle it first: value equality, exact types, null is not missing, exact floats, and cycles are possible."
2. "I walk both objects together. At each pair I check the type, then the field names or keys, then the children."
3. "I mark a pair before I look inside it. This ends cycles, and it avoids repeated work on shared objects."
4. "I use an explicit stack, so deep nesting does not hit the recursion limit. I start with a set of visited pairs, and union-find makes the worst case almost linear."
5. "If you want a float tolerance, I go back to the set of pairs, because closeness is not transitive."
6. "Now I will write tests: equal copies, one nested change, null against missing, reordered fields, a shared reference and a cycle."
