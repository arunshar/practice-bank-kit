# s088: Corporation class with teams, managers and reporting lines

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** Software Engineer, full-time | **Level:** untagged | **Round:** untagged (a commenter took it to be a phone screen, which is not confirmed) | **Difficulty:** untagged | **Reported month:** Oct 2026 | **Mentions:** 1

**Source:** a reported Microsoft interview (Oct 2026). The candidate reported only a class named `Corporation` and three function names: `setTeam`, `setManager` and `checkReportingLine`. The parameters, the rules, the limits and the example below come from the source's practice version, and the source says that they are assumptions. A trend guide also lists the title, without any problem text. The same interview asked the candidate to write a random forest by hand.

## Problem

Write a class `Corporation` that remembers two separate facts about each person: the team they belong to, and the person they report to directly. A person has one direct manager or none, and the manager may belong to a different team.

- **`setTeam(employee, team) -> None`:** Add the employee with this team when the name is new. When the person already exists, change only the team and keep their manager.
- **`setManager(employee, manager) -> None`:** Make `manager` the employee's direct manager in place of any earlier one. A null manager removes the link. The employee must exist, and so must the manager when it is not null. People may not manage themselves, and the reporting links may never form a loop. A call that breaks a rule reports an error and changes nothing.
- **`checkReportingLine(employee, manager) -> bool`:** Tell whether `manager` is above `employee`, either directly or through other managers. Both people must exist. Asking about a person and themselves gives false.

Then write a small driver for the class. Its input is a JSON object with an `operations` array, and each item is `[method_name, argument1, argument2]` with the method name in lowercase. Its output is a JSON array with one item per operation: `null` for a successful update, `true` or `false` for a query, and `"error"` for a call that breaks a rule. The driver keeps going after an error.

## Examples

Example 1 comes from the source.

```text
input:  {"operations":[["setteam","Alice","Engineering"],["setteam","Bob","Sales"],["setmanager","Alice","Bob"],["checkreportingline","Alice","Bob"],["checkreportingline","Bob","Alice"]]}
output: [null,null,null,true,false]
```

Example 2 is mine. It shows errors in the middle of a script.

| # | Operation | Result | Reason |
|---|---|---|---|
| 1 | `["setmanager","A","B"]` | `"error"` | Nobody exists yet. |
| 2 | `["setteam","A","T"]` | `null` | A is added. |
| 3 | `["setteam","B","T"]` | `null` | B is added. |
| 4 | `["setmanager","A","B"]` | `null` | A now reports to B. |
| 5 | `["setmanager","B","A"]` | `"error"` | This would form a loop. |
| 6 | `["checkreportingline","A","B"]` | `true` | The failed call changed nothing. |
| 7 | `["checkreportingline","A","C"]` | `"error"` | C does not exist. |
| 8 | `["setmanager","A",null]` | `null` | The link is removed. |
| 9 | `["checkreportingline","A","B"]` | `false` | A has no manager now. |

## Constraints

The practice write-up added these limits, and the candidate did not report any.

- There are at most $10^4$ operations and at most $10^4$ employees.
- Names of people and teams have 1 to 100 characters.
- Method names and argument counts are valid.

## Variants

The source shows none. I added one, because the three reported names also fit a second reading.

- **Managers belong to teams (mine):** `setManager(team, manager)` names the manager of a whole team, and every other member of that team reports to that person. The manager may be a member of the team or of another team. `setTeam(employee, team)` and `checkReportingLine(employee, manager)` keep their shape. Loops are still not allowed. Write this as `TeamLedCorporation`.

## Follow-ups

The source shows none. These are mine, and an interviewer could reasonably ask them.

1. Queries are far more frequent than updates. How would you make `checkReportingLine` faster?
2. Both updates and queries are frequent, and chains are long. What would you use?
3. Several threads call the class at once. What can go wrong, and how do you fix it?
4. How would you remove an employee who has direct reports?
5. How would you allow a second, dotted-line manager?
6. How would you store this in a SQL database?

## Assumptions

- **Method names:** The class uses the candidate's spelling, such as `setTeam`. The driver uses the lowercase spelling of the practice version.
- **Error style:** The class raises `ValueError`, and the driver turns it into `"error"`.
- **Who exists:** Only `setTeam` creates a person. `setManager` and `checkReportingLine` never do.
- **Null manager:** Removing a manager from a person who has none succeeds. Removing a manager from an unknown person is an error. A null name in `checkReportingLine` is an error.
- **Same manager again:** Setting the manager that a person already has succeeds and changes nothing.
- **Self query:** `checkReportingLine(x, x)` is false when x exists and an error when x does not.
- **Names:** Names are compared exactly, so case matters. An empty name or a value that is not a string is an error. The 100-character limit is trusted and not checked. A person and a team may share a name.
- **Malformed scripts:** The limits promise valid method names and argument counts. The driver raises `ValueError` to its caller when that promise is broken.
- **Extra readers:** I added `getTeam` and `getManager`, so that tests can confirm that a rejected call changed nothing.
- **Variant rules:** A person who manages their own team has no manager above them. A person who moves to another team still manages the teams they managed before. A team may receive a manager before it has members.
