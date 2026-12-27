# k013: Recipe management system in four levels

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Difficulty:** easy to medium, close to the banking system (k003) | **Roles:** SWE | **Level:** candidate with a master's degree | **Round:** online assessment on CodeSignal, 90 minutes, four levels | **Reported:** Dec 2025 (interview period Oct to Dec 2025), also listed in a May 2026 guide | **Mentions:** 1 | **Tags:** data structures, system design, version control

**Source:** a reported Coinbase interview (Dec 2025). The report describes each level in one or two lines. A practice version in the same source gives the command formats, two limits and one list of commands. It shows no expected outputs. The candidate later wrote that the assessment was passed. The method names, the output texts and all expected results in this file were written for this bank.

## Problem

Build a recipe management system that runs a series of text commands. Each recipe has a name and a size. The system gives one line of output for each command, and that line is a result or an error. The assessment has four levels, and earlier behavior must keep working.

**Level 1:** Store recipes.
- `ADD name size` creates a recipe.
- `UPDATE name new_size` changes the size of a recipe that exists.
- `GET name` returns the size of a recipe.
- `DELETE name` removes a recipe.

**Level 2:** Search and list.
- `SEARCH keyword` finds the recipes whose name contains the keyword, ignoring case.
- `LIST SORT size` lists all recipes in order of size.
- `LIST SORT name` lists all recipes in order of name.

**Level 3:** Add users.
- `ADDUSER user_name` registers a user. The candidate said that this level is very simple.

**Level 4:** Keep a version history of the whole store.
- Each operation that changes the recipes records a version with a version ID.
- `ROLLBACK version_id` brings all recipes back to their state in that version.

In code, write a class `RecipeSystem` with these methods. A failed call raises `RecipeError`, which is a kind of `ValueError`, and changes nothing.

| Method | Returns |
|---|---|
| `add_recipe(name, size)`, `update_recipe(name, new_size)`, `delete_recipe(name)` | the new version ID |
| `get_recipe(name)` | the size |
| `search_recipes(keyword)` | a list of names, in name order |
| `list_recipes(sort_by)` | a list of `(name, size)` pairs, where `sort_by` is `"size"` or `"name"` |
| `add_user(user_name)` | `None` |
| `list_users()` | a list of user names, in name order |
| `rollback(version_id)` | the ID of the version that is now current |
| `version_history()` | a list of `(version_id, action, target)`, oldest first |
| `execute(command)` | the output line for one command |
| `run_commands(commands)` | a list with one output line per command |

The output lines have these forms:

| Command | Output when it succeeds |
|---|---|
| `ADD`, `UPDATE`, `DELETE`, `ROLLBACK` | `version 3` |
| `GET` | `5` |
| `SEARCH` | `"Pasta", "Pasta Salad"`, or `(none)` |
| `LIST SORT` | `"Pasta" 5, "Soup" 7`, or `(none)` |
| `ADDUSER` | `user added` |

Every failed command gives a line that starts with `ERROR: `. The text after that prefix is free.

## Examples

**Example 1:** The commands come from the source, and the outputs were written for this bank.

| Command | Output |
|---|---|
| `ADD "Pasta" 5` | `version 1` |
| `GET "Pasta"` | `5` |
| `UPDATE "Pasta" 10` | `version 2` |
| `DELETE "Pasta"` | `version 3` |
| `SEARCH "Pas"` | `(none)` |
| `LIST SORT size` | `(none)` |
| `ADDUSER "Alice"` | `user added` |
| `ROLLBACK 1` | `version 1` |

After these commands, `GET "Pasta"` gives `5`.

**Example 2 (added for practice):** Search and sort.

| Command | Output |
|---|---|
| `ADD "Tomato Soup" 4` | `version 1` |
| `ADD Pasta 7` | `version 2` |
| `ADD "Onion soup" 4` | `version 3` |
| `SEARCH SOUP` | `"Onion soup", "Tomato Soup"` |
| `LIST SORT size` | `"Onion soup" 4, "Tomato Soup" 4, "Pasta" 7` |
| `LIST SORT name` | `"Onion soup" 4, "Pasta" 7, "Tomato Soup" 4` |
| `ADD Pasta 9` | an error, because the recipe exists |
| `GET pasta` | an error, because names keep their case |

**Example 3 (added for practice):** Changes after a rollback.

| Command | Output |
|---|---|
| `ADD Pasta 5` | `version 1` |
| `UPDATE Pasta 10` | `version 2` |
| `ROLLBACK 1` | `version 1` |
| `UPDATE Pasta 99` | `version 3` |
| `ROLLBACK 1` | `version 1` |
| `GET Pasta` | `5` |
| `ROLLBACK 2` | `version 2` |
| `GET Pasta` | `10` |
| `ROLLBACK 4` | an error, because there is no version 4 |

## Constraints

- A recipe name or a user name has at most 100 characters (source).
- The version history has at most 1000 entries (source).
- A size is a whole number from 0 to $10^9$ (added for practice).
- One thread makes all calls, and all data fits in memory (added for practice).

## Variants

The source lists no variants. These two were written for this bank, and they cover its open points.

- **V1, a rollback is also a version:** The report says that each operation records a version, and it does not say whether a rollback counts. With `RecipeSystem(rollback_adds_version=True)`, a rollback adds a new version whose recipes equal the chosen one, and it returns the new ID. In Example 1, `ROLLBACK 1` then gives `version 4`.
- **V2, a large store:** `CompactRecipeSystem` has the same contract as `RecipeSystem`. It is for a store with very many recipes and a much longer history. The extra memory for one new version must not grow with the number of recipes.

Both classes take the options `rollback_adds_version=False` and `max_versions=1000`.

**Related problem in this bank:** The candidate found level 4 close to the in-memory database (k012), but much simpler.

## Follow-ups

None were reported. These questions were written for this bank:

1. A solution stores a copy of all recipes for each version, and a rollback assigns the stored copy to the current state. What can go wrong?
2. How much memory do full copies need under the stated limits?
3. What changes if each recipe has its own history, so that a rollback affects one recipe?
4. What changes if a rollback must also restore the users?
5. How would you drop the oldest versions when the history is full?
6. How would you support many searches per second?
7. How would you make the class safe for several threads?
8. How would you plan the 90 minutes?

## Assumptions

- **ADD on an existing name:** This is an error, because `UPDATE` exists for that purpose. The suggested solution in the source overwrites the recipe.
- **Same recipe:** Names are compared exactly, so `Pasta` and `pasta` are two recipes. Only `SEARCH` ignores case.
- **Ignoring case:** `SEARCH` compares the `casefold()` value of the keyword with the `casefold()` value of each name. An empty keyword finds every recipe.
- **Search order:** Names come in plain string order, so uppercase letters come before lowercase letters. The source gives no order.
- **Ties:** Recipes with equal sizes come in name order. Names are unique, so no other tie can happen.
- **What records a version:** Each successful `ADD`, `UPDATE` and `DELETE` does. An `UPDATE` to the same size also does. Reads, `ADDUSER` and failed commands do not. A `ROLLBACK` does so only in V1.
- **Version content:** A version holds the recipes just after its operation. IDs start at 1 and go up by one. The empty store before version 1 has no ID, so `ROLLBACK 0` is an error.
- **After a rollback:** No version is removed. Later versions can still be chosen, and the next change takes the next unused ID.
- **Users:** A rollback does not change users. Adding the same user name twice is an error, and user names keep their case.
- **History entries:** The action is the command word, and the target is the recipe name. In V1, a rollback entry has the action `ROLLBACK`, and its target is the chosen version ID as text.
- **Full history:** A command that would need one more version than the limit is an error and changes nothing. Reads, `ADDUSER` and a base rollback still work.
- **Names:** A name has 1 to 100 characters and no double quote. The method calls follow the same rule.
- **Numbers:** A number in a command uses only the ten ASCII digits. Leading zeros are allowed. A sign, a decimal point or any other digit character is an error. In a method call, the value must be an `int`, and `True` or `False` is an error.
- **Command text:** Spaces or other white space separate the parts. A part with white space needs double quotes around it, and there is no escape character. Command words, `SORT`, `size` and `name` are matched exactly. A wrong number of parts, an unclosed quote or an empty command is an error. A command that is not text also gives an error line.
