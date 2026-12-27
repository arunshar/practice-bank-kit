# m113: answer bank

## Answers to say first

**Puzzle A:** Light rope A at both ends and rope B at one end at the same moment. Rope A is gone after 30 minutes. At that instant, light the other end of rope B. Rope B is gone 15 minutes later, so the total is 45 minutes.

**Puzzle B:** The answer is 13 hours, because 8 PM to midnight is 4 hours and midnight to 9 AM is 9 hours. If the alarm is a 12-hour analog dial, it rings at 9 PM, and the person sleeps 1 hour.

| Time | Rope A | Rope B |
|---|---|---|
| 0 min | light both ends | light one end |
| 30 min | burns out | has 30 min of one-flame burning left, so light the other end |
| 45 min | gone | burns out |

**What the source gives:** The reported solution stops at the step that lights the other end of rope B. The last 15 minutes and the total of 45 are derived here.

## Concept 1: a rope lit at both ends

**One-breath answer:** Two flames together must use up 60 minutes of burning, and they work at the same time, so the rope lasts 30 minutes whatever its rate pattern is.

**Math:** Let the rope be the interval $[0, L]$. Let $c(x) \ge 0$ be the burn time per unit length at position $x$, so

$$
\int_0^L c(x)\,dx = 60.
$$

Suppose that the flames meet at position $m$ after $t$ minutes. The left flame burned $[0,m]$ and the right flame burned $[m,L]$, and each one needed the same time $t$. This gives

$$
t = \int_0^m c(x)\,dx = \int_m^L c(x)\,dx, \qquad 2t = 60, \qquad t = 30.
$$

**Intuition:** Measure the rope in minutes and ignore its length. Every rope is then a line that is 60 minutes long, and two flames eat it from both sides at one minute per minute. The flames often meet far from the middle of the real rope, and this does not matter.

**Check on the 5 and 55 rope:** The left flame finishes the fast half at 5 minutes. The right flame has then burned 5 of its 55 minutes, so 50 minutes of rope remain. Two flames finish that in 25 minutes, and $5 + 25 = 30$.

**Next follow-up:** Which hidden assumption does the proof use?

**Answer:** It uses the same $c(x)$ for both flames. If a piece burns faster from right to left, the two integrals describe different functions and the 30 minutes can fail. The proof also needs the flames not to affect each other.

## Concept 2: staged lighting

**One-breath answer:** The end of one rope is the only clock you have, so you use it to decide when to light the second end of the other rope.

**Math:** Rope B has burned from one end for 30 minutes, so it has $60 - 30 = 30$ minutes of one-flame burning left. The second flame halves that time:

$$
30 + \frac{60 - 30}{2} = 45.
$$

**Intuition:** Adding a second flame halves the time that is left. The first halving turns 60 into 30, and the second turns the remaining 30 into 15.

**Next follow-up:** How do you measure 15 minutes with the same two ropes?

**Answer:** Run the same procedure and start the count when rope A burns out. The span from that moment to the end of rope B is 15 minutes. It needs 30 minutes of setup.

## Concept 3: uneven rates and the common wrong answers

**One-breath answer:** Length carries no information about time, so any plan that uses the middle, a quarter or three quarters of a rope is wrong.

**Math:** The time to burn the first half of the length is

$$
\int_0^{L/2} c(x)\,dx,
$$

and this can be any value from 0 to 60. In the reported example it is 5 or 55.

**Intuition:** You can observe a rope reliably at only one event, which is the moment when it is completely gone.

**Next follow-up:** Can you fold the rope to find the middle and light it there?

**Answer:** The rules allow lighting only at the ends. The middle of the length is also not the middle of the time. The two pieces would finish at different moments, and neither moment is known in advance.

## Concept 4: what the ropes can and cannot measure

**One-breath answer:** One rope gives 30 or 60 minutes, and two ropes give 30, 45, 60, 90 or 120 minutes from the start.

**Math:** You learn the time only when a rope burns out, so every useful lighting happens at the start or at a burnout. With one rope, no burnout comes before the end, so both lightings must happen at the start. The only results are $60$ and $60/2 = 30$, so 45 is impossible. With two ropes, the cases are:

| First step | Second step, at the first burnout | Total |
|---|---|---|
| A at both ends, B at one end | light the other end of B | $30 + 15 = 45$ |
| A at both ends, B at one end | do nothing | $60$ |
| A at both ends, B unlit | light both ends of B | $30 + 30 = 60$ |
| A at both ends, B unlit | light one end of B | $30 + 60 = 90$ |
| A at one end, B unlit | light both ends of B | $60 + 30 = 90$ |
| A at one end, B unlit | light one end of B | $60 + 60 = 120$ |

If you light both ropes at once in the same way, they burn out together and give only 30 or 60.

**Intuition:** Each burnout is one tick of your clock. Two ropes give at most two ticks, so the list of reachable times is short.

**Next follow-up:** What does a third rope add?

**Answer:** Light rope C at one end at the start, and light its other end at 45 minutes. It then has 15 minutes left, which becomes 7.5, so it ends at 52.5 minutes. Repeating the pattern with $n$ ropes gives

$$
T_n = 60\left(1 - 2^{-n}\right).
$$

This gives 30, 45, 52.5 and so on, and it approaches 60. Times that ropes can measure this way are studied as fusible numbers.

## Concept 5: error in the measurement

**One-breath answer:** If the ropes really last $a$ and $b$ minutes, the procedure measures $a/4 + b/2$, so errors in rope B count twice as much as errors in rope A.

**Math:** Rope A ends at $a/2$. Rope B then has $b - a/2$ left, which is halved:

$$
T = \frac{a}{2} + \frac{1}{2}\left(b - \frac{a}{2}\right) = \frac{a}{4} + \frac{b}{2}.
$$

This holds when $b > a/2$. If the two errors are independent with standard deviation $\sigma$, then

$$
\sigma_T = \sigma\sqrt{\tfrac{1}{16} + \tfrac{1}{4}} = \frac{\sqrt{5}}{4}\,\sigma \approx 0.56\,\sigma.
$$

**Intuition:** Rope A acts twice, and its two effects partly cancel. A longer rope A delays the second lighting, but it also leaves less of rope B to burn.

**Next follow-up:** What happens if you light the last end $d$ minutes late?

**Answer:** The total becomes $45 + d/2$ for a delay of at most 30 minutes. Rope B keeps burning from its first end during the delay, so only half of the delay appears in the result.

## Concept 6: elapsed time across midnight

**One-breath answer:** Split the interval at midnight or subtract modulo 24, and both methods give 13 hours.

**Math:** On a 24-hour clock, 8 PM is 20 and 9 AM is 9:

$$
(24 - 20) + 9 = 13, \qquad (9 - 20) \bmod 24 = 13.
$$

**Intuition:** 8 PM to 8 AM is a half day of 12 hours, and one more hour reaches 9 AM. This is a fast check on the answer.

**Next follow-up:** What changes on a night when daylight saving time starts or ends?

**Answer:** The person sleeps 12 hours when the clock jumps forward by one hour, and 14 hours when it goes back by one hour. Code should convert both times to UTC before it subtracts them. In Python, two aware datetimes that share the same `tzinfo` object subtract as wall-clock times, so the plain difference is still 13.

## Concept 7: the 12-hour analog dial

**One-breath answer:** A 12-hour dial shows 9 PM and 9 AM as the same position, so a simple analog alarm set at 8 PM for 9 rings after 1 hour.

**Math:** The dial works modulo 12, and

$$
(9 - 8) \bmod 12 = 1, \qquad 13 \equiv 1 \pmod{12}.
$$

**Intuition:** The dial drops the AM or PM information. The two answers, 1 and 13, differ by exactly one turn of the hour hand.

**Next follow-up:** Which answer do you give?

**Answer:** Give 13 for the question as reported, because it states AM and PM. Then add one sentence about the dial: "If this is a mechanical alarm with a 12-hour dial, it rings at 9 PM and the person gets 1 hour of sleep." The analog reading comes only from the title in the trend guide.

## Concept 8: how to speak through a brain teaser

**One-breath answer:** State the rule that matters, give the procedure with times, prove the surprising step, and then name the assumptions.

**Math:** The whole rope argument fits in one line, which is easy to say aloud:

$$
\frac{60}{2} + \frac{60 - 30}{2} = 45.
$$

**Intuition:** An easy puzzle leaves the interviewer little to grade except your reasoning. A correct answer without a proof can sound memorized.

**Next follow-up:** What do you do if you are stuck?

**Answer:** List what you can observe, which is only the moment when a rope burns out. Then list the times that you can already make, which are 30 and 60. Then ask what is left on the second rope at 30 minutes. If you know the puzzle already, say so, and offer the proof.

## Rapid-fire questions

1. **How long does one rope last when it is lit at both ends?** It lasts 30 minutes.
2. **Do the two flames meet in the middle of the rope?** They usually do not. They meet at the point that splits the burn time in half.
3. **How many ends do you light at the start?** You light three ends, two on rope A and one on rope B.
4. **What is the signal to light the fourth end?** The signal is the moment when rope A is completely gone.
5. **How much of rope B is left at 30 minutes?** It has 30 minutes of one-flame burning left, and its remaining length is unknown.
6. **Why does rope B need only 15 more minutes?** Two flames share the 30 minutes that are left.
7. **Do the ropes need the same burn pattern?** They do not. Only the total of 60 minutes matters.
8. **Can one rope measure 45 minutes?** It cannot, because it gives only 30 or 60 under these rules.
9. **Can two ropes measure 90 minutes?** They can. Burn one rope from one end, and then burn the other from both ends.
10. **What is the longest time two ropes can measure?** They can measure 120 minutes when you burn them one after the other.
11. **Can two ropes measure 15 minutes from the first lighting?** They cannot, because the first burnout never comes before 30 minutes. The 15 minutes exist only between the two burnouts.
12. **What do three ropes give when you extend the same pattern?** They give 52.5 minutes.
13. **What does the procedure measure if both ropes last 40 minutes?** It measures $40/4 + 40/2 = 30$ minutes, which is three quarters of 40.
14. **What is the effect of lighting the last end 2 minutes late?** The total is 46 minutes, because half of the delay remains.
15. **How many hours pass from 8 PM to 9 AM?** Thirteen hours pass.
16. **How many minutes is that?** It is 780 minutes.
17. **When does a 12-hour analog alarm ring if you set it at 8 PM for 9?** It rings at 9 PM, after 1 hour.
18. **What is the general formula for elapsed hours under one day?** It is $(\text{end} - \text{start}) \bmod 24$ on a 24-hour clock.
19. **What does that formula return when both times are equal?** It returns 0, so you must ask whether a full day was meant.
20. **How often do the hour and minute hands overlap?** They overlap every $720/11 \approx 65.45$ minutes.

## Mistakes to avoid

- Do not say that half of a rope takes half an hour, because the statement rules this out.
- Do not wait for rope A to finish before you light rope B. That order gives 60, 90 or 120 minutes, and it never gives 45.
- Do not stop at the procedure. Prove the 30 minutes for an uneven rope, because this is the step that an interviewer can question.
- Do not search so long for a trick in the sleep puzzle that you delay the answer. Say 13, and then mention the dial.
