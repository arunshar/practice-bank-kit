# a089: Employee total-cost object model

**Metadata:** kind: coding, object-oriented design style | topic: arrays, hashing and prefix sums | roles: SWE | level: not given | round: onsite coding | reported: Jul 2026 (last asked 22 Jul 2026) | mentions: 1 | difficulty: medium | frequency: single report

**Source:** a reported Amazon interview (Jul 2026). The full question page was available, with the requirements and preparation notes. It shows no example values. The interface, the units, the examples, the limits and most of the variants and follow-ups are mine.

## Problem

**From the source:** A company wants to know what each employee costs it in total. Each employee record stores a level, a title, a location and a base salary, and it may store more. Four amounts add up to the cost:

- the base salary
- a tax that is a fixed percentage of the base salary
- a benefits amount that is looked up by the pair of level and title
- an adjustment that is looked up by the location, which may add to the total or deduct from it

Your job has two parts. First, model the employee and the two reference tables. Second, write the calculation that turns one employee into one cost figure.

So the rule is:

total = base salary + tax on the base salary + benefits + location adjustment

**Added, so that the task has one right answer:** Money is a whole number of cents. A tax rate is a whole number of basis points, where 10,000 basis points equal 100%. The tax is rounded to a whole cent, and exactly half a cent rounds up.

**Interface, added:**

| Piece | What it does |
|---|---|
| `Employee(employee_id, base_salary_cents, level, title, location)` | It holds one employee. |
| `BenefitsTable({(level, title): cents})` | `lookup(level, title)` returns the benefits amount. |
| `LocationTable({location: amount_cents})` | `adjustment(location, salary_cents)` returns the signed amount. |
| `PercentageTax(rate_bps)` | `tax(salary_cents)` returns the tax. |
| `CostCalculator(tax_policy, benefits, locations, extra_parts=())` | `breakdown(employee)` returns a `CostBreakdown`, and `total_cost(employee)` returns the total in cents. |

A `CostBreakdown` has `base_salary_cents`, `tax_cents`, `benefits_cents`, `location_adjustment_cents`, `extra_cents` and `total_cents`. A lookup with no entry raises `MissingEntryError`.

## Examples

The source shows no example values. All of these are mine.

The tax rate is 1,000 basis points (10%). The tables are:

| Level and title | Benefits in cents |
|---|---|
| L4, SDE | 1,500,000 |
| L5, SDE | 2,000,000 |
| L5, Manager | 2,500,000 |

| Location | Adjustment in cents |
|---|---|
| Austin | 0 |
| Seattle | 1,200,000 |
| Remote | -900,000 |

| Employee | Base salary | Tax | Benefits | Adjustment | Total |
|---|---|---|---|---|---|
| L4 SDE in Austin | 10,000,000 | 1,000,000 | 1,500,000 | 0 | 12,500,000 |
| L5 SDE in Seattle | 15,000,000 | 1,500,000 | 2,000,000 | 1,200,000 | 19,700,000 |
| L5 Manager in Remote | 15,000,000 | 1,500,000 | 2,500,000 | -900,000 | 18,100,000 |

**Rounding example:** An L4 SDE in Austin has a base salary of 105 cents, and the benefits entry for that pair is 0. The tax is 10.5 cents, which rounds to 11. The total is 116.

**Missing entry example:** An L6 SDE in Austin raises `MissingEntryError`, because the benefits table has no entry for that pair.

## Constraints

The source gives no limits. These are mine.

- There can be up to 1,000,000 employees, and one set of tables serves all of them.
- Amounts are integers of any size. Salaries and benefits are at least 0, and a location adjustment may be negative.
- A tax rate is between 0 and 10,000 basis points, with both ends allowed.
- The total cost of an employee must be at least 0.
- Invalid input raises `ValueError`. A lookup with no entry raises `MissingEntryError`.

## Variants

The source shows no separate variants. These are mine, and all of them are coded. Variant 4 comes from a remark in the source that both shapes of the lookup work.

1. **Percentage by location:** `PercentLocationTable({location: multiplier_bps})` has the same `adjustment` method. The adjustment is the salary times the multiplier, rounded half up, minus the salary. A multiplier is at least 1 basis point.
2. **Tax on the adjusted salary:** `AdjustedSalaryTaxCalculator` takes the same arguments as `CostCalculator`. It taxes the base salary plus the location adjustment, and it raises `ValueError` if that sum is below 0.
3. **Tax by salary band:** `BracketTax([(start_cents, rate_bps), ...])` works with the same calculator. Each rate applies only to the part of the salary between its own start and the next start. The bands (0, 1,000) and (10,000, 500) give a tax of 1,250 cents on 15,000 cents.
4. **Two-level benefits table:** `NestedBenefitsTable({level: {title: cents}})` has the same `lookup` method.
5. **A new cost part:** Each item of `extra_parts` has `amount(employee)`, which returns cents. The calculator adds these amounts into `extra_cents`, and an amount that is not an integer raises `ValueError`.
6. **Payroll totals:** `payroll_total(employees, calculator)` returns the cost of the whole company. `payroll_total_by(employees, calculator, field)` returns totals grouped by `"level"`, `"title"` or `"location"`.

## Follow-ups

**Points that the source tells the candidate to state or settle:**

1. Where does the tax rate live?
2. What happens when a level, a title or a location is unknown?
3. How do you represent an adjustment that deducts?
4. How do you keep precision when you apply a percentage to money?
5. How would you add a new cost part, and which classes would change?
6. Can you sketch the classes in ten minutes and write one test for each cost part?

**Mine:**

7. Rates change every year. How do you compute the cost for a past date?
8. How does an update to a table stay safe while a payroll run is reading it?
9. How would you run this for millions of employees, and what would you store?
10. What changes when employees are paid in different currencies?

## Assumptions

1. **Tax base:** The source says the tax is a percentage of the base salary. The location adjustment and the benefits are not taxed.
2. **Kind of adjustment:** The source suggests a plain signed amount. A percentage by location is variant 1.
3. **Meaning of the tax:** It is a cost that the employer pays on top of the salary. It is not money withheld from pay.
4. **One tax rate:** The base problem has one rate for the whole company, and the tax object holds it.
5. **Benefits key:** The level and the title form one key together. An entry for (L5, SDE) says nothing about (L5, Manager).
6. **Missing entries:** An unknown pair or location raises `MissingEntryError`. No default amount is used.
7. **Negative results:** A deduction may be larger than the salary if tax and benefits keep the total at 0 or more. A total of exactly 0 is allowed, and a total below 0 raises `ValueError`.
8. **Rounding:** Exactly half a cent rounds up. The total is the sum of the rounded parts, so a breakdown adds up exactly.
9. **Band edges:** The first band starts at 0, and later starts strictly increase. A salary exactly at a band's start has nothing in that band. The bands are summed before the single rounding step.
10. **Names:** Employee ids, levels, titles and locations are strings with at least one character that is not white space. They match exactly, so "seattle" and "Seattle" differ.
11. **Numbers:** `True`, `False` and floats such as `100.0` are not accepted where an integer is expected.
12. **Table updates:** A table copies its input, including inner dictionaries.
13. **Payroll:** An empty company costs 0 and has no groups. The same employee id twice raises `ValueError`. One failing employee makes the whole call fail, so a partial total is never returned.
14. **Period:** Every amount covers the same period, such as one year.
