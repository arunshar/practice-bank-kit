# m113: Logic puzzles about time: burning ropes and sleep hours

**Metadata:** kind ml-fundamentals | topic probability and statistics | roles SWE (rope puzzle), untagged (sleep puzzle) | round technical phone screen (rope puzzle), untagged (sleep puzzle) | level new grad (rope puzzle), untagged (sleep puzzle) | reported month Aug 2026 | mentions 2 | difficulty easy (bank rating)

**Source:** a reported Meta interview (Aug 2026). The rope report covers an interview held between April and June 2026, and the candidate did not pass.

## Problem

These are two separate spoken puzzles. Neither one needs code. Say your assumptions first, then give the answer and prove it.

**Puzzle A, burning ropes:** You are given two ropes and one lighter. Any rope that you light at a single end is gone after exactly 60 minutes. The burning speed changes along each rope in a way that you cannot see or predict, and the two ropes can have different patterns. Describe a procedure that marks a span of exactly 45 minutes.

**Puzzle B, sleep hours:** A person falls asleep at 8 in the evening. The alarm is set for 9 the next morning. State how many hours of sleep the person gets before the alarm sounds.

## Examples

**Puzzle A, a possible rope:** One half of a rope may burn in 5 minutes, and the other half then takes 55 minutes. The total is still 60 minutes.

| Puzzle | Input | Asked for |
|---|---|---|
| A | rope 1 = 60 min, rope 2 = 60 min, uneven rates | a procedure that marks 45 min |
| B | asleep 8:00 PM, alarm 9:00 AM the next day | hours of sleep |

## Constraints

- **Tools in puzzle A:** You have only the two ropes and the lighter. You have no watch, phone or other timer.
- **Forbidden in puzzle A:** You may not cut a rope, tie a rope or put a mark on it.
- **Allowed in puzzle A:** You may light any end of any rope at any time, and you may light both ends of one rope.
- **Burning in puzzle A:** Length tells you nothing about time. Half of the length does not mean half of the hour.
- **Times in puzzle B:** The report gives both times with AM or PM, and they fall on consecutive days.

## Variants

The reports show no separate variant with its own statement. They do contain one difference in framing.

- **Analog clock framing of puzzle B:** The trend guide titles the sleep puzzle as an analog clock puzzle, but the reported question never mentions the type of clock. An analog alarm dial with 12 hours cannot tell morning from evening, so the answer changes under that reading.

## Follow-ups

The reports show no follow-up questions. The items below are practice additions for this bank, and nobody reported them.

1. Prove that your procedure is exact for every uneven burning pattern.
2. Show that one rope is not enough to measure 45 minutes.
3. List every duration that two such ropes can measure from the start.
4. Measure 15 minutes with the same two ropes.
5. Find what three ropes add.
6. Find the error in the 45 minutes when the ropes are not exactly 60-minute ropes, or when you light an end late.
7. Answer puzzle B for a 12-hour analog alarm, and for a night when daylight saving time changes.

## Assumptions

- **Direction of burning:** We assume that each small piece of rope takes the same time to burn from either side. The report leaves this unsaid.
- **Independent flames:** We assume that two flames on one rope do not heat each other or speed each other up.
- **Lighting time:** We assume that lighting an end takes no time, and that you can light several ends at the same instant.
- **Start of the 45 minutes:** We count from the first lighting to the moment when the last rope burns out.
- **Clock in puzzle B:** We take the clock to know AM from PM, because the reported question gives both. We state the analog reading as a second answer.
- **Sleep in puzzle B:** We assume that the person sleeps without a break until the alarm, in one time zone, on a night with no clock change.
- **Incomplete rope solution:** The reported solution stops before its end. `answer.md` says which part was derived for this bank.
- **Missing parts:** The source gave no hints, and the sleep report has no header. We leave its role, round and level untagged.
- **Kind of question:** The bank files these puzzles under ml-fundamentals for convenience. They test logic and clear speech, and they contain no machine learning.
