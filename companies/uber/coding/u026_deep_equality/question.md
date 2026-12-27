# u026: Deep equality of two structs or classes

**Kind:** coding | **Topic:** backtracking and recursion | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding, 60 minutes | **Difficulty:** medium | **Reported:** Jun 2026 | **Mentions:** 1

**Source:** a reported Uber interview (Jun 2026). Only a short summary was available. It gives the task and a list of points to clarify. It gives no signature, no examples and no limits. The signatures, examples, constraints and rules below are mine.

## Problem

You receive two instances of a struct or a class. Decide whether they are identical, and return a boolean.

The prompt is vague on purpose, so the first part of the round is to agree on what "identical" means. This entry fixes one contract and asks for `deep_equal(left, right)`.

- Two values are equal when they have exactly the same type and equal contents.
- For an instance of a class, the contents are its instance fields. The same field names must be present on both sides, and each field must hold equal values. The order in which fields were set does not matter.
- A field may hold a scalar, null, a collection or another instance, nested to any depth.
- Lists compare in order. Dicts compare by key, and sets compare by member, both without regard to order.
- An object may refer back to itself, directly or through other objects. The function must still finish.

## Examples

All examples are mine. The source has none. `Trip` has the fields `rider`, `stops` and `fare`, and `Point` has `x` and `y`.

| Left | Right | Result | Reason |
|---|---|---|---|
| Trip("Ana", [Point(1, 2), Point(3, 4)], 12.5) | a separate copy with the same values | True | Contents match. |
| Trip("Ana", [Point(1, 2), Point(3, 4)], 12.5) | the same, but the last point is Point(3, 5) | False | One nested field differs. |
| fields a = 1, b = 2 | fields set in the order b = 2, a = 1 | True | Field order does not matter. |
| fields a = 1, b = None | field a = 1 only | False | A null field is present, and a missing field is not. |
| u and v refer to one Point(0, 0) | u and v refer to two separate Point(0, 0) | True | Only the contents count. |
| a node with value 7 whose `next` is itself | another such node | True | The function must finish. |
| 1 | 1.0 | False | The types differ. |

## Constraints

- The two inputs together may hold about $10^5$ objects.
- Nesting may be about $10^5$ levels deep.
- The inputs must not be changed.

## Variants

The source asks candidates to clarify which fields count, floats and custom equality, to test repeated references, and to say when a comparison is shallow on purpose. I turned those points into code tasks.

1. **Shallow comparison:** Write `shallow_equal(left, right)`. The types must match and the direct parts must match. A simple part matches by value. A nested object or collection matches only when both sides refer to the same object.
2. **Changed contract:** Write `deep_equal_with(left, right, *, ignored_fields=(), float_tolerance=0.0, rules=None)`. It skips the named instance fields. It accepts two floats that differ by at most `float_tolerance`. `rules` maps a type to a function that decides equality for that type.
3. **Repeated references count:** Write `same_structure(left, right)`. It is True when `deep_equal` is True and the references are shared in the same way. So `[p, p]` matches `[q, q]`, and it does not match two separate copies of `p`.
4. **Explain the answer:** Write `first_difference(left, right)`. It returns None when the values are equal. Otherwise it returns the path of one difference, such as `root.stops[1].y` or `root['k'][0]`.

## Follow-ups

The source lists no follow-up questions. These are mine, and they build on the points that it says to clarify.

1. When is shallow equality the right choice?
2. Should the function call a class's own equality method when there is one?
3. How do null, NaN and negative zero behave?
4. If this becomes the class's equality method, what must happen to its hash?
5. How would you compare one object against millions of others?
6. How would you do this in a language without reflection?
7. Which tests would you write first?

## Assumptions

- **Exact types:** 1, 1.0 and True are all different from each other. An instance of a child class never equals an instance of its parent. A list never equals a tuple.
- **Fields:** Fields are what the instance itself stores, in `__dict__` or in `__slots__`, including inherited and private ones. Class attributes and properties do not count. A slot that was never set is a missing field.
- **Own equality method:** `deep_equal` ignores a user class's own `__eq__`. Variant 2 can bring it back through `rules`.
- **Floats:** The base comparison is exact. NaN equals NaN, also inside a complex number or a `Decimal`, so that every value equals its own copy. 0.0 equals -0.0. In variant 2, a difference of exactly `float_tolerance` still matches. An infinity matches only the same infinity.
- **Keys and set members:** These also compare by exact type, so `{1: "x"}` differs from `{1.0: "x"}`. They may be scalars, values such as dates, or tuples of these. Extra fields on a key or a member do not count. Any other key, and a NaN key, raises `ValueError` when the comparison reaches it. The tolerance, the ignored names and the rules do not apply to keys and members.
- **Hidden state:** Some built-in types keep state that is not visible as fields, such as dates, functions and exceptions. Their own `==` decides, after the type check. If your class extends such a type, for example `int` or `date`, the base type's `==` must hold and the added fields must match too. In variants 1 and 3 such an instance counts as an object, and not as a simple part.
- **Subclasses of collections:** They compare by items and also by their own instance fields. An `OrderedDict` follows the dict rule, so its order does not matter. Settings such as the `maxlen` of a `deque` or the `default_factory` of a `defaultdict` do not count.
- **Cycles:** Two values are equal when no finite path of steps leads to a difference. A one-node ring of value 1 therefore equals a three-node ring of value 1.
- **Same object:** An object always equals itself, and `deep_equal` does not need to look inside it.
- **Rules:** A rule applies to its exact type, after the type check. It must accept two references to the same object. A rule on a type replaces all other handling of that type.
- **Bad options:** A negative, infinite or NaN tolerance raises `ValueError`. So does one plain string given as `ignored_fields`, or a rule that is not a function.
- **Repeated references:** In variant 3, tuples and frozensets may be shared differently, because Python may reuse them freely. All other collections and instances count.
- **Path:** When there are several differences, any one of them may be returned. A difference in type, length, key set or field names is reported at the object that holds it. The path of the two inputs themselves is `root`.
- **Threads:** Nobody changes the inputs during the call.
