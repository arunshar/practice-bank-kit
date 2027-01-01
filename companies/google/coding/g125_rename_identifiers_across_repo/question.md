# g125: Convert snake_case names to camelCase and plan a safe change across a whole repository

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level L5 | round technical phone screen (45 minutes) | reported Jul 2026 (last asked 2026-07-14) | mentions 1 | difficulty medium

**Source note:** This is a reported Google interview (Jul 2026). The page labels the frequency as a single report. The conversion step starts from the answer in the bytedance bank (b041).

## Problem

**Part 1, code:** Write `to_camel_case(name) -> str`. It takes a valid snake_case name and returns the camelCase form. The first word stays as it is, each later word starts with a capital letter, and the underscores are removed. The input is guaranteed to be valid, so it has no underscore at either end and no two underscores in a row.

**Part 2, discussion:** A repository is too large for anyone to review by hand. Its variables and functions use snake_case, and the team wants camelCase. Plan an automated change of the whole repository. Your plan must answer these questions.

1. How do you find and rewrite the names?
2. How do you show that the repository still works afterwards? The names inside the test packages change too, so explain why the tests can still be trusted.
3. Some names must stay. They belong to other libraries, or people outside the repository rely on them. How does the tool tell a name that may change from a name that is a contract?

The source says that the code is short on purpose. Most of the round goes to part 2.

## Examples

Example 1 comes from the source. The others are mine.

| # | name | result | reason |
|---|---|---|---|
| 1 | `foo_bar` | `fooBar` | The basic case |
| 2 | `foo` | `foo` | One word does not change |
| 3 | `a_b_c` | `aBC` | Every later word has one letter |
| 4 | `top_10_items` | `top10Items` | A digit has no capital form |

## Constraints

- A valid name has lowercase words made of the letters a to z and the digits 0 to 9, joined by single underscores. It starts with a letter. The exact character set is my assumption.
- The source states no limit on the length of a name or the size of the repository.

## Variants

1. **A small working model of part 2 (mine):** This model uses Python source files. The argument `files` is a dictionary from a path to the text of that file. Write these three functions.
   - `plan_renames(files, public=()) -> RenamePlan` decides what may change. `RenamePlan` has two fields. `renames` maps each old name to its new name. `kept` maps every other snake_case name to the reason why it stays. The rules are in the next section.
   - `apply_renames(files, renames)` returns the files with those names changed. Strings, comments, spacing and other files stay exactly the same.
   - `differs_only_by(before, after, renames) -> bool` checks the result without trusting the first two functions. It returns `True` when the files hold the same programs apart from the renames.

### Rules for `plan_renames`

Only valid snake_case names with at least one underscore are considered. A name is one decision for the whole repository, so it changes everywhere or nowhere. A name stays if one of these reasons applies, and the first one in this order is reported.

| Reason | When the name stays |
|---|---|
| `"public"` | It is listed in `public`. The same holds for parameters that a caller can pass by name to a listed function, or to a method written directly in the body of a listed class. |
| `"module"` | It is the name of one of our files or folders. |
| `"outside"` | It comes from a module that is not in `files`, or some file reads it without defining or importing it. |
| `"owner"` | It is used as an attribute or as a keyword argument, or a class body defines it. Its owner is unknown without type information. |
| `"text"` | It appears as a whole word in a string, or in a file that does not end in `.py`. |
| `"clash"` | Its new name is already an identifier or a module name in the repository, or another name would get the same new name. |

**Example:** For the file `app/users.py` below and `public={"send_mail"}`, the plan renames `find_user`, `load_rows` and `user_id`. It keeps `send_mail` and `mail_body` as `"public"`, `ext_lib` and `read_all` as `"outside"`, and `sort_keys` as `"owner"`.

```python
import json
from ext_lib import read_all as load_rows

def find_user(user_id):
    return load_rows(user_id)

def send_mail(mail_body):
    return json.dumps(mail_body, sort_keys=True)
```

## Follow-ups

Follow-ups 1 to 3 come from notes and preparation advice in the source. Follow-ups 4 and 5 are mine.

1. Names can also appear in strings, generated code, configuration, reflection and serialized data. What do you do about each?
2. Why is a plain text replacement not enough?
3. How do you roll the change out in stages, what do compatibility shims do, and how do you roll back? For a shim, write `old_name_for(function, old_name)`. It returns a function that warns about the old name and then calls the new function.
4. Two old names become the same new name. How can that happen, and what do you do?
5. Other teams keep adding code while you work. How do you keep new snake_case names out?

## Assumptions

- **Invalid names:** The source promises valid input. `to_camel_case` still raises `ValueError` for anything else, which includes `_foo`, `foo__bar`, `MAX_SIZE` and a value that is not a string.
- **Digits:** A word may start with a digit, and the digit stays as it is. So `v_2` becomes `v2`.
- **Paths:** Paths use `/` and start at the folder from which imports are resolved. So `app/users.py` is the module `app.users`.
- **Star imports:** When a file has a star import from an outside module, every name that the file reads stays.
- **Bad files:** A `.py` file that does not parse raises `SyntaxError`. Very deeply nested code can hit Python's recursion limit.
- **Python version:** The model needs Python 3.12 or later, because older versions do not give separate tokens for names inside f-strings.
- **Built names:** The model cannot see a name that the program builds from parts, such as `"user" + "_id"`.
- **Names that a framework looks up:** Some frameworks find our names by themselves. For example, pytest calls a function named `pytest_configure` and fills a parameter named `tmp_path`. The model cannot see this, so the caller must list such names in `public`.
- **Inherited methods:** The model does not follow base classes. When a listed class inherits a method from another class of ours, list that class too.
- **Template strings:** Python 3.14 keeps the source text of each expression in a `t"..."` string, so a name inside one counts as a word in a string.
- **`differs_only_by`:** Spacing and comments in `.py` files are not compared, and other files must be equal. It also returns `False` when two names would become one. It does not judge whether a name was allowed to change.
