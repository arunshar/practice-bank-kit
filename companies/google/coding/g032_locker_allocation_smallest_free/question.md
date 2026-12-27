# g032: Locker Allocation That Hands Out the Smallest Free Locker

**Metadata:** kind coding, topic heaps, top-k, intervals and sweep line, roles SWE new grad, level new grad, round 2 (coding, after a behavioral round 1), source a reported Google interview (Aug 2026), interview window Jul to Sep 2026, mentions 1.

## Problem

A building has N lockers, numbered 1 through N, and every locker starts empty. You receive Q operations and must process them in the given order.

Each operation is one of two kinds:

1. `STORE userId` places this user's item into the empty locker with the smallest number. The system outputs that locker number.
2. `PICKUP userId` empties the locker that this user holds. The system outputs that locker number, and the locker becomes free for later STORE operations.

The input guarantees three things. A user who calls STORE does not already hold a locker. A user who calls PICKUP always holds one. At least one locker is free whenever a STORE arrives.

**Input format:** The first line holds `N Q`. Each of the next Q lines holds `STORE userId` or `PICKUP userId`.

**Output format:** The program prints one locker number per operation, one per line.

**Constraints:** $1 \le N, Q \le 2 \cdot 10^5$, and a userId contains no whitespace.

## Example

Input data: N = 3, Q = 6, operations STORE alice, STORE bob, PICKUP alice, STORE carol, PICKUP bob, STORE dave.

Output data: 1, 2, 1, 1, 2, 2.

The walk-through goes as follows. Alice gets locker 1 and Bob gets locker 2. Alice frees locker 1, so Carol receives locker 1 because it is now the smallest free number. Bob frees locker 2, and Dave then receives locker 2.

**Note on the source:** The record gives the statement, the input and output format, the constraints and the one example above. Variant 2 comes from the reporter's own paraphrase. Variant 3 and every follow-up were added for this bank and were not reported.

## Variants

1. **Base (smallest free number):** Every STORE receives the smallest-numbered free locker.
2. **Most recently freed first:** The reporter's own short summary described the rule as reusing the most recently assigned or freed locker. Under this reading, a STORE reuses the locker that was freed most recently, and it takes the next never-used locker only when no freed locker is waiting.
3. **Sized lockers:** Each locker has a size class, and each item has a size. A STORE must go into the smallest size class that fits the item, and within that class it takes the smallest locker number.

## Follow-ups

1. How do you handle N as large as $10^9$, where you cannot put every locker into a heap at the start?
2. How should the system behave on invalid input, such as a STORE from a user who already holds a locker, a PICKUP from an unknown user, or a STORE when every locker is full?
3. How would you also answer "who holds locker k?" in $O(1)$?
4. How would you make the allocator safe when many kiosks call it at the same time?
5. How would you add an expiry, so that an item left longer than T hours is moved out and its locker is freed?

## Assumptions

- **Rule conflict:** The full problem statement says smallest free number, and the reporter's paraphrase says most recently assigned. This entry treats smallest free number as the base rule, because the sample output matches it, and it treats the other reading as Variant 2.
- **Variant 2 tie rule:** When no freed locker is waiting, the system hands out the smallest locker number that has never been used.
- **Variant 3 ties:** When an item fits several size classes, the system picks the smallest class that has a free locker. Inside that class it picks the smallest locker number. When no class at or above the item size has a free locker, the STORE fails with an error.
- **Size semantics:** Size classes are integers starting at 1, and an item of size s fits any locker whose class is at least s.
- **Invalid operations in the base problem:** The input guarantees rule them out, so the base code may assume valid input. The class version still raises a clear error on bad input, which is the stated choice for Follow-up 2.
- **User ids:** User ids are case-sensitive strings, and a user may store again after picking up.
- **Output:** Output is returned as a list of integers in operation order.
