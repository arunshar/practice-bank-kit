# g008: Solution notes

## Clarifying questions

**Clarifying questions:** Ask these before you write any code, and write the agreed grammar at the top of the document.

1. How does the template print a literal percent sign? I propose `%%`.
2. What happens to a lone percent sign, as in `"50% off"`? I propose a syntax error, and I can switch to "keep it literal" if you prefer.
3. What counts as a valid name? I propose `[A-Za-z_][A-Za-z0-9_]*`, case-sensitive.
4. Should the output of an expansion be scanned again for new placeholders? I propose no, because rescanning makes escapes unsafe and the result depends on the order of work.
5. What should happen with an undefined name? I propose an error. A lenient mode could keep the placeholder text unchanged.
6. What should happen with a cycle? I propose an error that names the cycle, and only for cycles reachable from the text.
7. How large can the input get? The answer tells me whether recursion depth matters. With 2000 variables a recursive DFS can exceed the default Python limit of 1000 frames.

## Brute force

**Brute force:** Repeat a global replace of every `%NAME%` with its raw value until no placeholder remains, and stop after $n$ rounds to declare a cycle. Each round costs $O(L)$ on the current string, and the string can double each round, so the cost is $O(n \cdot L_{out})$ in the good case and exponential when no limit applies. A second brute force expands by plain recursion with no memo. It is correct, but a "doubling" map such as $L_i = L_{i-1}L_{i-1}$ makes it visit $2^k$ nodes for an output it could build from $k$ cached values.

## Optimal approach

**Optimal approach:** Treat the variables as a directed graph. There is an edge from A to B when the value of A refers to B. A full expansion of a name is a post-order DFS over this graph.

1. Parse each raw value once into tokens. A token is literal text or a reference.
2. Expand a name with a DFS that uses three visit states. White means not visited. Gray means on the current path. Black means fully expanded and stored in a memo.
3. When the DFS meets a gray name, the path has looped back on itself, so it raises a cycle error with that path.
4. When every child of a name is black, the code joins the literal text and the cached child values to build the expansion of the name. It then marks the name black.
5. The template text is one more token list, and the code joins it the same way.

The key insight is that each variable has exactly one expansion, so you compute it once and reuse it. The gray state is what separates a real cycle from a shared dependency. In the diamond case A to B, A to C, B to D and C to D, the name D is black when C reaches it, so it is not a cycle.

The DFS uses an explicit stack. A chain of 2000 variables would overflow Python's default recursion limit with a recursive DFS.

## Why it is optimal

**Why it is optimal:** Any correct algorithm must read every character of the reachable raw values and the text, which costs $\Omega(R)$. It must also write every output character, which costs $\Omega(|out|)$. The memoized DFS visits each reachable name and each reference edge once, and it builds each cached string once. So it matches the lower bound up to the cost of building the cached strings.

## Complexity

**Complexity:** Let $R$ be the total length of the reachable raw values plus the text, $V$ the number of reachable names and $E$ the number of reference tokens. Parsing is $O(R)$. The DFS is $O(V + E)$. Building strings costs the sum of the expanded lengths of the visited names plus the output length, which the class version bounds at $10^6$. Space is the memo of expanded strings, which has the same size, plus an $O(V)$ stack.

## Variants

**Variants:** The class version reuses the same engine with a different tokenizer.

- **Class-based store:** `VariableStore` keeps the raw map, a cache of parsed tokens and a memo of expanded values. `define` and `substitute` are aliases of `set` and `expand`.
- **L4 VariableStore:** The `${NAME}` tokenizer replaces the percent tokenizer. `get_raw` raises `UndefinedVariableError`, which subclasses both `ValueError` and `KeyError`. `expand` checks only reachable names, so a cycle between unrelated variables does not matter. `solve_json` turns an undefined name or a cycle into `{"error":"invalid_reference"}`.
- **Latest values:** `set` drops the parsed tokens of that name and clears the whole memo. A clear is always correct, and each later `expand` pays only for the names it touches.

## Follow-ups

**Follow-ups:** These are strong answers to each follow-up.

1. **Detect a cycle anywhere in the map:** Run the same three-color DFS from every white name. Use an iterative stack and keep the current path, so you can return the cycle itself, such as `["A", "B", "A"]`. References to undefined names are leaves, because they cannot close a cycle. This is $O(V + E)$. A topological sort with Kahn's algorithm gives the same answer, because a cycle exists exactly when some nodes never reach in-degree zero. Kahn's algorithm does not hand you the cycle path, so the DFS is the better choice here. `find_cycle` implements it.
2. **What substitute does on a cycle:** It raises `CycleError` and returns nothing. Partial output would hide a configuration bug, and an exception lets the caller decide. The error carries the path, so the message tells the user which definitions to fix. If the product wants a soft failure, the wrapper can catch it and print the agreed error object, as `solve_json` does.
3. **Keeping the memo correct after set:** Clearing the memo is the simple correct answer. A finer answer keeps a reverse dependency map from each name to the names that use it. On `set(X)`, the code walks that map from X and evicts only X and its transitive users. That costs time in proportion to the affected names and keeps unrelated cache entries warm. The reverse map must also be updated when the value of X changes its own references.
4. **Very large outputs:** When expanded strings are huge, the memo can store a rope or a list of pieces, and the final write can stream the pieces to output. The expanded length can grow exponentially with the number of names, so the input limit on total expanded length is what keeps memory bounded.

## Pitfalls

**Pitfalls:** These are the edge cases and common bugs.

- A two-state visited set reports a false cycle on a diamond. You need the gray and black states.
- Recursion overflows on a 2000-link chain in Python. Use an explicit stack, or raise the recursion limit and say why.
- Rescanning an expanded value breaks escapes. `%%B%%` must print `%B%`, and it must not expand B.
- A global replace in a loop can loop forever on a cycle, and it can also blow up on a doubling map.
- The empty string between two adjacent percent signs is the escape, and it is not an empty name. Check for `%%` before you look for a closing sign.
- A stale memo after `set` returns old values. The test `test_set_invalidates_cache` covers this case.
- An undefined name or a malformed value that is not reachable from the text must not raise.
- Names are case-sensitive, so `user` and `USER` are different variables.
- Merging literal text with `+=` on every escape copies the growing string each time, so a long run of `%%` becomes quadratic. Collect the pieces in a list and join them once.
- None of the reference examples from the record looked wrong, and the code reproduces all three exactly.

## How to say it in the interview

**How to say it in the interview:** Use this six-step talk track.

1. "Before I code, I want to fix the grammar." State the `%%` escape, the name pattern, the error on a lone percent sign, and the rule that expanded text is never rescanned. Get an explicit yes.
2. "The values form a dependency graph, and expanding a name is a post-order DFS over it." Draw the `USER` and `HOME` example as two nodes and one edge.
3. "I memoize each expanded name, so each variable is built once, and I use three colors so a shared dependency is not mistaken for a cycle." Mention the diamond case.
4. "On a cycle I raise an error with the cycle path, and I check only what the text reaches." Ask whether the interviewer wants a lenient mode instead.
5. Write the tokenizer, then the iterative DFS, then the class with `set`, `get_raw` and `expand`. Say aloud that `set` clears the memo.
6. Walk the three examples by hand, then test an escape, an unmatched percent sign, a self-reference and an unreachable cycle. Close with the complexity, $O(R + V + E)$ plus the output size.

The communication matters as much as the code on this question. One reported candidate solved every part optimally and still received a no-hire for communication. Narrate each decision before you make it.
