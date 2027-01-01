# Solution o011: Toy language type system with generic inference

This entry was written from scratch. The source gives only a summary, so the interface and the examples are ours.

**Clarifying questions:**

- Can the argument types contain generics, or are they always concrete? The base problem assumes concrete types.
- What should happen when the return type uses a generic that no argument determines? This entry raises an error.
- Is there any conversion between primitives, such as `int` to `float`? This entry has none.
- Can a function be passed as an argument? Variant 2 covers that case.
- Do you want types as objects or as text? This entry starts with objects and adds a parser.

**Brute force:** In a valid call, every generic in a parameter must stand for some piece of an argument type. We can try every piece for every generic, substitute, and compare the parameters with the arguments. With $g$ generics and $A$ nodes in the arguments there are up to $A^g$ choices. Each choice costs time proportional to the size of the substituted parameters. The tests use this method as an independent check.

**Optimal approach:** A type is a tree. Walk each parameter tree and its argument tree together from the root.

1. When the parameter node is a generic, look it up in a dictionary called the bindings. If it is new, bind it to the whole argument subtree. If it is already bound, the old type must equal the new one.
2. When both nodes are tuples of the same length, walk their items in pairs. Function types work the same way over their parameters and return type.
3. When both nodes are the same primitive, continue.
4. Every other pair is a mismatch, so raise `InferenceError`.

After all the arguments match, rebuild the return type and replace each generic with its binding.

The key insight is that the walk never has to guess. The position of a generic in the parameter tree picks out exactly one argument subtree, so the first sighting forces the binding. Later sightings can only confirm it or contradict it.

**Why it is optimal:** Let $P$ be the number of nodes in the parameters, $A$ the number of nodes in the arguments, and $R$ the number of nodes in the return type. Consider the signature `(T1, T1) -> T1`. Its answer depends on whether two trees are equal, and a change to any one node that has not been read can change that answer. So an algorithm must read all $A$ nodes in the worst case. A similar argument covers $P$, because one wrong primitive in the signature makes the call fail. It also covers $R$, because a different primitive in the return type gives a different result. The walk is linear in these sizes, so it matches the worst-case bound up to a constant.

**Complexity:** Matching visits each parameter node once. The concreteness check reads each argument node once. An equality check compares a new piece of an argument with a stored type, and it reads at most as many pairs of nodes as the new piece has. Each argument node belongs to one new piece at most, so all the matching work is linear in $A$ as well. Substitution visits each return node once and shares the bound subtrees, so it does not copy them. The total time is $O(P + A + R)$, when names have constant length. The extra space is $O(g + d + R)$, where $g$ is the number of generics and $d$ is the nesting depth. All of these sizes count the types as if they were written out in full. A result can share one object in several places, so feeding results back into more calls can make $A$ grow much faster than the memory in use. Writing the result as text takes $O(Ld)$ time in the worst case, where $L$ is the length of the text. Each level of nesting copies the text of its items into a longer string. $L$ can be larger than $R$ because bound types are written out in full. An `InferenceError` message can also write types as text, so a failing call can pay this cost too.

**Variants:**

1. **Types as text:** `parse_type` splits the text into tokens and then uses one recursive function per type. A `[` starts a tuple. A `(` starts a function, because this grammar has no grouping brackets. After the root type, any leftover token is an error. The time is linear in the text length.
2. **Function values:** A function type is one more tree node, so matching and substitution each need one more branch. `((T1) -> T2, T1) -> T2` with `(int) -> str` and `int` binds `T1` to `int` and `T2` to `str`.
3. **Generic arguments:** Both sides can now contain unknowns, so one-way matching becomes two-way unification.
   - **Scopes:** Each unknown is keyed by a pair of side and name, so the signature's `T1` and the caller's `T1` stay separate.
   - **Following bindings:** An unknown can be bound to another unknown, so we follow the chain before we compare two nodes.
   - **Occurs check:** Before we bind an unknown to a type, we check that the type does not contain that unknown. Without this check, the pair `T5` and `[T5]` would create an infinite type.
   - **Result:** We expand the bindings in the return type and rename the remaining unknowns by first appearance. Each unknown is expanded once and shared.
   - **Cost:** Each new binding runs one occurs check, which can read all the types seen so far. That gives roughly quadratic time when no large types are compared twice. This simple version can take exponential time on hostile inputs that build doubling types and then compare two of them. Union-find over the type nodes avoids the repeated comparisons.

**Follow-ups:**

1. **Better error messages:** Pass a path down the walk, such as "argument 2, item 1", and put it in the error. Store the path of the first sighting next to each binding. The message can then say that `T1` is `int` from argument 1 but `str` from argument 2, item 1. A checker for a whole file should collect errors and continue after each one.
2. **Nested calls:** Type the expression tree from the leaves up. A variable takes its type from the environment, and a call takes the types of its arguments first and then runs `infer_return`. When an inner result can still be generic, use the Variant 3 function and keep one shared set of bindings for the whole expression. Each use of a signature needs its own fresh copy of the generics. A chain of 30 calls to `(T1) -> [T1, T1]` gives a type with $2^{30}$ leaves, and this solution would walk all of them in the next call. The table of distinct types in follow-up 5 fixes that.
3. **Subtyping:** Equality is no longer enough. Each generic collects lower bounds from the arguments, and the checker looks for a type that sits above all of them. For `int` and `float` under `(T1, T1) -> T1`, the answer would be `float`. Immutable tuples can compare item by item. Function parameters reverse the direction, so a function that accepts a `float` can be used where one that accepts an `int` is needed. The language must also define what happens when no common type exists.
4. **Overloads:** Try each signature with its own empty bindings and keep the ones that succeed. If none succeeds, report an error that lists the candidates. If several succeed, apply a stated rule, such as choosing the most specific signature, or report an ambiguous call. Failed attempts must not leave bindings behind.
5. **Very deep or very large types:** Python's default recursion limit is 1000 frames, so this solution rejects types deeper than 200 levels when they are built or parsed. An explicit stack would remove that limit from the walk, but equality and hashing of nested objects would need the same change. For large repeated types, build each distinct type once and store it in a table. Equality then becomes an identity check, and each type can store whether it contains a generic.
6. **Constrained generics:** Store the constraint next to the generic, for example a set of allowed primitives. Check it when the generic is bound. In Variant 3, joining two unknowns must also combine their constraints, and an empty combination is an error.

**Pitfalls:**

- `zip` stops at the shorter list, so tuple lengths and argument counts need an explicit check first.
- A second sighting of a generic must compare whole types, because comparing only the kind of node accepts `[int]` and `[str]`.
- The bindings belong to one call. A dictionary kept on the function object leaks types into the next call.
- A generic that appears only in the return type needs a defined result. A plain dictionary lookup would raise a confusing `KeyError`.
- In Variant 3, using bare names as keys mixes up two different unknowns called `T1`.
- `str.isdigit` accepts non-ASCII digits, so the name check uses the explicit range 0 to 9.

**How to say it in the interview:**

1. "I will model types as small immutable tree nodes, so equality compares structure and I can store a type in a dictionary."
2. "Inference walks the parameter tree and the argument tree together. A generic binds on first sight and must agree on every later sight."
3. "Then I rebuild the return type with the bindings. An unbound generic there is an error, unless you want a different rule."
4. "I will write the checks for argument count and tuple length first, because `zip` would hide those errors."
5. "I will test a nested tuple, a conflict, a length mismatch and an undetermined return generic."
6. "If arguments can also be generic, I would move to two-way unification with separate scopes and an occurs check."
