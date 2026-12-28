# j026: Moshi JSON library debugging (solution)

The source does not list the planted bugs. The six bugs below belong to this bank's Python model. Learn the method from them, because the real ones can be different.

**Clarifying questions:**

1. May I assume that the tests are correct and that only the library has bugs?
2. Do you know how many bugs there are, or should I repair as many as I can?
3. Do you prefer a small repair for each bug, or may I tidy the code around it?
4. Do you want a new regression test when the existing one is weak?
5. May I look at the public documentation of the library during the round?

**Brute force:** Read the library from top to bottom and compare each line with what you expect. With $L$ lines this costs $O(L)$ reading for every wrong guess, and Moshi has thousands of lines. Another weak method is to change lines until a test turns green. It repairs symptoms and leaves you without an explanation.

**Optimal approach:** Let the tests shrink the search. Run everything once, group the failures by layer, and start with the lowest layer. A bug in the reader makes adapter tests fail too, but a bug in an adapter cannot break a test that uses only the reader.

The key insight is that a failing test and a similar passing test bound the bug. The code that only the failing one runs is the suspect. For each group, do these steps:

1. Read the test and say the expected behavior aloud.
2. Make the input smaller until one more cut makes the failure go away.
3. Put a breakpoint at the start of the layer, and follow the state to the first wrong value.
4. Search for the keyword that the test names, such as `skipValue`, to find the code that handles it. Note which classes call each other as you go, because the interviewer is likely to ask how they connect.
5. Say the root cause in one sentence before you change anything.
6. Repair it, run the one test, and then run the whole suite.

The model has four layers. The reader turns text into tokens, and the writer turns tokens into text. The adapters connect tokens to types, and the `Moshi` class finds the adapter for a type.

| # | Layer | Symptom | Root cause | Repair |
|---|---|---|---|---|
| 1 | Reader | Example 2 gives `A1bc` | `_read_escape` moves 5 characters past a `\u` escape, so the last hex digit is read again as text | Move 6: the backslash, the `u` and four digits |
| 2 | Reader | Example 3 reports `$[1]` | `next_null` updates the state by hand and forgets the element count | Call `_finish_value`, as the other methods do |
| 3 | Reader | Example 4 says that `age` is missing | `skip_value` stores only whether it is inside a container, so the first closing bracket ends the skip | Count the open containers |
| 4 | Class adapter | Example 5 writes `amount_cents` | `write` uses the Python name, and `read` uses the JSON name | Use the JSON name in both |
| 5 | Registry | Example 6 expects text for `alpha` | The cache key is the type without its qualifiers, so the first adapter for `int` serves every `int` | Use the type and the qualifiers as the key |
| 6 | Registry | Example 7 raises `RecursionError` | `next_adapter` starts at the factory that it should skip, so the factory gets itself again | Start one position later |

Bug 3 has the most misleading message. The error path is `$.extra.a[2]`, which is deep inside the member that should have been skipped. That path is the clue, because the class adapter should be back at the top level by then.

Bug 5 depends on the order of requests. A class with the plain `int` first fails on `rgb`, and a class with the qualified `int` first fails on `alpha`. When a failure moves after you reorder the requests, suspect shared state such as a cache.

**Why it is optimal:** I do not claim that this method is the fastest for every bug. The argument is that each step removes code from the search. If a run has $m$ steps and you can check whether the state at a step is still correct, halving finds the first wrong step in about $\log_2 m$ checks. Reading every step costs up to $m$ checks.

The repaired parser also has a simple lower bound. Replacing any single character of a valid document with the character U+0001 makes the document invalid. A correct parser must therefore look at every character, so it needs $\Omega(n)$ time for $n$ characters.

**Complexity:** These bounds treat the classes and their defaults as fixed. Reading then takes $O(n)$ expected time for a document of $n$ characters, because the reader only moves forward and a member name is found through a hash table. The result then takes $O(n)$ space. This excludes custom adapters. If the classes can grow, each object also costs time for every field of its class, and the result holds the defaults too. For example, `{}` read as a class with 300 defaulted fields gives an object with 300 values. The reader keeps one small record for each open container, so its own state is $O(d)$ at depth $d$, plus the text of the longest string or number. An error path costs time in proportion to its own length, and it is built only when an error is raised. An adapter lookup that is already cached costs $O(q + 1)$ expected time for $q$ qualifiers, because it builds the set of qualifiers again. This is constant when there are only a few qualifiers.

**Variants:**

1. **Java JSON parser with one bug:** Repair only the reader. The usual suspects are the length of an escape, the end of a number, the character after a value, and the count of open containers. Compare the parser with a trusted one on random documents. `RandomizedTest` does this with Python's `json` module, and it also damages valid documents to check that both sides reject the same text.

**The same ideas in the Java library:** I wrote this map and the code from memory, and I did not run the code. Newer versions of Moshi are written in Kotlin, so check the names in the copy that you receive.

| Model | Moshi |
|---|---|
| `JsonReader`, `JsonWriter` | `JsonReader` and `JsonWriter` are abstract. `JsonUtf8Reader` and `JsonUtf8Writer` handle text |
| Scalar adapters | `StandardJsonAdapters` |
| `_ListAdapter`, `_DictAdapter` | `CollectionJsonAdapter`, `MapJsonAdapter` |
| `_ClassAdapter`, `_Binding` | `ClassJsonAdapter` and its field bindings |
| `null_safe()` | `JsonAdapter.nullSafe()` |
| `adapter`, `next_adapter`, `_DeferredAdapter` | `Moshi.adapter`, `Moshi.nextAdapter`, and the `Lookup` classes inside `Moshi` |

```java
// JsonUtf8Reader.nextNull: count the element after it is consumed
if (p == PEEKED_NULL) {
  peeked = PEEKED_NONE;
  pathIndices[stackSize - 1]++;
  return null;
}

// JsonUtf8Reader.skipValue: a counter, because containers can be nested
int count = 0;
do {
  int p = peeked == PEEKED_NONE ? doPeek() : peeked;
  if (p == PEEKED_BEGIN_ARRAY) { pushScope(JsonScope.EMPTY_ARRAY); count++; }
  else if (p == PEEKED_END_ARRAY) { count--; stackSize--; }
  // ... objects, names, strings and numbers
  peeked = PEEKED_NONE;
} while (count != 0);

// Moshi.nextAdapter: start after the factory that asks
int skipPastIndex = factories.indexOf(skipPast);
if (skipPastIndex == -1) throw new IllegalArgumentException("Unable to skip past unknown factory");
for (int i = skipPastIndex + 1, size = factories.size(); i < size; i++) {
  JsonAdapter<T> result = (JsonAdapter<T>) factories.get(i).create(type, annotations, this);
  if (result != null) return result;
}

// Moshi.cacheKey: the annotations belong to the key
if (annotations.isEmpty()) return type;
return Arrays.asList(type, annotations);
```

**Follow-ups:**

1. **How the classes connect:** `Moshi.adapter` asks each factory in turn and caches the answer. The class factory asks `Moshi` again for the adapter of each field, so the adapters form a graph that follows the types. `fromJson` creates a reader and gives it to the top adapter. That adapter consumes `{`, reads a name, finds the binding, and lets the adapter of the field consume exactly one value. Every adapter follows this one rule. Bug 3 broke it, so the error appeared in a class that was correct.
2. **Cause or symptom:** I can state the wrong line, the wrong state and the path from it to the symptom. I then predict another input that must fail for the same reason and check it. For bug 3 that input is `[[]]`. Last, I undo the repair and confirm that the test turns red again.
3. **Streaming reader:** It keeps only the open containers and the current token in memory. A large file can then be handled one record at a time. A tree would hold the whole document before the first object exists. It would also lose repeated names and the position of an error, unless you store them on purpose.
4. **A type that contains itself:** While an adapter is being built, a placeholder stands for it. The inner request gets the placeholder, and the placeholder gets its target when the adapter is ready. If the build fails, the parts that were finished meanwhile must not stay in the cache, because they may point at a placeholder without a target. `test_failed_lookup_leaves_nothing_behind` checks this.
5. **Threads:** The Python model is not safe, because two threads would share the pending lookups. One thread could receive a placeholder that is not ready. From memory, Moshi keeps the running lookup in a `ThreadLocal` and guards the finished cache with a lock. Two threads may then build the same adapter twice, which is harmless when adapters hold no changing state.
6. **Unknown members:** Skipping them lets a server add fields without breaking old clients. The cost is that a spelling mistake stays hidden. Failing on unknown names is a useful switch for tests, and Moshi has `failOnUnknown` for it.
7. **Preventing such bugs:** Add a round trip test for every adapter, and compare the reader with a second parser on random input. Keep one method that finishes a value, so that nobody can forget the count. Request adapters in more than one order in tests that involve a cache.
8. **The build does not start:** Say so at once and give it about two minutes. Check the Java version first, because an old Gradle wrapper may not run on a new JDK. Then try opening the folder as a Gradle project in the editor. Prepare by building an open source Gradle project the day before and stopping at a breakpoint in one of its tests.

**Pitfalls:**

- Several bugs can hide behind one red test. The large round trip test needs repairs 1, 3 and 4 before it is green, so do not undo a correct repair because that test is still red.
- Do not repair bug 1 by removing the extra digit afterwards. The reader position is wrong, so every later token would be wrong too.
- Do not repair bug 6 by catching the recursion error or by comparing results. The start index is wrong.
- Turning off the cache makes the tests for bug 5 green, but it hides the cause. It also loses the reuse of adapters, which another test checks.
- Convert a number to `int` only after checking its range. `1e999999999` is short text, but the integer would need about a billion digits.
- Python's `\d` and `isdigit` accept digits from other scripts, so the number pattern uses `[0-9]`.
- The first exception can come from a correct class. Look for the first wrong state, which is earlier.

**How to say it in the interview:**

1. "I will run the whole suite first and group the failures by layer. I start with the reader, because everything else depends on it."
2. "This test reads one escaped letter and gets an extra 1. The last hex digit of `0041` is 1, so I suspect that the position moves one character too few."
3. "I will stop in the method that reads the escape. The backslash, the letter u and four digits make six characters, and the code adds five. That is the root cause."
4. "The one test is green. I run the whole suite again and see which failures went away with it."
5. "The next error says that `age` is missing, but its path is deep inside a member that we should skip. So the skip returned too early, and the class adapter is not at fault."
6. "Here is how the parts connect: the registry finds adapters, adapters drive the reader, and each adapter consumes exactly one value. I would add a round trip test to protect that rule."
