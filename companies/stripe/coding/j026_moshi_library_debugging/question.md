# j026: Moshi JSON library debugging (Java)

**Kind:** coding | **Topic:** backtracking and recursion | **Roles:** SWE | **Level:** untagged | **Round:** onsite debugging round, 45 to 60 minutes | **Difficulty:** medium | **Reported month:** Aug 2026 | **Mentions:** 2

**Source:** a reported Stripe interview (Aug 2026). The source describes the round, the setup and one usage example. It does not list the planted bugs and it does not show any of the code. The Python starter, its six bugs and examples 2 to 8 are this bank's own practice material, and they are not the reported bugs.

## Problem

You receive a copy of Moshi, the JSON library for Java and Android from Square. Somebody has planted bugs in it. The project has a large test suite, and some of the tests fail. Use the tests to find the bugs, repair them, and explain your reasoning aloud while the interviewer watches.

The round checks four skills: working in code that you have never seen, reading non-trivial code fast, using tools to narrow down an error, and explaining each step. You do not need to know Moshi before the round.

**The real setup:** The language is Java. You get an archive through a link at the start and run it on your own computer, with your screen shared. The folder is called `debug-moshi`.

```bash
./gradlew build
./gradlew test
./gradlew test --tests "ClassName.testMethodName"
```

**What the library does:** It turns JSON into typed Java or Kotlin objects and back. It has a streaming reader for large files and accepts custom adapters. `@Json` gives a field another name in the document. `@JsonQualifier` selects a special adapter for one field. The library is strict about nulls and missing data.

**The practice version:** `buggy_starter.py` is a one-file Python model with the same layers. It has six separate bugs. In the starter, 19 of the 56 tests fail. The tests are correct, so repair the library only.

```bash
cp buggy_starter.py exercise.py
practicebank test j026
practicebank blank j026 --force     # bring back the blank exercise
```

To run one test, copy the starter to a scratch folder as `solution.py`, next to `test_solution.py`. Then run `practicebank test j026 --target solution.ExampleTest.test_example_2_unicode_escape`.

**The API:** Keep these names and parameters.

- `Moshi(factories=())` has `adapter(type_, qualifiers=())` and `next_adapter(skip_past, type_, qualifiers=())`.
- A factory is a function `factory(type_, qualifiers, moshi)`. It returns a `JsonAdapter`, or `None` when it does not handle the request. Earlier factories win, and the built-in ones come last. `next_adapter` asks only the factories after `skip_past`, so a factory can wrap the adapter that would have been used without it.
- `JsonAdapter` has `read(reader)`, `write(writer, value)`, `from_json(text)`, `to_json(value, serialize_nulls=False)` and `null_safe()`. A custom adapter defines `read` and `write`.
- `JsonReader(text)` has `path`, `peek()`, `has_next()`, `begin_array()`, `end_array()`, `begin_object()`, `end_object()`, `next_name()`, `next_string()`, `next_int()`, `next_float()`, `next_boolean()`, `next_null()` and `skip_value()`. `peek()` returns a member of `Token`.
- `JsonWriter(serialize_nulls=False)` has the same four begin and end methods, and `name`, `string`, `number`, `boolean`, `null` and `result()`.
- `JsonEncodingError` means that the text is not JSON. `JsonDataError` means that the JSON does not fit the type. Both derive from `JsonError`, and both have a `path` such as `$.users[2].name`.

**Types:** The built-in adapters handle `str`, `int`, `float`, `bool`, `Optional[T]`, `list[T]`, `dict[str, T]` and dataclasses. The Python form of `@Json(name = "amountCents")` is `field(metadata={"json": "amountCents"})`. The Python form of a qualifier annotation is a string in `Annotated`, such as `Annotated[int, "hex"]`.

## Examples

Example 1 uses the document from the source. Its class has the fields `name` (text) and `age` (whole number).

| # | Call | Result |
|---|---|---|
| 1 | Read `{"name":"John","age":30}` as `User`, then write it | `User("John", 30)`, then the same text |

Examples 2 to 8 are this bank's own.

| # | Call | Result |
|---|---|---|
| 2 | Read the document `"\u0041bc"` as `str` | `Abc` |
| 3 | Read `[1, null, "x"]` as `list[Optional[int]]` | `JsonDataError` with path `$[2]` |
| 4 | Read `{"name":"Ada","extra":{"a":[1,{"b":2}],"c":3},"age":36}` as `User` | `User("Ada", 36)` |
| 5 | Read `{"id":"p1","amountCents":500}` as `Payment`, then write it | `amount_cents` is 500, and the text is `{"id":"p1","amountCents":500,"tags":[]}` |
| 6 | Read `{"rgb":"#00ff00","alpha":7}` as a class whose `rgb` has the type `Annotated[int, "hex"]` and whose `alpha` is a plain `int`, with a factory for the qualifier | `rgb` is 65280 and `alpha` is 7 |
| 7 | Read example 1 with a factory that wraps the normal `str` adapter and changes the text to upper case | `User("JOHN", 30)` |
| 8 | Read `[{"name":"A","age":1},{"name":"B"}]` as `list[User]` | `JsonDataError` with path `$[1]`, and the message names `age` |

`Payment` also has the optional fields `note` (default `None`) and `tags` (default empty list).

## Constraints

- The round lasts about 45 to 60 minutes. The source page says 60 at the top.
- The source does not say how many bugs there are. Reports about this kind of round treat 2 repaired bugs as acceptable and 3 as strong. Aim for 3 of the 6 in the practice version, and then finish the rest without a clock.
- Do not change the tests.
- Up to 255 arrays and objects may be open at one time.
- The practice version uses only the standard library.

## Variants

The source page shows no variants. One short mention in the same source is related.

1. **Java JSON parser (Q1 2026):** A trend report names a debugging round on a Java JSON parser with one parsing bug. It does not say whether that code was Moshi. Tests in `ReaderTest` cover this case when you repair only the reader.

## Follow-ups

The first question comes from the source, which says to expect questions about how the files and classes connect. The others are likely questions that this bank added.

1. How do the files and classes that you touched connect? Trace one call to `fromJson` from start to end.
2. A repaired test is green. How do you know that you repaired the cause and not the symptom?
3. Why does the library have a streaming reader at all, when it could build a tree of maps first?
4. How can a type contain itself, when building its adapter needs its own adapter?
5. Is the adapter lookup safe when many threads use it?
6. What should happen when the document has a member that the class does not know?
7. How would you stop bugs like these from coming back?
8. Your build does not start in the interview. What do you do?

## Assumptions

1. **Missing members:** A field without a default is required, even when it is `Optional`. A missing one raises `JsonDataError` with the path of the object. A field with a default keeps the default.
2. **Null:** Only `Optional` accepts null. The path of the error is the member itself.
3. **Unknown members:** They are read and dropped, but their syntax is still checked.
4. **Repeated names:** The last one wins for a dataclass. A `dict` raises `JsonDataError`.
5. **Whole numbers:** They must fit in 64 bits with a sign, and both ends of the range are allowed. `30.0` and `3e1` are read as 30. `1.5` raises `JsonDataError`. So does an exponent that is outside the range of Python's `Decimal`, even in `0e99999999999999999999`.
6. **Quoted numbers:** The text `"1"` is not a number here, and `1` is not text. The real library is more relaxed about this.
7. **Floats:** A float field accepts whole numbers. A number too large for a float raises `JsonEncodingError` in reading. NaN and infinity raise `JsonDataError` in writing.
8. **Booleans:** `True` is not an `int` or a `float`.
9. **Path:** It names the next value to read. When `peek()` or `has_next()` finds the end of an object, it names the object. Names are not escaped, so a name with a dot looks like two steps. Errors in writing have the path `None`.
10. **Writing null:** A member whose value is null is left out unless `serialize_nulls` is set. Null in a list and at the top level is always written.
11. **Depth:** 255 open containers work, and one more raises `JsonDataError`, both in reading and in writing. An object that contains itself therefore raises `JsonDataError`.
12. **Text:** Two `\u` escapes that form a surrogate pair become one character. A lone surrogate is kept as it is.
13. **After the document:** Only whitespace may follow. Anything else raises `JsonEncodingError`.
14. **Failed reads:** A call that finds the wrong kind of token raises `JsonDataError` and consumes nothing. After a `JsonEncodingError` the reader must not be used again.
15. **Unknown types:** A type or a qualifier that no factory handles raises `ValueError`. A bare string passed as `qualifiers` does too.
16. **Wrong writer calls:** A call at the wrong moment, such as a value without a name, raises `RuntimeError`.
17. **Classes:** A dataclass must be defined at module level, so that its type hints can be resolved. Fields with `init=False` are ignored.
