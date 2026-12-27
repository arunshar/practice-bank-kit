# a089 solution: Employee total-cost object model

The question page gives the four cost parts and the preparation notes. It gives no example values, so there is no source example to check against.

**Clarifying questions:**

1. Is the tax a percentage of the base salary, or of the salary after the location adjustment? The reported page says base salary.
2. Is the location adjustment a signed amount or a percentage? A signed amount is the simplest reading.
3. Does the employer pay this tax on top of the salary? I assume that it does.
4. Where does the tax rate come from, and is there only one?
5. Do the level and the title together pick one benefits amount?
6. What should happen when a table has no entry: an error or a default?
7. Which unit and which rounding rule should money use?

The reading of the rules changes the answer. Take a base salary of 150,000 dollars, a location adjustment of 12,000 dollars, a 10% tax and 20,000 dollars of benefits.

| Reading | Formula | Total in dollars |
|---|---|---|
| Tax the base salary (the reported rule) | $150{,}000 + 15{,}000 + 20{,}000 + 12{,}000$ | 197,000 |
| Tax the adjusted salary | $162{,}000 \times 1.1 + 20{,}000$ | 198,200 |

**Brute force:** Keep each table as a list of rows and scan it for every employee. With $n$ employees, $B$ benefits rows and $L$ location rows, a payroll run costs $O(n(B + L))$ time. A chain of `if` statements for levels and cities has the same cost, and every new city then needs a code change.

**Optimal approach:** Keep the data, the tables and the formula in separate classes.

- **`Employee`:** It is an immutable record. It holds facts about the person and knows nothing about rates.
- **`BenefitsTable`:** It is a dictionary whose key is the tuple `(level, title)`. One lookup answers one question.
- **`LocationTable`:** It maps a location string to a signed number of cents. A deduction is a negative number, so it needs no special case.
- **`PercentageTax`:** It holds the tax rate and exposes one method.
- **`CostCalculator`:** It receives these parts in its constructor and holds only the formula.

The key insight is that the tables and rates change often, while the formula rarely changes. A new city is new data. A new kind of tax is a new class with a `tax` method. A new cost part is a new table with an `amount(employee)` method. None of these edits `Employee`.

For base salary $S$, tax rate $t$, benefits $b$ and location adjustment $a$, the calculation is

$$\text{total} = S + \text{round}(S t) + b + a.$$

All values are integers. A rate in basis points gives `(cents * bps + 5000) // 10000`, which rounds half a cent up for values that are at least 0.

**Why it is optimal:** A payroll total has to look at every employee's salary. Suppose that a program skips one salary. Raising that salary by 10,000 cents raises the true total by at least 10,000 cents, because the base salary is counted and the tax does not go down. The program would still return the old answer. So a correct program needs $\Omega(n)$ time, and the dictionary version meets that bound in expected time. For one employee with no extra parts, the work is a constant number of steps.

**Complexity:** Arithmetic on cent amounts counts as one step here.

| Operation | Time | Space |
|---|---|---|
| Build the tables | $O(B + L)$ expected | $O(B + L)$ |
| `total_cost` for one employee with $p$ extra parts | $O(1 + p)$ expected | $O(1)$ |
| `payroll_total` for $n$ employees | $O(n(1 + p))$ expected | $O(n)$ for the set of ids |
| `payroll_total_by` | $O(n(1 + p))$ expected | $O(n)$ for the ids, plus one total per group |
| `BracketTax.tax` with $k$ bands | $O(k)$ | $O(1)$ |

**Variants:**

1. **Percentage by location:** `PercentLocationTable` returns the difference between the multiplied salary and the salary. The calculator does not change, because the method still returns signed cents.
2. **Tax on the adjusted salary:** `AdjustedSalaryTaxCalculator` overrides one small method that picks the taxed amount. Ask which rule is wanted before you write either one.
3. **Tax by salary band:** `BracketTax` walks the bands from the bottom and sums the exact products, then rounds once. A cap on taxed salary is the case where the last band has rate 0.
4. **Two-level benefits table:** A nested dictionary groups titles under a level, which helps if you often list one level. The tuple key is shorter and has one failure point. An unknown level and an unknown title raise the same error in both.
5. **A new cost part:** The calculator sums `amount(employee)` over the extra parts. A stock grant or an equipment allowance is then one new class. A further step would name each part in the breakdown.
6. **Payroll totals:** Both functions share one generator that checks for repeated ids. They read the employees once, so a database cursor works as input.

**Follow-ups:**

1. **Where the tax rate lives:** It lives in the tax object that the calculator receives. It is not a constant inside `total_cost`, and it is not a field on each employee. A test or a new tax year can pass a different object.
2. **Unknown level, title or location:** I raise `MissingEntryError` with the key in the message. A silent 0 would report a cost that is too low or too high, and nobody would notice. If the business wants a default, I add an explicit default and log each use.
3. **A deduction:** It is a negative number of cents in the location table. The same addition handles it. I reject a total below 0, because it points to bad table data.
4. **Precision:** I keep integer cents and integer basis points, and I round in one stated place with a stated rule. Binary floats cannot store most decimal fractions exactly. `decimal.Decimal` with a chosen rounding mode is the other good option.
5. **A new cost part:** I write a table class with `amount(employee)` and pass it in `extra_parts`. `Employee` and the old tables stay as they are.
6. **Ten-minute sketch:** I write `Employee`, the two tables, the tax and `total_cost` first. Then I add one test for base salary, one for tax, one for benefits and one for a negative adjustment. I add the missing-key test if time allows.
7. **Past dates:** I store each table entry with its start date and never overwrite an old row. For each key I keep the start dates sorted and binary search for the last one on or before the requested date.
8. **Updates during a run:** The tables have no method that changes them. An update builds a new calculator and swaps one reference. A run keeps its old calculator, so it never mixes old and new rates.
9. **Millions of employees:** Employees are independent, so I split them by id and add the partial totals. The tables are small enough to copy to every worker. I store each breakdown with the table version. In SQL, this is two joins and a `GROUP BY`.
10. **Several currencies:** I add a currency code to each amount and refuse to add different codes. Each cost is computed in the local currency and converted once, at reporting time, with a dated rate. Currencies also differ in their number of decimal places.

**Pitfalls:**

- Taxing the adjusted salary when the interviewer said base salary. The table above shows the gap.
- Keying benefits by level alone, or joining the two strings. The pairs ("L1", "0X") and ("L10", "X") both join to "L10X", while a tuple keeps them apart.
- Returning 0 for a missing key through `dict.get(key, 0)`, or letting a bare `KeyError` escape with no explanation.
- Treating a deduction as a separate branch. A signed amount needs no branch.
- Using Python's `round`, which sends an exact half to the nearest even number. `round(10.5)` is 10, and this question's rule gives 11.
- Rounding in some places and not others. In variant 1, take 105 cents, a 110% location and a 10% tax with no benefits. Rounding each part gives 127 cents, and the exact total is 126.
- Making a subclass of `Employee` for each title. A promotion would then need a new object type, although only the data changed.
- Accepting `True` as a salary. In Python, `bool` is a subclass of `int`.

**How to say it in the interview:**

1. "The total is base salary, plus tax on the base salary, plus benefits, plus a signed location adjustment. Is that right?"
2. "I see facts about the employee, reference tables that change often, and a formula that rarely changes. I will give each its own class."
3. "Benefits depend on level and title together, so I will use the pair as a dictionary key. An unknown key raises a clear error."
4. "I will keep money in integer cents and round the tax half up." Then write `Employee`, the tables and the calculator.
5. "I will test one part at a time. A salary of 150,000 gives 15,000 of tax, and benefits add 20,000. An adjustment of minus 9,000 gives 176,000."
6. "A new cost part is a new table that I pass to the calculator. A payroll run is linear in the number of employees."
