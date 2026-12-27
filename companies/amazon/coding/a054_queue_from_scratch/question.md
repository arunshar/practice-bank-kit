# a054: Queue without native data structures, with deletions

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** new grad (Vancouver) | **Round:** onsite coding, reported as a low-level design round paired with GenAI literacy questions | **Reported:** Sep 2026 | **Mentions:** 1 | **Difficulty:** not stated

**Source:** a reported Amazon interview (Sep 2026). The question page was available. It is short, and it holds a list of requirements with no examples.

## Problem

Write a first-in, first-out queue as a class of your own. You may not use the data structures that your language gives you, such as lists, arrays, deques, sets or dictionaries. The source asks for nodes that link to each other, plus plain loops.

The base class `ManualQueue` needs two methods.

- `enqueue(value)` adds a value at the back.
- `dequeue()` removes the value at the front and returns it.

Both methods must run in $O(1)$ time.

After that works, the interviewer asks for two deletion methods, `delete(x)` and `removeAllDuplicates()`. In this folder the second one has the Python name `remove_all_duplicates()`. The interviewer does not say exactly what they should remove, so you must ask.

The source suggests 15 minutes for the base queue. It also suggests that you trace each deletion method by hand under every meaning you may be given.

## Examples

The source gives no examples. All of the examples below are mine, and each queue is written from front to back.

| Queue before | Call | Returns | Queue after |
|---|---|---|---|
| empty | `enqueue(1)`, then `enqueue(2)` | nothing | `1, 2` |
| `1, 2` | `dequeue()` | `1` | `2` |
| `2` | `dequeue()` | `2` | empty |
| empty | `enqueue(3)` | nothing | `3` |
| `5, 7, 5, 9` | `delete(5)` | `True` | `7, 5, 9` |
| `5, 7, 5, 9` | `delete(4)` | `False` | `5, 7, 5, 9` |
| `5, 7, 5, 9` | `delete_all(5)` | `2` | `7, 9` |
| `1, 2, 1, 3, 2` | `remove_all_duplicates()` | `2` | `1, 2, 3` |
| `1, 2, 1, 3, 2` | `remove_repeated_values()` | `4` | `3` |

## Constraints

- `enqueue` and `dequeue` each take $O(1)$ time. The source states this limit.
- The queue uses no native data structure. The source states this limit too.
- The source gives no time limit for the two deletion methods.
- The source gives no limit on the number of values. My tests use up to 200,000.

## Variants

The source says that you should settle the meaning of each deletion method before you code it. That gives the first two variants. The third one depends on whether the ban on native structures also covers temporary helpers.

1. **First match or every match:** `delete(x)` removes only the match nearest the front and returns whether it found one. `delete_all(x)` removes every match and returns the number removed.
2. **Keep one copy or keep none:** `remove_all_duplicates()` keeps the copy nearest the front for each value. `remove_repeated_values()` removes every copy of any value that occurs more than once. Both return the number of values removed.
3. **Helpers allowed:** The interviewer allows a native container as a temporary helper inside the two duplicate methods. Make both run in expected $O(n)$ time. The class `ContainerAssistedQueue` in this folder is that version.

## Follow-ups

The first two come from the source, and the other four are mine.

1. Add `delete(x)`.
2. Add `removeAllDuplicates()`.
3. Can the duplicate methods be faster while native containers stay banned?
4. What if `delete(x)` is called as often as `enqueue`?
5. How would you make the queue safe for many threads?
6. Would a growing array be a better base than linked nodes?

## Assumptions

The source leaves these points open, so I made each choice below.

- **Empty queue:** `dequeue()` and `peek()` raise `IndexError`. A `None` result would be unclear, because `None` is a legal value.
- **Values:** Any object can be stored, including `None` and unhashable objects. Equal values may occur many times.
- **Equality:** Two values match when `==` says so. In Python this means that `1`, `1.0` and `True` match each other. A NaN does not equal itself, so no deletion method removes it.
- **Consistent equality:** `==` is symmetric and transitive for the stored values. `==` does not change the queue.
- **Default meaning of delete(x):** It removes the first match only. A missing value returns `False` and is not an error.
- **Default meaning of removeAllDuplicates():** It keeps the copy nearest the front.
- **Order:** The values that stay keep their relative order after every deletion.
- **Extra methods:** I added `peek()`, `is_empty()`, `len(queue)` and iteration from front to back. They make the class easy to check.
- **Changing the queue during iteration:** This is not supported.
- **Hashable values:** The two duplicate methods of `ContainerAssistedQueue` raise `TypeError` when a stored value is unhashable. The queue then stays unchanged. Equal values must have equal hashes, which is Python's own rule.
- **Threads:** One thread uses the queue at a time.
