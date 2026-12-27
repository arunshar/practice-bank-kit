# b066 solution: count atoms in a chemical formula

**Clarifying questions:**

- Should I return a map of counts, or one string with the names in sorted order?
- Can brackets be nested, and how deep?
- Is the formula always valid? If it is not, should the function raise an error?
- Can a count be zero, start with zero, or be written as an explicit 1?
- Should I check names against the periodic table, or only check their shape?
- Do the totals fit in a fixed-width integer?

**Brute force:** Write every repeated group out in full, starting with the innermost ones, and then add up the plain elements. This is correct but the text can grow very fast. Each layer `(...)9` costs 3 characters and makes the text about 9 times longer. A formula with $3d + 1$ characters can therefore expand to $9^d$ copies of `H`. The time and space are proportional to the expanded text, so they can be exponential in $n$. The test file uses this method as its check on small formulas.

**Optimal approach:** Scan the formula from right to left and keep a stack of multipliers. The key insight is that a count is written to the right of the thing that it multiplies. A scan from the right therefore knows every multiplier before it reaches the atoms.

The top of the stack is the product of the counts of all groups that are open at this point. It starts at 1. Each step reads an optional count, or uses 1 when no digits are there. The next character then decides what happens.

| Character before the count | Action |
|---|---|
| `)` | Push the top of the stack times the count. |
| `(` | Pop the stack, because the group is finished. |
| letters | Read back to the uppercase letter. Add the top times the count to that name. |

Every element is added to one shared map exactly once, with its full multiplier. No group needs its own map, so nothing is merged.

Here is the trace for `H2(O(H)2)2`, from right to left.

| Text read | Action | Stack after | Counts after |
|---|---|---|---|
| `)2` | push $1 \times 2$ | 1, 2 | none |
| `)2` | push $2 \times 2$ | 1, 2, 4 | none |
| `H` | add 4 | 1, 2, 4 | `H: 4` |
| `(` | pop | 1, 2 | `H: 4` |
| `O` | add 2 | 1, 2 | `H: 4, O: 2` |
| `(` | pop | 1 | `H: 4, O: 2` |
| `H2` | add 2 | 1 | `H: 6, O: 2` |

The result is `H: 6, O: 2`, which matches the source.

**Why it is optimal:** Take the formula `HHH...H` with $n$ letters. If an algorithm skips one letter, changing that letter to `O` changes the correct answer but not the algorithm's output. A correct algorithm therefore reads all $n$ characters of this input, so the worst-case time is $\Omega(n)$. The scan that builds the map meets this bound under the cost model below. I make no such claim about space.

**Complexity:** Let $n$ be the length, $k$ the number of distinct names and $d$ the nesting depth.

- The scan takes $O(n)$ expected time, because each character is read a constant number of times and each name is hashed once. This counts one arithmetic operation as one step.
- The extra space is $O(d)$ for the stack, and the map holds $k$ names.
- The string form also sorts the names, which takes $O(k \log k)$ comparisons. The periodic table has 118 elements, so $k$ is small for real formulas.
- Python integers grow without limit. Deeply nested counts make large products. One multiplication then costs more than one step, and one stack entry needs more than one machine word.

**Variants:**

1. **Mixed brackets:** `count_atoms_mixed_brackets` stores the expected opening bracket next to each multiplier. When the scan reaches an opening bracket, it must equal the stored one. This rejects `([H)]`, which a plain depth counter would accept.
2. **Hydrates:** `count_atoms_hydrate` splits the text at the middle dot. It reads the coefficient of each part, counts the part with the base function, and adds the scaled counts.
3. **Balanced equation:** `is_balanced` splits at `=` and then at `+`, and it handles each term like a hydrate part. It compares the two maps at the end. Comparing whole maps also catches an element that appears on only one side.

**Follow-ups:**

1. **When is the stack of maps slow?** That method pushes an empty map at `(`. At `)` it scales the top map and merges it into the map below. Each merge touches every distinct name in the group, so the total time is $O(n + gk)$ for $g$ groups. The depth alone does not bound this cost, because many deep groups can stand side by side. With real elements $k$ is at most 118, so the time is linear in practice. With made-up names the cost can come close to quadratic. In a local run, 10,000 distinct names inside 5,000 nested brackets took about 4 seconds with merging and about 4 milliseconds with the scan from the right. The scan avoids merging because it applies the full multiplier at the element. `count_atoms_stack` holds the merging version, and the tests compare the two.
2. **How is malformed text reported?** Every error raises `ValueError`. The scan checks these cases:
   - A lowercase run must end at an uppercase letter.
   - A number must have an element or a closing bracket before it, so `2H` and `(2H)` fail.
   - An opening bracket must match the top of the stack, and it must not touch its own closing bracket.
   - The stack must hold only the starting 1 at the end, so `H2)` fails.
3. **What about 50,000 nested levels?** Recursion with one call per level fails in Python, because the default recursion limit is 1000. Both versions here use an explicit stack, and a test runs them on 49,999 levels.
4. **What if the characters arrive one at a time?** The scan from the right needs the whole text first, so it does not fit. The stack of maps works, because it reads from the left. It must wait one extra character to know that a name or a count has ended, and it needs an end signal for the last unit.
5. **How do I compute molar mass?** Look up the mass of each element in a table and sum mass times count over the map. The scan can also add mass times multiplier directly, and then it needs no map of counts. An unknown name must now be an error, because it has no mass.

**Pitfalls:**

- Read a count with several digits in full, as the source hint also says. Reading only one digit turns `H10` into `H` with a wrong count and a stray `0`.
- A missing count means 1. Starting the number at 0 and forgetting this case drops the atoms.
- `Co` is cobalt, while `CO` is carbon and oxygen. A name ends just before the next uppercase letter, digit or bracket.
- Assigning a count to the map loses earlier atoms. The code must add, because `H` can appear many times.
- `str.isdigit` accepts characters such as `²`, and `str.isupper` accepts letters outside ASCII. The code compares against explicit ASCII sets.
- The string form writes `H`, not `H1`, when the total is 1.
- A fixed-width language can overflow on nested counts. Ask about the limits, and use a 64-bit or big integer type if needed.
- Python refuses by default to print an integer with more than 4300 digits. `count_atoms` can still return such a total when it comes from nested counts, but `count_of_atoms` raises `ValueError`.

**How to say it in the interview:**

1. "I will confirm the grammar first. A name is one uppercase letter and then lowercase letters, a missing count is 1, and groups can nest."
2. "The direct method uses a stack of maps. I push at an opening bracket, and I scale and merge at a closing bracket. It repeats work when nesting is deep."
3. "Counts are written on the right, so I will scan from the right. Then I know the full multiplier before I reach each atom."
4. "My stack holds running products. A closing bracket pushes the top times its count, and an opening bracket pops."
5. "I will trace `H2(O(H)2)2`. The inner `H` gets 4, `O` gets 2, and the first `H2` adds 2. The answer is `H: 6, O: 2`."
6. "The scan is linear in the length, and the stack uses space for the nesting depth. I would test `H10`, `CoCO`, repeated elements, empty groups and unmatched brackets."
