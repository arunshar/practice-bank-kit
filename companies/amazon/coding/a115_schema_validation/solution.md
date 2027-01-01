# a115: Recursive schema validation, solution

The report gives one example and some notes, so the interface here follows the choices in `question.md`. Agree on your own choices with the interviewer in the first five minutes. In a 60 minute round, I would spend about 10 minutes on questions and class design, 30 on code and 10 on edge cases, and keep the rest free.

**Clarifying questions:**

- Which schema format do you use, and is it a subset of JSON Schema?
- Which keywords must work today, and which may I leave as stubs?
- Do you want a yes or no, the first error, or every error with its path?
- Are extra fields allowed by default?
- Is a field with the value `null` the same as a missing field?
- Is `True` an integer, and is `1.0` an integer? Python and JSON Schema answer these differently.
- How deep can the data go, and can a schema refer to itself?
- Should a malformed schema fail when it is loaded or when data arrives?

**Brute force:**

The direct answer is one recursive function that walks the data and the schema together. This version covers the base problem, and it is the right first thing to write on the board. It needs `import math`:

```python
def conforms(data, schema):
    if data is None and schema.get("nullable"):
        return True
    kind = schema["type"]
    if kind == "any":
        return True
    if kind == "object":
        if type(data) is not dict or any(type(k) is not str for k in data):
            return False
        fields = schema.get("properties", {})
        if any(name not in data for name in schema.get("required", [])):
            return False
        if not schema.get("allow_extra", True) and any(k not in fields for k in data):
            return False
        return all(conforms(data[k], s) for k, s in fields.items() if k in data)
    if kind == "array":
        items = schema.get("items", {"type": "any"})
        return type(data) is list and all(conforms(x, items) for x in data)
    if kind == "number" and type(data) is float:
        return math.isfinite(data)
    python_type = {"string": str, "integer": int, "number": int, "boolean": bool, "null": type(None)}
    return type(data) is python_type[kind]
```

It visits each data node at most once, so the base problem is already fast. It has four weak points:

- Every new rule makes one function longer.
- A typo in the schema shows up only when data reaches it.
- Data nested about 500 levels deep hits Python's default recursion limit of 1,000, because each level of data uses two frames.
- With `any_of` and self-reference added, it can take exponential time. If two branches both follow the same `next` field, each level doubles the work, so a chain of depth $d$ can cost $O(2^d)$.

**Optimal approach:**

The key insight is that a schema is a small program. We translate it once into rule objects, and then we run those rules on each document.

1. **One class per form:** `_Object`, `_Array`, `_String`, `_Number`, `_Enum`, `_AnyOf` and `_Ref` share one small interface, `check(value, path)`. A rule knows only its own logic. This is the composite pattern: an object rule holds other rules and treats them all alike.
2. **Compile first:** The constructor reads the schema, rejects mistakes and links names to rules. It works in two passes, so a rule can point to a rule that is built later or to itself.
3. **Rules ask, the engine acts:** `check` is a generator. It yields "visit this child" or "this failed here". It never calls another rule, so the engine can keep the unfinished checks on its own list. Depth is then limited by memory.
4. **Two modes in one walk:** In the normal mode the engine collects failures. An `any_of` branch runs as a probe, where the first failure settles the answer, and the engine drops everything down to the start of that probe.
5. **Remember probe answers:** Inside probes, the engine stores one verdict for each pair of rule and value. Overlapping branches then reuse it, and the exponential case disappears.

A rule's verdict depends only on the rule and the value, and it does not depend on the path. This is why the stored verdict is safe to reuse.

**What to write in the room:**

The engine in `solution.py` handles deep data and unions, and it is too long for most rounds. The report asks for a clean class design, so I would write this smaller version first. It covers objects, arrays, primitives, nullability, pointer paths and references. It uses recursion with two frames for each level of data, and a `$ref` at each level adds two more. Say that data deeper than about 500 levels, or about 250 levels through `$ref`, needs an explicit stack.

```python
from abc import ABC, abstractmethod

class Schema(ABC):
    nullable = False

    def validate(self, data, path=""):
        """Return a list of (json_pointer, message) pairs."""
        if data is None and self.nullable:
            return []
        return self.check(data, path)

    @abstractmethod
    def check(self, data, path): ...

class PrimitiveSchema(Schema):
    TYPES = {"string": (str,), "integer": (int,), "number": (int, float),
             "boolean": (bool,), "null": (type(None),)}

    def __init__(self, kind):
        self.allowed = self.TYPES[kind]

    def check(self, data, path):
        # type() keeps True out of the integers. isinstance() would not.
        # NaN, infinities and 1.0 as an integer are left to say out loud.
        return [] if type(data) in self.allowed else [(path, "wrong type")]

class ArraySchema(Schema):
    def __init__(self, items):
        self.items = items

    def check(self, data, path):
        if type(data) is not list:
            return [(path, "wrong type")]
        errors = []
        for i, element in enumerate(data):
            errors += self.items.validate(element, f"{path}/{i}") if self.items else []
        return errors

class ObjectSchema(Schema):
    def __init__(self, properties, required, additional_properties):
        self.properties = properties
        self.required = required
        self.additional_properties = additional_properties

    def check(self, data, path):
        if type(data) is not dict:
            return [(path, "wrong type")]
        errors = []
        for name, schema in self.properties.items():
            child = f"{path}/{name.replace('~', '~0').replace('/', '~1')}"
            if name in data:
                errors += schema.validate(data[name], child)
            elif name in self.required:
                errors.append((child, "required field is missing"))
        if not self.additional_properties:
            errors += [(f"{path}/{k.replace('~', '~0').replace('/', '~1')}", "field is not allowed")
                       for k in data if k not in self.properties]
        return errors

class RefSchema(Schema):
    """Looks its target up when data arrives, so loops need no special case."""

    def __init__(self, registry, name):
        self.registry, self.name = registry, name

    def check(self, data, path):
        return self.registry[self.name].validate(data, path)

def build(spec, registry):
    if "$ref" in spec:
        node = RefSchema(registry, spec["$ref"])
    elif spec["type"] == "object":
        fields = {k: build(v, registry) for k, v in spec.get("properties", {}).items()}
        node = ObjectSchema(fields, set(spec.get("required", [])),
                            spec.get("additionalProperties", True))
    elif spec["type"] == "array":
        items = spec.get("items")
        node = ArraySchema(build(items, registry) if items else None)
    else:
        node = PrimitiveSchema(spec["type"])
    node.nullable = spec.get("nullable", False)
    if "$id" in spec:
        registry[spec["$id"]] = node
    return node
```

The caller keeps one `registry` dict and builds every document into it before checking data. `not build(schema, {}).validate(data)` gives the yes or no answer. The report's example gives `True`.

The report suggests a `SchemaRegistry` keyed on `$id` that resolves lazily inside `ObjectSchema.validate`. The idea of lazy lookup is sound. I would put the lookup in its own `RefSchema` class, because an array or a union can also hold a `$ref`. A lazy lookup also finds a misspelled name only when data reaches it. A load-time check of all names fixes that.

**Why it is optimal:**

Take the schema "array of integers" and a list of $n$ integers. Suppose a correct checker skips element $i$. Replace that element with a string. The checker sees the same input and still says `True`, which is wrong. So accepting this input needs $\Omega(n)$ reads. For a fixed schema our method takes $O(N)$ time on data of size $N$, which matches the bound. I do not claim that the dependence on schema size is optimal.

**Complexity:**

Let $S$ be the size of the schema with its definitions, $N$ the size of the data, and $d$ the nesting depth of the data. Dictionary lookups count as $O(1)$ on average, and custom type functions count as $O(1)$.

- **Compile:** $O(S)$ time and space.
- **`is_valid`:** $O(S \cdot N)$ time in the worst case. Each pair of rule and value is processed at most once, and one pair costs at most the size of that rule plus the size of that value.
- **Typical case:** Without unions, one position in the data meets one rule plus the refs that lead to it. The cost is then about $N$ plus the number of declared fields that we look up.
- **Space:** $O(S \cdot N)$ in the worst case for stored verdicts. Without unions, `errors` needs only the stack, which is $O(d)$ when chains of refs are short. `is_valid` also stores one verdict per checked value, because it runs as one big probe.
- **Error text:** Building the path of one error costs $O(d)$ steps. With $E$ errors this adds $O(E \cdot d)$, and `limit` caps it.

**Variants:**

1. **Report every error:** The rules stay the same. The engine appends failures and goes on. A path is a chain of small `(parent, key)` pairs, and it becomes text only when an error is reported.
2. **Limits and choices:** Bounds live inside `_Number` and a small shared class for strings and arrays. The enum stores `(type, value)` pairs, because Python says that `1 == True == 1.0`. It tests the type before it hashes, so a list never raises `TypeError`.
3. **Alternatives:** `_AnyOf` probes each branch and stops at the first success. It reports one `no_match`.
4. **Named schemas:** `_Ref` forwards to its target. The constructor runs a depth-first search over refs and unions, and it rejects a loop that never moves to a nested value. Loops through an array or an object are fine, because finite data ends them.
5. **Custom types:** A custom type becomes a `_Scalar` rule with your function inside. The constructor refuses a name that hides a built-in type.
6. **JSON Schema spelling:** A second parser reads the draft-07 keywords into the same rule objects, so the engine does not change. `$ref` becomes the same `_Ref` rule, and `definitions` stay with their own document. Integers accept `1.0` here. Errors turn the same paths into JSON Pointers. The parser rejects what it does not support, so a schema is never half checked.

**Follow-ups:**

1. **Adding a rule:** A custom type needs no change to my code. A new form, such as `all_of`, needs one new class and one line in the parser. The engine does not change. If other teams add forms often, I would replace the parser's `if` chain with a registry from form name to class.
2. **Deep data:** The engine keeps its own stack, so 50,000 levels work, and a test covers this. Python's `json.loads` may refuse such input before we see it. A public service should still set a depth limit, because very deep input is a common attack.
3. **Overlapping branches:** Without stored verdicts the work can double at each level. With them it is bounded by the number of pairs, $O(S \cdot N)$. A test checks a chain of 300 levels and counts the calls at the leaf.
4. **Better `any_of` errors:** The best fix is a tag field, such as `"kind": "refund"`, that selects one branch. We then report that branch's errors directly. Without a tag, I would report the errors of the branch that failed deepest and say that this is a guess.
5. **High volume:** One million documents a minute is about 17,000 a second. Compile each schema once and cache the validator by schema version. A validator holds no state between calls, so threads can share it as long as the custom functions are safe. In CPython the global lock limits CPU work, so I would use several processes. I would measure next, and I would add a plain recursive fast path for schemas with no unions if the generators cost too much. Generating code per schema is the step after that.
6. **A 10 GB document:** Use a streaming parser that emits events and keep a stack of open containers. Types, lengths, bounds, extra fields and required fields all work with memory that grows with depth and with the field names of open objects. An `any_of` over large objects is harder, because we must run the branches side by side. A tag field that comes first solves it.
7. **Schema changes:** Adding an optional field to an object that forbids extras is safe for old data. If extras were allowed, old data may already hold that field with another type. Making a field required, narrowing a type or tightening a bound can break old data. I would compare the two schemas for these cases in the build, and I would also run the new schema on a sample of stored documents.
8. **Testing:** I would use a table with every type against every kind of value, then one test for each edge rule. A random test compares the engine with a short recursive checker. I would add deep data, malformed schemas and the overlapping-branch case.

9. **`$ref` and loops:** Give each document a name from `$id` and keep a map from name to document. A reference becomes one small rule that forwards to its target. Loops through an object or an array end, because finite data ends them. A loop such as `{"$ref": "#"}` at the same value never ends, so I reject it at load time. My version links names at load time, which finds typos early. A lazy lookup is the choice when documents are fetched on demand, and then I would cache each one.
10. **Subset and scoping:** I say this before coding: "I will build types, objects with required and extra keys, arrays with items, and null. I will add error paths next and `$ref` last. I will not build `oneOf`, `pattern` or `format` today." The full list of what my version leaves out is in `question.md`. If time runs short, the unfinished keyword should raise an error, so that nobody trusts a check that did not run.

**Pitfalls:**

- `isinstance(True, int)` is `True` in Python, so booleans slip through an integer check.
- `data.get(name) is None` mixes up a missing field and a null field. Test `name in data`.
- `if minimum:` ignores a minimum of `0`. Compare with `None`.
- `math.isfinite` raises `OverflowError` for a huge integer, so call it only on floats.
- A silent pass on an unknown schema key hides typos such as `minlength`.
- Errors from a failed `any_of` branch must not leak into the result when a later branch matches.
- An early return after the first bad field loses the other errors in the "report all" version.
- A JSON Pointer must escape `~` before `/`. The other order turns `/` into `~01`.
- A bare Boolean loses the failing path. The report says that graders count this against you.
- Draft-07 counts `1.0` as an integer, and `isinstance(1.0, int)` is `False`.
- A path such as `$.a.b` is ambiguous when a field name contains a dot, so quote unusual names.

**How to say it in the interview:**

1. "I will first agree on the schema format and on a few edge rules: extra fields, null against missing, and booleans against integers."
2. "The base check walks the data and the schema together. I will write that as a short recursive function and trace the order example through it."
3. "You asked for design, so I will turn the schema into rule objects. Each form gets one class with one `check` method, and mistakes in the schema fail at load time."
4. "To report all errors, I pass a path down and collect failures. The rules do not change."
5. "Unions need a yes or no for each branch. Overlapping branches with self-reference can double the work per level, so I store the verdict for each rule and value."
6. "For a fixed schema this is linear in the data, and that matches the lower bound. I will test types, null, empty containers, deep nesting and a random comparison."
