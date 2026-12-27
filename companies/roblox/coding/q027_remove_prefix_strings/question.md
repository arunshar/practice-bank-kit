# q027: Remove strings that are prefixes of others

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** not tagged | **Round:** not tagged | **Reported month:** not tagged | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported Roblox interview (month not shown). Only a title and a one-line summary were available. The summary gives the task and nothing else, so the signature, examples, limits, variants and follow-ups were written for this bank. The source also carries technique tags. This file leaves them out so that you can practice the choice, and `solution.md` states them.

## Problem

You receive a list of strings. Some of them are the beginning of a longer string in the same list. Remove those, and return the strings that are left.

Write `remove_prefix_strings(words)`. A string goes away when some other string in the list starts with it and is longer. The strings that stay keep their input order.

The other string counts even when it goes away too. For example, `a` and `ab` both go away when the list also holds `abc`.

## Examples

The source gives no examples. All of the examples below are mine.

| Input | Output | Reason |
|---|---|---|
| `["rob", "roblox", "game", "robux", "games", "gear"]` | `["roblox", "robux", "games", "gear"]` | `rob` begins `roblox`, and `game` begins `games`. |
| `["abc", "a", "ab"]` | `["abc"]` | `a` and `ab` both begin `abc`. |
| `["cat", "scat", "Cats"]` | `["cat", "scat", "Cats"]` | `cat` ends `scat` but does not begin it, and case matters. |
| `["map", "sky", "map", "skyline"]` | `["map", "map", "skyline"]` | An equal copy is not longer, so both copies of `map` stay. |
| `["", "x"]` | `["x"]` | The empty string begins every string. |
| `[""]` | `[""]` | No longer string exists. |
| `[]` | `[]` | There is nothing to return. |

## Constraints

The source states no limits. This bank uses the following ones.

- The list holds up to 100,000 strings, with at most 2,000,000 characters in total.
- One string may hold 100,000 characters or more.
- Strings may hold any Unicode characters, so do not assume the letters a to z.

## Variants

The source describes no variant. All of these are mine.

1. **Equal copies:** `remove_prefix_strings_with_copies(words, copies)` lets the caller choose what happens to equal strings. `KEEP_ALL` is the base rule. `KEEP_FIRST` returns each remaining string once, at its first position. `DROP_ALL` treats an equal copy as a string that starts with it, so a string that appears twice or more goes away completely. For `["map", "sky", "map"]` the three answers are `["map", "sky", "map"]`, `["map", "sky"]` and `["sky"]`.
2. **The opposite filter:** `remove_extended_strings(words)` removes each string that starts with a shorter string of the list. `["abc", "a", "b", "ab"]` gives `["a", "b"]`.
3. **Folders:** `remove_parent_folders(paths)` removes each folder path that is an ancestor of another path in the list. Whole folder names must match. `["/a", "/ab", "/a/b"]` gives `["/ab", "/a/b"]`, because `/a` is an ancestor of `/a/b` and not of `/ab`.
4. **Endings:** `remove_suffix_strings(words)` removes each string that is the ending of a longer string in the list. `["time", "me", "bell", "ell"]` gives `["time", "bell"]`.
5. **Arrivals one at a time:** A class `SurvivorStream` receives the strings one by one. `add(word)` stores a string and returns the string that it has just pushed out of the answer, or `None`. `survivors()` returns the current answer in arrival order. Adding `rob`, `roblox`, `rob` returns `None`, `"rob"`, `None`, and `survivors()` is then `["roblox"]`.

## Follow-ups

The source describes no follow-up. All of these are mine.

1. Your first version works. Can you lower its worst-case running time, and would you use that version in production?
2. The list does not fit in memory. How do you solve it on one machine, and then on many machines?
3. In the streaming version, how would you support removing a string again?
4. How would you ignore case, or follow the text rules of a human language?
5. In the streaming version, how many different strings can one arrival push out of the answer?
6. How would you test this code?

## Assumptions

- **What counts as a prefix:** Only a strictly longer string removes a string. An equal copy does not.
- **Equal copies:** The base function keeps every copy of a string that stays. Variant 1 covers the other two readings.
- **Order:** The output keeps the input order.
- **Empty string:** It is allowed. It goes away as soon as the list holds a string that is not empty.
- **Case and characters:** Case matters. One character is one Unicode code point, and no text is normalized.
- **Input list:** The functions return a new list and leave the input unchanged.
- **Bad input:** An item that is not a string raises `ValueError`. A single string in place of the list also raises `ValueError`, and so does an unknown `copies` value.
- **Equal copies in the variants:** Variants 2 to 5 keep every copy of a string that stays, as the base function does.
- **Folder paths:** A path starts with `/`, has no empty folder name and does not end with `/`. The single exception is the root `/`, which is an ancestor of every other path. Any other form raises `ValueError`. The names `.` and `..` have no special meaning.
- **Stream result:** `add` returns a string only when that string was in the answer just before the call and is not in it afterwards. A new string that never enters the answer returns `None`.
