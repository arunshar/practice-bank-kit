# g008: Template variable expansion with follow-ups (including a class-based variable store)

**Metadata:** kind coding, topic graph traversal, topological order and union-find, roles SWE, level L3 and L4, round R2 onsite coding, reported Apr to Jun 2026 and last asked Nov 2026, mentions 2.

**Source:** A reported Google interview (Nov 2026) and a reported Google interview (Jun 2026, L4 class version).

## Problem

You receive a dictionary that maps variable names to string values, and you receive a template string. A placeholder in the template is a variable name with a percent sign on each side, such as `%USER%`. Your job is to return the template with every placeholder replaced by its value.

A value in the dictionary can contain placeholders as well. So the value of one variable may depend on other variables, and you must resolve those dependencies before the final text is correct. The dependencies form a directed graph, and that graph may contain a cycle.

The interviewer leaves three rules undefined on purpose. You must propose and agree on them before you write code.

1. You must decide what happens with a malformed delimiter, such as a single percent sign with no partner.
2. You must decide how the template prints a literal percent sign.
3. You must decide how to treat text that looks nested, such as a placeholder inside a placeholder.

## Examples

- The map `{USER: "admin", HOME: "/%USER%/home"}` with the template `"I am %USER% My home is %HOME%"` gives `"I am admin My home is /admin/home"`.
- Class version: the input `{"variables":{"NAME":"Alice","GREETING":"Hello, ${NAME}!"},"text":"${GREETING}"}` gives `"Hello, Alice!"`.
- Class version: the input `{"variables":{"A":"${B}","B":"${A}"},"text":"${A}"}` gives `{"error":"invalid_reference"}`.

## Variants

1. **Class-based store:** Build a small in-memory class that holds variable definitions. It has a method to define a variable and a substitute method that expands every variable name inside a string. Definitions may refer to each other, and the class must handle a cycle.
2. **L4 version (Apr to Jun 2026):** The candidate described it as a DFS plus object-oriented design problem with cycles, framed as a string-replacement class inside a database storage system. A practice rebuild fixed these conventions, which the original report did not state.
   - `VariableStore(variables)` starts from a map of names to raw string values.
   - `set(name, value)` adds a variable or overwrites one.
   - `get_raw(name)` returns the value without expansion, and it raises an error when the name is not defined.
   - `expand(text)` expands every reference fully. It raises an error for an undefined variable or a dependency cycle.
   - A reference has the form `${NAME}`. A name matches `[A-Za-z_][A-Za-z0-9_]*`, and names are case-sensitive. A value can be plain text, several references, or empty.
   - The code checks only the dependencies reachable from the text, so a cycle among unrelated variables is not an error.
   - Each `expand` call uses the current values. Reference syntax is always valid, and the store needs no escape rule.
   - The program reads one JSON object with `variables` and `text`. It prints the expanded text as a JSON string, or it prints `{"error":"invalid_reference"}` for an undefined variable or a cycle.
   - The limits are at most 2000 variables and at most 200000 characters of raw values plus text. For valid input, the expanded values of all visited variables plus the final text total at most 1000000 characters.

## Follow-ups

1. Detect any cyclic dependency among the map values. The report kept only the title of this follow-up, so the bank treats it as "report a cycle anywhere in the map, even one the template never reaches."
2. Explain what `substitute` returns or raises when it meets a cycle, and why.
3. Explain how `set` keeps the memoized expansions correct.

## Assumptions

- **Percent grammar:** `%%` prints one literal `%`. `%NAME%` is a reference when NAME matches `[A-Za-z_][A-Za-z0-9_]*`. Any other percent sign is a syntax error, so `"50% off"` is rejected. The scanner reads left to right, and the escape wins when two percent signs are adjacent.
- **Nested-looking forms:** Names are never built at run time. The output of an expansion is never scanned again, so a value of `%%B%%` prints the literal text `%B%` and does not expand `B`.
- **Dollar grammar:** `${NAME}` is a reference. A `$` that is not followed by `{` stays literal text. An unclosed `${` is a syntax error, although the practice version promises it never occurs.
- **Undefined names:** A reachable undefined name raises an error. The code does not keep it as literal text.
- **Cycles:** A reachable cycle raises an error that lists the cycle path. Expansion never returns partial output.
- **Scope of checks:** Syntax, undefined names and cycles are checked only for names reachable from the text. The separate cycle-detection follow-up checks the whole map.
- **Syntax choice:** The base problem uses `%NAME%`, and the class version uses `${NAME}`. The code supports both through one engine.
