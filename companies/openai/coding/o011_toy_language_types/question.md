# o011: Toy language type system with generic inference

**Metadata:** kind coding, topic backtracking and recursion, roles SWE and RE, level untagged, round phone screen (60 minutes), difficulty medium, frequency label high, reported month Jul 2026, mentions 9 linked discussions, source a reported OpenAI interview (Jul 2026).

**Note on the source:** The source gives the interface, both parts, the error rules and the six examples of the main problem. The checks on bad input, the follow-ups and the practice version in Variants 1 to 3 were written for this bank.

**What the source says about the round:** Speed, correct code and passing tests matter more than optimization. A good practice target is 40 minutes. This is not a parsing problem, so you build the type objects directly in Python.

## Problem

You are building the type checker for a small programming language. The language has these kinds of type:

- **Primitive:** This is a built-in type. The full list is `bool`, `char`, `float`, `int` and `str`.
- **Generic:** This is a type parameter such as `T1` or `T2`. It stands for a type that is not known yet. One source example also uses the names `T` and `S`, so any name outside the list of primitives is a generic.
- **Tuple:** This is an ordered list of item types. An item can be any of these three kinds, so tuples nest.

A function signature has an ordered list of parameter types and one output type. Generics may appear in both places.

You write two classes and one function:

```python
class Node:
    def __init__(self, node_type: str | list["Node"]) -> None: ...   # a name, or the items of a tuple
    def __str__(self) -> str: ...
    def __eq__(self, other) -> bool: ...                              # two types are equal when their texts are equal

class Function:
    def __init__(self, parameters: list[Node], output_type: Node) -> None: ...
    def __str__(self) -> str: ...

def get_return_type(parameters: list[Node], function: Function) -> Node: ...
```

**Part 1, text:** A name prints as itself. A tuple prints as `[t1,t2]`, with no space after the comma. A function prints as `(p1,p2) -> returnType`, with no space after the comma and one space on each side of the arrow.

**Part 2, the type of a call:** `get_return_type` receives the concrete types at one call and the signature. The concrete types never contain a generic. The function returns the output type with each generic replaced by the type that it stands for. The call is an error in these three cases:

- The number of parameters is wrong.
- A concrete part of the signature does not match the type at that place.
- One generic would stand for two different types in the same call.

The source also expects four helpers. The tests use the first three names with these signatures, and `clone` is a method of `Node`.

| Helper | Meaning |
|---|---|
| `bind_generics(func_param, actual_param, binding_map)` | matches one parameter with its concrete type and adds new generics to `binding_map`, a dictionary from name to `Node` |
| `substitute_generics(node, binding_map)` | returns the node with every generic replaced |
| `is_generic_type(node)` | tells whether the node is a generic or has one anywhere inside it |
| `clone()` | returns an equal node that shares no object with the original. The result of a call must not share objects with its inputs. |

## Examples

The source gives these six cases. The signature column uses the text format of Part 1.

| # | Signature | Parameters at the call | Result |
|---|---|---|---|
| 1 | `(T1,T2,int,T1) -> [T1,T2]` | `int`, `str`, `int`, `int` | `[int,str]` |
| 2 | `([T1,float],T2,T3) -> [T3,T1]` | `[str,float]`, `[int,str]`, `int` | `[int,str]` |
| 3 | `(T1,T1) -> T1` | `int`, `str` | error, because `T1` cannot be both |
| 4 | `(T1,T2,int,T1) -> [T1,T2]` | `int`, `str`, `float`, `int` | error, because the third parameter must be `int` |
| 5 | `([T1,float],T1) -> [T1,[T1,float]]` | `[str,float]`, `str` | `[str,[str,float]]` |
| 6 | `([[T,float],T],S) -> [S,T]` | `[[str,float],str]`, `[float,int]` | `[[float,int],str]` |

These cases are mine:

| Signature | Parameters at the call | Result |
|---|---|---|
| `(T1,str) -> T1` | `int` | error, because one parameter is missing |
| `([T1,T2]) -> T1` | `[int]` | error, because the tuple lengths differ |
| `(T1) -> T2` | `int` | error, because nothing determines `T2` |

## Constraints

- The source states no size limits. Types in this entry are nested up to 200 levels, where a primitive or a generic has depth 1.
- In the practice version, a type deeper than `MAX_DEPTH = 200` levels raises `ValueError`. The classes `Node` and `Function` do not check the depth.
- The solution uses the Python standard library only.

## Variants

**Spaced text (from the source):** A minority of reports puts one space after each comma, as in `[t1, t2]` and `(p1, p2) -> ret`. Ask for the format before you compare strings. Here `to_str(comma=",")` on both classes takes the separator, and `to_str(", ")` gives the spaced form. The source also writes the parameter list of a signature in square brackets at some places, so confirm the brackets too.

**The bank's own practice version:** It has one class per kind of type: `Primitive`, `Generic`, `TupleType` and `FunctionType`, with the common parent `Type`. `infer_return(function, args)` plays the role of `get_return_type`, and an invalid call raises `InferenceError`. Do this part only after the main problem. Its text format puts one space after each comma.

1. **Types as text:** Implement `format_type(t)`, `parse_type(text)` and `infer_return_text(function, args)`. A tuple is written `[int, T1]`, and a function is written `(T1, [T2]) -> T2`. Malformed text raises `ValueError`. The source says that the real round has no parser.
2. **Function values:** A parameter, an argument or a return type may itself be a function type. For example, `((T1) -> T2, T1) -> T2` called with `(int) -> str` and `int` gives `str`.
3. **Generic arguments:** Implement `infer_return_open(function, args)`, where the arguments may contain generics that belong to the caller. The caller's `T1` and the signature's `T1` are different unknowns. Return the most general type of the call.

Examples of the practice version, all written for this bank:

| # | Signature | Argument types | Result |
|---|---|---|---|
| P1 | `(int, [int, str]) -> bool` | `int`, `[int, str]` | `bool` |
| P2 | `(T1, [T2, [int, T1]]) -> [T2, T1]` | `str`, `[bool, [int, str]]` | `[bool, str]` |
| P3 | `(T1) -> [T1, T1]` | `[int, str]` | `[[int, str], [int, str]]` |
| P4 | `(T1, T1) -> T1` | `int`, `str` | error, because `T1` cannot be both |
| P5 | `(T1, str) -> T1` | `int` | error, because one argument is missing |
| P6 (Variant 3) | `(T1, [T1, T2]) -> T2` | `int`, `[T1, [T1, T5]]` | `[int, T1]` |

## Follow-ups

The source reports no follow-ups. These were added for this bank.

1. How would you make the error message useful to a person who wrote a long call?
2. An argument can itself be a call, as in `f(g(x), y)`. How do you type a whole expression?
3. How would you add subtyping, for example so that an `int` is accepted where a `float` is expected?
4. How would you support overloaded functions, where one name has several signatures?
5. What breaks when types are very deep or very large?
6. What changes when a generic has a constraint, for example that `T1` must be a number?

## Assumptions

For the main problem:

- **Error classes:** A wrong count, a mismatch and an undetermined generic raise `TypeError`. A conflict raises `ConflictError`, which is a subclass of `TypeError`. The source names the two kinds of error in its examples, and the subclass is my choice.
- **Order of checks:** The check of the count comes first, and the check for concrete parameters comes second. Parameters are then matched from left to right, and the first error is reported.
- **Concrete parameters:** The source promises that the actual parameters are concrete. A generic in them raises `ValueError`.
- **Undetermined generic:** An output type with a generic that no parameter determines raises `TypeError`. The source does not mention this case. A generic that appears only in the parameters causes no error.
- **Names:** A name must be a Python identifier, so `Node("[int]")` raises `ValueError`. Without this rule, a name and a tuple could have the same text. A name such as `Int` is a generic, because it is not in the list of primitives.
- **Empty cases:** The empty tuple prints as `[]` and matches only itself. A function may have zero parameters.
- **Order and length:** `[int]` is different from `int`, and `[int,str]` is different from `[str,int]`. No primitive converts to another one.
- **Scope of a generic:** A generic stands for one type within one call. The next call starts fresh.

For the practice version:

- **Generic names:** A generic name is the letter `T` followed by a positive number with no leading zero.
- **Argument count:** A wrong number of arguments raises `InferenceError`, and this check runs before the check for concrete arguments.
- **Bad input:** In `infer_return`, an argument that contains a generic raises a plain `ValueError`, because the caller broke the contract. In both `infer_return` and `infer_return_open`, a first input that is not a `FunctionType` and an argument that is not a `Type` also raise `ValueError`.
- **Undetermined generic:** `infer_return` raises `InferenceError` when the return type uses a generic that no argument determines.
- **Function types:** They match part by part, with equal parameter counts and exact equality of every part.
- **Text format:** Only the ASCII space is allowed between tokens. A trailing comma is an error. The arrow groups to the right, so `(int) -> (str) -> bool` returns a function.
- **Variant 3 names:** Generics left in the result are renamed `T1`, `T2` and so on, in the order in which they first appear in the result. An undetermined return generic stays generic there, and it is not an error.
- **Variant 3 self reference:** A call that would force a type to contain itself raises `InferenceError`.
- **Too deep results:** A result deeper than `MAX_DEPTH` raises a plain `ValueError`.
