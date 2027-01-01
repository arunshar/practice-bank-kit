# Solution o011: Toy language type system with generic inference

The source gives the interface and six test cases, so the main solution follows them. The practice version at the end is the bank's own.

**Clarifying questions:**

- Does the text have a space after each comma? Most reports have none, and a minority has one.
- Which names are generics? I treat every name outside the list of primitives as a generic, because one test uses `T` and `S`.
- Are the actual parameters always concrete? The source says yes.
- Which exceptions do you want for a wrong count, a mismatch and a conflict?
- What should happen when the output uses a generic that no parameter determines? I raise an error.
- May the result share objects with the inputs? I return fresh copies.

**Brute force:** In a valid call, every generic in a parameter must stand for some piece of an actual type. We can try every piece for every generic, substitute, and compare the parameters with the actual types. With $g$ generics and $A$ nodes in the actual types there are up to $A^g$ choices. Each choice costs time proportional to the size of the substituted parameters. The tests use this method as an independent check.

**Optimal approach:** A type is a tree. Walk each parameter of the signature and its actual type together from the root, and fill a dictionary from generic name to type. `bind_generics` tries the cases in this order:

1. The parameter node is a generic. If the name is new, bind it to the whole actual subtree. If it is already bound, the old type must equal the new one, or there is a conflict.
2. Both nodes are names. They must be the same primitive.
3. Both nodes are tuples of the same length. Walk their items in pairs.
4. Every other pair is a mismatch.

The generic case must come first. Otherwise a generic falls into the comparison of names, and `T1` against `int` looks like a mismatch of two primitives.

After all the parameters match, `substitute_generics` builds the output type again and puts a copy of the bound type at each generic. A generic can stand for a whole tuple, as `S` does in example 6, so the copy has to be deep.

The key insight is that the walk never has to guess. The position of a generic in the signature picks out exactly one actual subtree, so the first sighting forces the binding. Later sightings can only confirm it or contradict it.

*Trace of example 6:* The signature is `([[T,float],T],S) -> [S,T]`.

| Pair | Case | Bindings after it |
|---|---|---|
| `[[T,float],T]` and `[[str,float],str]` | tuples of length 2 | none |
| `[T,float]` and `[str,float]` | tuples of length 2 | none |
| `T` and `str` | new generic | `T = str` |
| `float` and `float` | same primitive | `T = str` |
| `T` and `str` | known generic, equal | `T = str` |
| `S` and `[float,int]` | new generic | `T = str`, `S = [float,int]` |

The output `[S,T]` becomes `[[float,int],str]`.

**Why it is optimal:** Let $P$ be the number of nodes in the signature's parameters, $A$ the number of nodes in the actual types, $R$ the number of nodes in the output type, and $S$ the number of nodes in the result. Consider the signature `(T1,T1) -> T1`. Its answer depends on whether two trees are equal, and a change to any one node that has not been read can change that answer. So an algorithm must read all $A$ nodes in the worst case. A similar argument covers $P$, because one wrong primitive in the signature makes the call fail. It also covers $R$, because a different primitive in the output type gives a different result. A result that shares no object needs $S$ new nodes. The walk and the substitution visit $O(P + A + R + S)$ nodes, so they match this worst-case bound up to a constant. Only the comparison of texts costs more, as the next part shows.

**Complexity:** Let $L$ be the number of characters in the text of all actual types, and let $d$ be the nesting depth. Names have constant length.

- The check for concrete parameters visits $A$ nodes.
- `bind_generics` visits at most $P$ nodes of the signature. Each sighting of a generic compares two texts. Each actual subtree belongs to at most one such comparison, and building a nested text copies the inner text once per level. So all the comparisons of a call take $O(Ld)$ time.
- `substitute_generics` takes $O(R + S)$ time. $S$ can be larger than $R$ and $A$ together, because each generic in the output gets its own copy.

The total time of a valid call is $O(P + Ld + R + S)$. A failing call also writes two types into its message, which adds at most $O((P + L)d)$. The extra space is $O(L + S + d)$, which covers the texts, the result and the recursion. A comparison node by node would remove the factor $d$. The source says that optimization does not matter here, so the text comparison is fine, and it is two lines of code.

**Variants:**

*Spaced text (from the source):* Both `to_str` methods take the separator, so the format lives in one place. Equality still uses the default format on both sides, so it does not depend on the choice.

*The bank's own practice version:* It uses small immutable classes, compares them by structure and shares the bound subtrees. So a valid base call takes $O(P + A + R)$ time, and a failing one may also write types as text into its message. These sizes count the types as if they were written out in full.

1. **Types as text:** `parse_type` splits the text into tokens and then uses one recursive function per type. A `[` starts a tuple. A `(` starts a function, because this grammar has no grouping brackets. After the root type, any leftover token is an error. The time is linear in the text length. Writing a type takes $O(Ld)$ time for a text of length $L$.
2. **Function values:** A function type is one more tree node, so matching and substitution each need one more branch. `((T1) -> T2, T1) -> T2` with `(int) -> str` and `int` binds `T1` to `int` and `T2` to `str`.
3. **Generic arguments:** Both sides can now contain unknowns, so one-way matching becomes two-way unification.
   - **Scopes:** Each unknown is keyed by a pair of side and name, so the signature's `T1` and the caller's `T1` stay separate.
   - **Following bindings:** An unknown can be bound to another unknown, so we follow the chain before we compare two nodes.
   - **Occurs check:** Before we bind an unknown to a type, we check that the type does not contain that unknown. Without this check, the pair `T5` and `[T5]` would create an infinite type.
   - **Result:** We expand the bindings in the return type and rename the remaining unknowns by first appearance. Each unknown is expanded once and shared.
   - **Cost:** Each new binding runs one occurs check, which can read all the types seen so far. That gives roughly quadratic time when no large types are compared twice. This simple version can take exponential time on hostile inputs that build doubling types and then compare two of them. Union-find over the type nodes avoids the repeated comparisons.

**Follow-ups:**

1. **Better error messages:** Pass a path down the walk, such as "argument 2, item 1", and put it in the error. Store the path of the first sighting next to each binding. The message can then say that `T1` is `int` from argument 1 but `str` from argument 2, item 1. A checker for a whole file should collect errors and continue after each one.
2. **Nested calls:** Type the expression tree from the leaves up. A variable takes its type from the environment, and a call takes the types of its arguments first and then runs `get_return_type`. When an inner result can still be generic, use the Variant 3 function and keep one shared set of bindings for the whole expression. Each use of a signature needs its own fresh copy of the generics. A chain of 30 calls to `(T1) -> [T1, T1]` gives a type with $2^{30}$ leaves. `get_return_type` would build every one of them, because the result shares no objects. The table of distinct types in follow-up 5 fixes that.
3. **Subtyping:** Equality is no longer enough. Each generic collects lower bounds from the arguments, and the checker looks for a type that sits above all of them. For `int` and `float` under `(T1, T1) -> T1`, the answer would be `float`. Immutable tuples can compare item by item. Function parameters reverse the direction, so a function that accepts a `float` can be used where one that accepts an `int` is needed. The language must also define what happens when no common type exists.
4. **Overloads:** Try each signature with its own empty bindings and keep the ones that succeed. If none succeeds, report an error that lists the candidates. If several succeed, apply a stated rule, such as choosing the most specific signature, or report an ambiguous call. Failed attempts must not leave bindings behind.
5. **Very deep or very large types:** Python's default recursion limit is 1000 frames. In my run, `get_return_type` handled 480 levels and failed with `RecursionError` at 700 levels. The practice version rejects types deeper than 200 levels when they are built or parsed. An explicit stack would remove that limit from the walk, but equality and hashing of nested objects would need the same change. For large repeated types, build each distinct type once and store it in a table. Equality then becomes an identity check, and each type can store whether it contains a generic.
6. **Constrained generics:** Store the constraint next to the generic, for example a set of allowed primitives. Check it when the generic is bound. In Variant 3, joining two unknowns must also combine their constraints, and an empty combination is an error.

**Pitfalls:**

- `zip` stops at the shorter list, so tuple lengths and parameter counts need an explicit check first.
- A test such as "starts with T" misses the generic `S` in example 6. The list of primitives decides.
- With that rule, a typing error such as `Int` becomes a generic without any message. Say so, and ask whether unknown names should be an error.
- A second sighting of a generic must compare whole types, because comparing only the kind of node accepts `[int]` and `[str]`.
- The bindings belong to one call. A dictionary kept on the `Function` object leaks types into the next call.
- A generic that appears only in the output needs a defined result. A plain dictionary lookup would raise a confusing `KeyError`.
- Returning the bound node itself makes the result share objects with the input. A later change to one of them would then change the other.
- A class that defines `__eq__` without `__hash__` cannot be a dictionary key. The bindings use the name as the key, so this causes no problem here.
- In Variant 3, using bare names as keys mixes up two different unknowns called `T1`.
- In the practice version, `str.isdigit` would accept non-ASCII digits in a generic name, so the check uses the explicit range 0 to 9.

**How to say it in the interview:**

1. "A node holds a name or a list of nodes. I will write the text first, because equality compares the texts and my tests use them. Is there a space after the comma?"
2. "Any name outside the five primitives is a generic."
3. "Binding walks the signature and the actual types together. A generic binds on first sight and must agree on every later sight. I check the generic case first."
4. "Then I build the output type again and put a clone of the bound type at each generic, so nothing is shared."
5. "I will write the checks for the parameter count and the tuple length before the loops, because `zip` would hide those errors."
6. "I will run your examples, then a tuple of the wrong length and a generic that appears only in the output."
7. Finish this in about 40 minutes. Mention a faster comparison in one sentence, and do not write it unless the interviewer asks.
