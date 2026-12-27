# g113: Piano hand moves: group notes and assign fingers

**Metadata:** kind coding, topic two pointers and sliding window, roles SWE, level L4 in one report and not stated in the others, round onsite coding, difficulty medium, 45 minutes, frequency medium, reported May 2026 to Nov 2026 (last asked 7 Nov 2026), mentions 4.

**Source:** a reported Google interview question. The mention count of 4 is the number of related reports that the source lists. It is not a count of separate confirmed reports. They are dated May 2026, Jul 2026 (two) and Nov 2026.

## Problem

You get an integer array `notes`. Each number is the position of a piano key, positions start at 1, and the keys are played in the given order.

One hand placement covers a set of notes when the highest and the lowest of them differ by at most `k`. When the next note does not fit with the notes already played in this placement, the player lifts the hand and places it again.

Return how many times the hand must move. The first placement does not count as a move.

The function to write is `count_moves(notes, k) -> int`.

**Five-finger version:** Five fingers rest on five adjacent keys, so the span is fixed at 4. Return the number of moves and also a finger number for every note. The finger number is the note minus the lowest note of its group. Finger 0 is the thumb and finger 4 is the little finger.

## Examples

**Example 1 (reported, five fingers):** The notes 10, 9, 8, 7, 6, 5, 4, 3, 2, 1 give 1 move and the fingers 4, 3, 2, 1, 0, 4, 3, 2, 1, 0. The first group is 10 down to 6. Adding 5 would make the span 5, so 5 down to 1 is the second group.

**Example 2 (reported, and it contradicts the stated rule):** The input `notes = [1, 3, 5, 7, 9, 11]` with `k = 4` has the reported answer 2. The rule above gives 1, with the groups 1, 3, 5 and 7, 9, 11. The answer 2 is right only when `k` is the number of covered keys, because then the span is at most `k - 1 = 3` and the groups are 1, 3 and 5, 7 and 9, 11. The source points out the same conflict. The code keeps the stated rule and has a separate function for the other reading.

**Example 3 (reported, older):** `[1, 2, 3, 4, 5]` gives 0 and `[5, 9, 1]` gives 1. The source does not state the reach for these two. A span of 4 fits both.

**Example 4 (added for practice):** `[3, 5, 1]` with five fingers gives 0 moves and the fingers 2, 4, 0. The lowest note arrives last.

## Constraints

The source states no limits on the length of the array, on the positions or on `k`.

## Variants

1. **Finger assignment:** This is the five-finger version above.
2. **`k` counts covered keys:** The hand covers `k` adjacent keys, so the span is at most `k - 1`.
3. **Print the groups:** This version gives no explicit `k`. Return the number of moves, print the previous group each time a move happens, and print the last group at the end.
4. **Free sliding:** The source says to ask whether the covered range may slide without counting as a lift. It does not define that version. The assumptions define it.

## Follow-ups

The source names these three changes. Its answers were not available, so the exact rules below were written for this bank.

1. Notes may be non-integers, because black keys lie between white keys.
2. The player has separate left and right hands.
3. A move costs an amount proportional to the distance between the two hand positions.

## Assumptions

- **Meaning of `k`:** It is the largest allowed value of highest minus lowest. It must be a number of at least 0, and other values raise `ValueError`.
- **Placement:** The placement stays fixed until the hand lifts. The player knows the whole piece, so the hand is placed to fit all notes of its group.
- **Empty input:** The result is 0 moves, no fingers and no groups.
- **Repeated notes:** They stay in the same group and use the same finger.
- **Print version:** The span is 4 unless the caller gives another one.
- **Black keys:** A note may be an `int`, a `Fraction` or a `float`. A black key between keys 1 and 2 is 1.5. A note between two keys gets the finger of the key below, so the finger is the note minus the lowest note, rounded down.
- **Two hands:** Any hand may play any note, the hands may cross, and both first placements are free. If the input already names the hand of each note, solve each hand alone and add the results.
- **Distance:** A hand position is the low end of the covered range. It does not have to be a note that is played.
- **Free sliding:** A finger must stay on the last key during a slide, so both that key and the next one must fit under the hand.
