# r026: Employee payroll system

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** SDE-2 | **Round:** onsite technical round 3 (system design and architecture) | **Reported:** Jun 2026 | **Mentions:** 1

**Source:** a reported Rippling interview (Jun 2026). The report is short. It gives the task and four discussion points, and it gives no numbers. The candidate reported passing the loop, but two readers doubted the report. The candidate also thought that no single right answer exists, and advised comparing the approaches of several AI assistants.

## Problem

A company must pay its employees the right amount, on the right day, exactly once. Design the system that does this for many employers.

The system has four main jobs:

1. **Pay frequencies:** It supports several pay schedules at the same time. Monthly pay and pay every two weeks are the reported examples.
2. **Taxes:** It computes tax for employees in different regions and countries, where the rules are complex and differ from place to place.
3. **Payday load:** It stays responsive when many people use it and many paychecks are computed around the same payday.
4. **No double payment:** It keeps its data consistent, so no employee is paid twice, even under heavy load.

Present the API, the tables and their keys, the path from employee data to a bank payment, and the way you handle failures.

## Examples

The report gives no examples. The cases below were written for this bank, and their tax rules are invented to keep the arithmetic easy.

**Invented rules:** Income tax is 10% of the first 20,000 a year and 20% of the rest. Social tax is 5% of the first 100,000 a year.

| Case | Input | Expected result |
|---|---|---|
| Monthly pay | Salary 60,000 a year, monthly | Gross 5,000.00, income tax 833.33, social tax 250.00, net 3,916.67 |
| Pay every two weeks | Salary 60,000 a year, 26 pay dates | Gross 2,307.69, income tax 384.61, social tax 115.38, net 1,807.70 |
| Yearly limit reached | Social wages so far 98,000, new gross 5,000 | Only 2,000 is taxed, so social tax is 100.00 |
| Pay date on a holiday | Pay date is a bank holiday | The money arrives on the business day before |
| Repeated approval | An administrator clicks "approve" twice | One approved run and one payment per employee |
| Two pay runs near the yearly limit | Social wages so far 98,000, and a regular run and a bonus run of 5,000 each are approved together | The two runs together are taxed on 2,000, so social tax totals 100.00 and not 200.00 |
| Lost bank answer | The bank file is sent, and the connection drops | The file is `unknown`, and no second file goes out until the bank's answer is known |

## Constraints

- Several pay frequencies run side by side, and one employer can use more than one.
- Tax rules differ by region and by country.
- Traffic and computation peak around paydays.
- No payment may be made twice.
- The report gives no scale, latency or storage targets. You must propose them.
- The length of this round is not reported. Most rounds in this loop last 60 minutes.

## Variants

The report describes no variants. The trend guide lists the same question by title only, as a payroll architecture question at SDE-2.

## Follow-ups

The report gives these four discussion points:

1. How do you support several pay frequencies, for example monthly and every two weeks?
2. How do you handle complex tax rules for different regions and countries?
3. How do you handle heavy concurrent use and computation on payday?
4. How do you keep the data consistent, so that no payment is made twice under heavy load?

These extra questions were written for practice, and no report contains them:

5. A salary change arrives late and applies to a period that was already paid. What happens?
6. A bonus run and a regular run for the same person are approved at the same moment. Is the tax still right?
7. A tax authority publishes a new rate that takes effect next week. How do you release it safely?
8. The bank returns a payment because the account is closed. How do you pay the person without paying twice?
9. An attacker changes an employee's bank account just before payday. How do you limit the damage?

## Assumptions

The report leaves these points open. The model answer uses the choices below.

| Open point | Choice |
|---|---|
| Scale | 1 million employees, 20,000 employers and 10 countries |
| Mix of frequencies | 30% monthly, 20% twice a month, 40% every two weeks, 10% weekly |
| Busiest payday | 60% of all employees share one pay date |
| Who moves the money | Our system creates bank instructions. A partner bank or a local payment provider moves the funds. |
| Funding | We collect the money from the employer before we pay the employees. |
| Tax content | Rates come from a specialist provider or an internal tax team. We own the engine that applies them. |
| Approval | A person at the employer approves every run before money moves. |
| Timing | Approval closes four business days before the pay date, and the bank file leaves two business days before it. |
| Pay period | Employees are paid after the period ends, so hours are known when the run starts. |
| Meaning of "no double payment" | One paycheck leads to at most one successful bank payment for each part of a split deposit. |
| If we must choose | A short delay is better than a second payment, but a late payment pages a person at once. |
| Out of scope | Time tracking, benefits enrollment, year-end form layout and contractor payments |
