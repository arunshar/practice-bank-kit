# g046: License plate generation

**Metadata:** kind coding | topic Backtracking and recursion, tagged combinatorics and string | roles SWE | level new grad PhD | round onsite coding, question 1 of two | reported Oct to Dec 2026 (a reported Google interview) | mentions 1

## Source note

The report named the question but did not include its text. The candidate said it felt new and hard to finish. The second round of the same loop was the weighted tree distance sum (g014). The statement below is the standard form of this question, and the **Assumptions:** list marks every choice that the report did not fix.

## Problem

A motor vehicle office issues license plates of a fixed length L, where L is 5 by default. Each character is a digit (0 to 9) or an uppercase letter (A to Z). A plate always has its digits first and its letters last, so a plate with j letters is L minus j digits followed by j letters.

The office issues plates in groups. It first issues every plate with no letters, then every plate with one letter, then every plate with two letters, and so on until the plates that are all letters. Inside one group, the digit part counts up fastest and the letter part counts up slowest.

Write a function that takes a 0-based index n and returns the n-th plate in this sequence. Raise an error when n is negative or past the last plate.

## Examples (L = 5)

| n | plate |
|---|---|
| 0 | 00000 |
| 1 | 00001 |
| 99999 | 99999 |
| 100000 | 0000A |
| 100001 | 0001A |
| 109999 | 9999A |
| 110000 | 0000B |
| 359999 | 9999Z |
| 360000 | 000AA |
| 19244735 | ZZZZZ (the last plate) |

The total number of plates for L = 5 is 19,244,736.

## Variants

1. **Letters fastest:** Inside a group, the letter part counts up fastest, as on a car odometer. The group with one letter then starts 0000A, 0000B, ..., 0000Z, 0001A.
2. **Inverse:** Given a plate, return its index in the sequence.
3. **Next plate:** Given a plate, return the plate that comes after it.
4. **Restricted alphabet:** Some letters such as I, O and Q are banned because they look like digits. The letter alphabet becomes a parameter.
5. **Pattern plates:** A state uses a fixed format such as "LLL-DDDD", where L is a letter, D is a digit, and other characters are literal. Generate every plate in order with backtracking, and also return the k-th plate directly.
6. **All lengths:** Plates of length 1, then length 2, up to a maximum length are listed one after another. Return the n-th plate of that combined list.
7. **Generate all:** Print every plate in order for a small L.

## Follow-ups

1. What is the closed form for the total number of plates?
2. Can you answer the query in time that does not depend on the number of plates?
3. How would you issue plates to many offices at once without duplicates?
4. How does the answer change when n can be larger than a 64-bit integer?
5. How would you skip plates that spell banned words?

## Assumptions:

- The plate length L is 5 unless a test passes another value, and L can be 0.
- Indices are 0-based, so index 0 is "00000".
- The base order puts the digit part as the fastest-changing part inside a group. Variant 1 covers the other order.
- Letters are the 26 uppercase English letters and digits are 0 to 9, unless the restricted alphabet variant passes others.
- The function returns one plate per call. Listing all plates is a variant, because about 19 million plates is too many to list in an interview.
- An invalid index raises IndexError, and a plate that is not digits followed by letters raises ValueError.
- Pattern plates come out in lexicographic order of each slot's alphabet, with the leftmost slot changing slowest.
