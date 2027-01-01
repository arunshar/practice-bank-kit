# k002: Choose transactions for a block by fee and size

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** not tagged, treated as SWE | **Level:** not tagged | **Round:** onsite coding | **Reported:** May 2026 | **Mentions:** 7

**Source:** a reported Coinbase interview (May 2026). Only a short summary was available. It gave the name of the problem, the fee-to-size ratio, the parent and child links, and notes on how interviewers react. The signatures, the exact rules, the numbers and all the examples below were written for this bank.

## Problem

A miner is building the next block from a pool of pending transactions. Each transaction has an id, a fee and a size. The block has a fixed capacity, and the sizes of the chosen transactions must not add up to more than that. A transaction goes in whole or not at all. The miner keeps the fees, so the block should collect a high total fee.

The interviewer may give no signature, so define the input yourself. This bank uses the following one.

```python
Transaction(tx_id: str, fee: int, size: int, parent_id: Optional[str] = None)
```

**Part 1:** Write `fill_block(transactions, capacity) -> list[str]` for a pool in which no transaction has a parent. The house rule is to prefer the highest fee per unit of size. A transaction that does not fit in the room left is skipped, and the block goes on to the next one. Return the ids in the order they are added.

**Part 2:** Write `fill_block_with_parents(transactions, capacity) -> list[str]`. A transaction may now name one parent, and it is valid in the block only when that parent is in the block too. The parent may have a parent of its own. The package of a transaction is the transaction plus all its ancestors that are not in the block yet. Each step adds the package with the highest total fee per unit of total size among the packages that still fit. Return the ids in the order they are added, with each parent before its child.

## Examples

All six examples were written for this bank, because the source shows none. Each row lists id, fee, size and parent.

**Example 1:** The capacity is 10.

```text
a 60 5
b 40 4
c 30 3
d 7 1
fill_block -> [a, c, d]
```

The rates are 12, 10, 10 and 7. The tie between `b` and `c` goes to the smaller size. After `a` and `c`, only 2 units are left, so `b` is skipped and `d` goes in. The fee is 97.

**Example 2:** The capacity is 10.

```text
x 7 6
y 5 5
z 5 5
fill_block -> [x]
```

**Example 3:** The capacity is 8.

```text
p 1 4
c 50 2 p
q 20 4
fill_block_with_parents -> [p, c]
```

The package of `c` has fee 51 and size 6, which gives a rate of 8.5. The rate of `q` is 5.

**Example 4:** The capacity is 10.

```text
p 2 4
a 30 2 p
b 20 2 p
q 16 4
fill_block_with_parents -> [p, a, b]
```

**Example 5:** The capacity is 6.

```text
p 0 2
c1 12 2 p
c2 10 2 p
q 14 4
fill_block_with_parents -> [q, p]
```

**Example 6:** The text `"p 1 4\n\nc 50 2 p\nq\t20 4\n"` parses into the pool of example 3.

## Constraints

The source shows no numeric limits. These limits were written for this bank.

- Part 1 has up to 100,000 transactions.
- Part 2 has up to 2,000 transactions, and a parent chain can be as long as the pool.
- Fees are integers of at least 0, and they can be larger than $10^{17}$.
- Sizes are integers of at least 1, and the capacity is an integer of at least 0.

## Variants

- **Parent and child transactions:** This is Part 2. The source lists it in the same row as the base problem.
- **Largest possible fee:** Write `best_possible_fee(transactions, capacity) -> int`. It returns the largest fee that any valid block can collect, with or without parents. The answers for examples 1 to 5 are 107, 10, 51, 52 and 22. The source reports interviewers who push candidates in this direction, and the function itself is my addition.
- **Parse the input:** Write `parse_transactions(text) -> list[Transaction]`. Each line has an id, a fee, a size and an optional parent id. The source says that onsite candidates should be ready to define the input, parse it and write their own tests.

## Follow-ups

The first two come from the reported notes, and the other four were written for this bank.

1. The interviewer says that your block does not have the largest possible fee. How do you answer?
2. Why do you need neither a heap nor dynamic programming here?
3. Example 5 collects 14, but 22 is possible. What went wrong, and how would you improve it?
4. What changes when a transaction can have several parents?
5. New transactions arrive all the time, and some replace older ones. How do you keep the block up to date?
6. Which tests would you write first?

## Assumptions

- **Goal:** Parts 1 and 2 follow the stated rule exactly, even when another block would collect more. `best_possible_fee` covers the exact goal.
- **Tie in Part 1:** Equal rates go to the smaller size, and then to the smaller id in Python string order.
- **Tie in Part 2:** Equal package rates go to the smaller total size, and then to the smaller id of the transaction that the package belongs to.
- **Exact comparison:** Two rates are equal only when they are equal as fractions. Rounding must not create a tie.
- **Exact fit:** A transaction or package whose size equals the room left does fit.
- **Zero values:** A fee of 0 is valid, and such a transaction still fills spare room. A size of 0 raises ValueError. A capacity of 0 gives an empty block.
- **Parents in Part 1:** `fill_block` raises ValueError when a transaction names a parent, because ignoring the link could build an invalid block.
- **Unknown parent:** Every parent must be in the pool. A parent that is already confirmed in an older block should be given as no parent. Any other unknown parent raises ValueError, and so does a parent id that is not a string.
- **Bad input:** Repeated ids, empty ids, parent cycles, negative numbers, booleans and non-integers raise ValueError.
- **Input order:** The order of the pool never changes the result.
- **Text format:** Fields are separated by spaces or tabs, a line ends with a line feed that may follow a carriage return, and blank lines are ignored. Numbers use only the ASCII digits 0 to 9. A line that is not blank raises `ValueError` when it has fewer than three fields, more than four fields or a bad number. `parse_transactions` checks only the format of each line. The functions that receive the pool check the rest, such as a size of 0, a repeated id or an unknown parent.
