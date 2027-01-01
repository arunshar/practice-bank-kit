# o011: Toy language type system with generic inference

**Metadata:** kind coding, topic backtracking and recursion, roles SWE and RE, level untagged, round untagged (60 minutes), difficulty medium, frequency label high, reported month not shown, mentions 9 linked discussions, source a reported OpenAI interview (month not shown).

**Note on the source:** Only a two-sentence summary was available. It names primitives, generics, nested tuples and function signatures, and it names the core task of inferring the type of a call. It gives no class names, no text format, no error rules and no examples. The interface below, every example, every variant and every follow-up were written for this bank.

## Problem

You are building the type checker for a small programming language. The language has these kinds of type:

- **Primitive:** This is a built-in type. The full list is `bool`, `char`, `float`, `int` and `str`.
- **Generic:** This is a type parameter such as `T1` or `T2`. It stands for a type that is not known yet.
- **Tuple:** This is an ordered list of item types. An item can be any type, so tuples nest.
- **Function signature:** This is an ordered list of parameter types and one return type. Generics may appear in both places.

The classes `Primitive`, `Generic`, `TupleType` and `FunctionType` represent these types, and `Type` is their common parent.

Implement `infer_return(function, args)`. The first input is a function signature. The second input is the list of concrete argument types at one call. The function returns the concrete type of the call result.

A call is valid when each generic can stand for one concrete type, so that every parameter type becomes equal to its argument type. A generic must stand for the same type everywhere in that call. The result is the return type with each generic replaced by the type that it stands for. An invalid call raises `InferenceError`.

## Examples

These examples were written for this bank. Square brackets show a tuple, and `(A, B) -> R` shows a function.

| # | Signature | Argument types | Result |
|---|---|---|---|
| 1 | `(int, [int, str]) -> bool` | `int`, `[int, str]` | `bool` |
| 2 | `(T1, [T2, [int, T1]]) -> [T2, T1]` | `str`, `[bool, [int, str]]` | `[bool, str]` |
| 3 | `(T1) -> [T1, T1]` | `[int, str]` | `[[int, str], [int, str]]` |
| 4 | `(T1, T1) -> T1` | `int`, `str` | error, because `T1` cannot be both |
| 5a | `(T1, str) -> T1` | `int` | error, because one argument is missing |
| 5b | `([T1, T2]) -> T1` | `[int]` | error, because the tuple lengths differ |
| 5c | `(T1) -> T2` | `int` | error, because nothing determines `T2` |

Example 6 belongs to Variant 3. The signature is `(T1, [T1, T2]) -> T2`, and the arguments are `int` and `[T1, [T1, T5]]`. The result is `[int, T1]`.

## Constraints

- The source states no size limits.
- A type may be nested up to `MAX_DEPTH = 200` levels, where a primitive or a generic has depth 1. A deeper type raises `ValueError`.
- A generic name is the letter `T` followed by a positive number with no leading zero.
- The solution uses the Python standard library only.

## Variants

The source reports no variants. These three were added for this bank.

1. **Types as text:** Implement `format_type(t)`, `parse_type(text)` and `infer_return_text(function, args)`. A tuple is written `[int, T1]`, and a function is written `(T1, [T2]) -> T2`. Malformed text raises `ValueError`.
2. **Function values:** A parameter, an argument or a return type may itself be a function type. For example, `((T1) -> T2, T1) -> T2` called with `(int) -> str` and `int` gives `str`.
3. **Generic arguments:** Implement `infer_return_open(function, args)`, where the arguments may contain generics that belong to the caller. The caller's `T1` and the signature's `T1` are different unknowns. Return the most general type of the call.

## Follow-ups

The source reports no follow-ups. These were added for this bank.

1. How would you make the error message useful to a person who wrote a long call?
2. An argument can itself be a call, as in `f(g(x), y)`. How do you type a whole expression?
3. How would you add subtyping, for example so that an `int` is accepted where a `float` is expected?
4. How would you support overloaded functions, where one name has several signatures?
5. What breaks when types are very deep or very large?
6. What changes when a generic has a constraint, for example that `T1` must be a number?

## Assumptions

- **Interface:** The names of the classes and functions are choices made here, because the source gives none.
- **Equality:** Two types are equal when they have the same shape and the same names. `[int]` is different from `int`, and `[int, str]` is different from `[str, int]`.
- **No conversion:** Primitives match only by exact name, so `int` does not match `float` or `bool`.
- **Empty cases:** The empty tuple `[]` is a valid type and matches only itself. A function may have zero parameters.
- **Argument count:** A wrong number of arguments raises `InferenceError`, and this check runs before the check for concrete arguments.
- **Concrete arguments:** In `infer_return`, an argument that contains a generic raises a plain `ValueError`, because the caller broke the contract. In both `infer_return` and `infer_return_open`, a first input that is not a `FunctionType` and an argument that is not a `Type` also raise `ValueError`.
- **Undetermined generic:** `infer_return` raises `InferenceError` when the return type uses a generic that no argument determines. A generic that appears only in the parameters causes no error.
- **Scope of a generic:** A generic stands for one type within one call. The next call starts fresh.
- **Function types:** They match part by part, with equal parameter counts and exact equality of every part.
- **Text format:** Only the ASCII space is allowed between tokens. A trailing comma is an error. The arrow groups to the right, so `(int) -> (str) -> bool` returns a function.
- **Output text:** `format_type` writes one space after each comma and one space on each side of the arrow.
- **Variant 3 names:** Generics left in the result are renamed `T1`, `T2` and so on, in the order in which they first appear in the result. An undetermined return generic stays generic there, and it is not an error.
- **Variant 3 self reference:** A call that would force a type to contain itself raises `InferenceError`.
- **Too deep results:** A result deeper than `MAX_DEPTH` raises a plain `ValueError`.
