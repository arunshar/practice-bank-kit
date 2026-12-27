# f092: Print an organization's reporting forest

**Metadata:** kind coding, topic trees, tries and linked lists, roles SWE (full-time), level not shown, round onsite, reported Sep 2026, mentions 1. The role and the round come from the title of a linked post. The source is a reported Snowflake interview (Sep 2026).

## Problem

You are given `n` direct reporting pairs. Each pair is `(employee, manager)` and says that the employee reports directly to that manager. Print the whole organization from the top down.

- A top-level manager appears as a manager and never as an employee. Each one heads a separate tree.
- An employee has at most one direct manager.
- Print each person, followed by everyone who reports to that person, level by level downward. A person's whole group is printed before the next peer.
- Top-level managers come in lexicographic order. The direct reports of one manager do too.
- Put two spaces in front of a name for each level below the top. Top-level names have no spaces in front.
- Print one name on each line.

**Program input:** The first line holds `n`. Each of the next `n` lines holds `employee manager`, separated by a space.

**Program output:** The indented lines.

**Functions to write (names are mine):**

- `reporting_forest(pairs: list[tuple[str, str]]) -> list[str]` returns the output lines without newlines.
- `parse_pairs(text: str) -> list[tuple[str, str]]` reads the program input.
- `run(text: str) -> str` maps the program input to the program output.
- `main(source=None, sink=None) -> None` runs the program on two text streams.

## Examples

Example 1 comes from the source.

Input:

```
6
Alice Bob
Carol Bob
Bob David
Eve David
Frank Grace
Henry Grace
```

Output:

```
David
  Bob
    Alice
    Carol
  Eve
Grace
  Frank
  Henry
```

Example 2 is mine. It shows that the comparison is between whole strings and that upper case comes first.

Input:

```
3
emp2 boss
emp10 boss
Zed boss
```

Output:

```
boss
  Zed
  emp10
  emp2
```

## Constraints

From the source:

- $1 \le n \le 2 \cdot 10^5$.
- Names are non-empty strings without spaces.
- The input has no reporting cycle.
- Every employee who is not top-level has exactly one direct manager.

Added by me for practice:

- A pair that is repeated exactly counts once.
- Raise `ValueError` for two different managers of one employee, for a reporting cycle (including a person who reports to themselves), and for a name that is empty or holds whitespace.
- An empty list of pairs gives an empty result.
- `parse_pairs` raises `ValueError` when the count line is not written with the digits 0 to 9, when the number of pair lines differs from `n`, or when a pair line does not hold two names. Blank lines at the end are allowed.

## Variants

The source showed no variants.

## Follow-ups

The source showed no follow-ups. These two are my own practice follow-ups.

1. The output can be far larger than the input. Produce the lines one at a time: `iter_forest_lines(pairs) -> Iterator[str]`. Invalid pairs raise `ValueError` at the call itself.
2. Print only one person's part of the organization: `reports_under(pairs, name) -> list[str]`. The given person has no indentation. An unknown name raises `ValueError`.

## Assumptions

- **Order:** Lexicographic means plain Python string order, which compares code points. Upper case sorts before lower case, and `emp10` sorts before `emp2`.
- **Repeated pair:** An identical pair is ignored after its first appearance. It still counts toward `n` in the program input.
- **Invalid data:** The source rules out cycles and second managers. I raise `ValueError` for both so that bad data is not silently dropped.
- **Whitespace:** The source forbids spaces in names. I also reject tabs and other whitespace.
- **Count:** The source says that $n \ge 1$. I accept $n = 0$ and print nothing.
- **Depth:** One chain may hold all pairs, so the code must work at a depth of 200,000.
- **Huge output:** A single long chain makes the indentation grow with the square of its length. The source does not address this, so I keep the required format.
