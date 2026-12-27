# g020: Mahjong winning hand detection with 14 tiles

**Metadata:** kind coding | topic backtracking and recursion | roles SWE | level not stated | round phone screen and onsite coding (Round 1 of an in-person onsite, 45-minute slot) | reported Oct 2026, last asked Oct 2026 | mentions 1

Source: a reported Google interview (Oct 2026). The report tags the problem as medium difficulty, with recursion and simulation.

## Problem

You are given a Mahjong hand as a list of 14 integers, and each integer names one tile. Decide whether the hand is a winning hand. A winning hand splits into exactly one pair and four melds, and every tile belongs to exactly one of these five groups.

A pair is two identical tiles. A meld is one of two shapes. A triplet is three identical tiles. A run is three tiles of the same suit whose ranks are consecutive, such as 3, 4 and 5 of dots.

The interviewer keeps the prompt short on purpose. You are expected to ask how the integers map to suits and ranks, whether honor tiles exist, and whether flower tiles count, before you write code.

## Examples

The source gave no concrete hands, so these examples are constructed for this bank. They use compact notation, where `123m` means ranks 1, 2 and 3 of characters, `p` is dots, `s` is bamboo, and `z` is the honor tiles numbered 1 to 7.

**Example 1:** `123456789m 123p 55s` wins. The groups are 123m, 456m, 789m, 123p and the pair 55s.

**Example 2:** `111m 999p 11s 555z 777z` wins. It has four triplets and the pair 11s.

**Example 3:** `111222333m 456p 77s` wins. The block 111222333m can be read as three triplets or as three runs, and either reading works here.

**Example 4:** `11123456789995m` wins. This is the nine-gates shape plus a 5m. The pair must be 11m or 99m or 55m, and only some choices work, so the search must try more than one pair.

**Example 5:** `123456m 123p 11s 89m 1z` loses. The tiles 8m, 9m and 1z cannot form a meld.

**Example 6:** `89m 1p 123456p 789s 11z` loses. The tiles 8m, 9m and 1p are not a run, because a run cannot cross from one suit to another.

## Variants

**Two melds with 14 tiles:** A newer version of the question asks for one pair plus two melds, but the hand still holds 14 tiles. One pair and two melds cover only 8 tiles, so you must ask what happens to the other 6. This bank reads it as "some 8 of the 14 tiles form one pair and two melds, and the other 6 tiles are ignored." The code generalizes this to any meld count.

## Follow-ups

**Special hands:** The interviewer may add special winning hands. Two common ones are seven pairs (seven different pairs, 14 tiles) and thirteen orphans (one of each terminal and honor tile, plus one duplicate of any of them). The same structure extends to them, because each special hand is one more check that runs before or after the standard check.

**Waiting tiles (natural extension):** Given 13 tiles, list every tile that would complete a winning hand. This follows from the winning check by trying each of the 34 tile types.

## Assumptions

**Assumptions:**

1. Tiles are integers from 0 to 33. Values 0 to 8 are ranks 1 to 9 of characters, 9 to 17 are dots, and 18 to 26 are bamboo.
2. Values 27 to 33 are the seven honor tiles (four winds and three dragons). Honors can form pairs and triplets, but they never form runs.
3. Flower and season tiles are not part of the input. If they appeared, they would be set aside before the check.
4. A legal hand holds at most four copies of any tile value. The code raises `ValueError` for more than four copies or for a value outside 0 to 33.
5. A hand with the wrong number of tiles is not a winning hand, and the check returns `False`.
6. Kongs (four of a kind declared as a meld) are out of scope. Four copies of a tile may still appear, split across groups, such as 111m plus a run that starts at 1m.
7. Runs never wrap around, so 8, 9 and 1 of a suit is not a run.
8. Seven pairs requires seven different tile values by default. A flag allows four copies of a tile to count as two pairs, because house rules differ.
9. For the two-meld variant, the 6 extra tiles are ignored and may be anything.
