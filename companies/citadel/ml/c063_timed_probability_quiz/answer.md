# c063 answers: Fifteen probability questions in thirty minutes

The source gives the format, three reported questions (R1 to R3), hints for them, and preparation advice. The 15 practice items and their answers are the bank's own material. I checked the numbers with exact fractions or simulation.

## Reported questions

| Item | Answer | One line of working | Full treatment |
|---|---|---|---|
| R1 | 21/5 = 4.2 | 9 neighbor positions, each matching with probability 7/15 | Concept 1 |
| R2 | 25/16 = 1.5625 | 0(1/16) + 1(5/16) + 2(10/16) | Concept 17 |
| R3 | 0.21 | 0.5 squared minus 0.2 squared | Concept 18 |

## Plan for the 30 minutes

- **First pass, minutes 0 to 18:** Read each question and name its pattern within 15 seconds. Solve it if the pattern is clear, and otherwise mark it and move on.
- **Second pass, minutes 18 to 27:** Return to the marked items, starting with the one closest to a known pattern.
- **Last 3 minutes:** Check that every probability lies in [0, 1], and fill every blank if there is no penalty for wrong answers.
- **When there is a penalty:** Guess only if the expected score is positive. With four choices and a penalty of 1/3, a blind guess is worth zero. Ruling out one choice makes it positive.

| You see | You reach for |
|---|---|
| "Expected number of ..." | Indicators and linearity |
| "Expected time until ..." | First-step equations |
| Two uniforms | A picture of the unit square |
| "Equal", "balanced", "tied" | Central binomial coefficient or a random walk |
| "At least one" | The complement |
| "Given that ..." | Bayes, or a smaller region |
| "You may stop or continue" | Work backward from the last step |
| "Smaller group" or "larger group" | The binomial table, folded by symmetry |
| Three uniforms or a needle | A volume in the cube, or an integral over position and angle |

**How to practice:** The source advises these habits, restated here.

- **Pace:** Use 2 minutes in the test, and practice trees and symmetry arguments at 90 seconds each.
- **Indicators:** Drill them until the setup is automatic. Listing cases is the common slip.
- **Books:** Work through 50 Challenging Problems in Probability, Heard on the Street, and A Practical Guide to Quantitative Finance Interviews.
- **Geometry:** Review pair and triple differences, triangle inequality probabilities and Buffon-style integrals.

## Answer key for the practice set

| Item | Answer | One line of working |
|---|---|---|
| 1 | 25 | There are 51 neighbor pairs, and each matches with probability 25/51. |
| 2 | 1 | Mixed pairs remove equal numbers of reds and blacks. |
| 3 | 6 | Solve the first-step equations, or use 2 + 4. |
| 4 | 19/4 = 4.75 | 1 + 2(5)(3)/8 |
| 5 | 1/4 | Two corner triangles have legs of 1/2. |
| 6 | 1/3 and 1/6 | The second value is the variance of X - Y. |
| 7 | 11/36, about 0.306 | 1 - (5/6)^2 |
| 8 | 5/6 | It is the centroid of a corner triangle. |
| 9 | 63/256, about 0.246 | C(10,5)/2^10 |
| 10 | 1/2 | A stopping rule cannot change the odds of a birth. |
| 11 | 8/3 | One round succeeds with probability 6/16. |
| 12 | 1/8 | Two paths out of 16 tie first at step 4. |
| 13 | 4.25 | Reroll on 1, 2 or 3. |
| 14 | 8/17, about 0.471 | The odds are 1 times 8 to 9 times 1. |
| 15 | 14.7 | 6(1 + 1/2 + ... + 1/6) |

## Concept 1: Neighbors of the same color

**One-breath answer:** Put an indicator on each neighboring position, find the chance that one position matches, and multiply by the number of positions. Linearity holds even though the indicators depend on each other.

**Math:** For r red and b blue items with n = r + b,

$$
E[\text{same-color neighbors}] = (n-1)\,\frac{r(r-1)+b(b-1)}{n(n-1)} = \frac{r(r-1)+b(b-1)}{n}.
$$

For R1, one position matches with probability

$$
\frac{\binom62+\binom42}{\binom{10}2} = \frac{15+6}{45} = \frac7{15}, \qquad 9\cdot\frac7{15} = \frac{21}5 = 4.2.
$$

A full deck gives $(26\cdot 25 + 26\cdot 25)/52 = 25$. A new run starts at each color change, so

$$
E[\text{runs}] = 1 + \frac{2rb}{n}.
$$

This gives 27 runs for a deck and $1 + 30/8 = 4.75$ for 5 red and 3 blue balls.

**Intuition:** After any card, 25 of the other 51 cards share its color. The match rate is a little below one half, because the card you hold is no longer available.

**Next follow-up:** What is the variance of the number of runs? The answer is

$$
\operatorname{Var}(\text{runs}) = \frac{2rb(2rb-n)}{n^2(n-1)}.
$$

For R1 it is $48\cdot 38/900 = 152/75 \approx 2.03$, and the matching pairs have the same variance because they equal 10 minus the runs. In a circle, R1 has 10 positions and the mean is $14/3$. For a deck the variance is about 12.75, so the standard deviation is about 3.6 around a mean of 27. The same formula is behind the Wald–Wolfowitz runs test, which checks whether a sequence of up and down moves looks random.

## Concept 2: Dealing a deck in pairs

**One-breath answer:** Each mixed pair removes one red and one black, so the reds and blacks left for the two piles are equal in number. The piles tie with probability 1.

**Math:** Let m be the number of mixed pairs. Pile A holds $26 - m$ cards and pile B holds $26 - m$ cards. The expected number of pairs in A is

$$
26\cdot\frac{26}{52}\cdot\frac{25}{51} = \frac{325}{51} \approx 6.37.
$$

**Intuition:** The question sounds random, but a conservation law fixes the answer. Look for a quantity that never changes before you compute anything.

**Next follow-up:** What happens with r red and b black cards, where r + b is even? The difference in cards is always $r - b$, so the difference in pairs is $(r-b)/2$. A game that pays you when A is larger is therefore worth nothing for an even deck.

## Concept 3: Waiting for a streak

**One-breath answer:** Define the state as the length of the current streak, and write one equation per state. Two heads in a row take 6 flips on average.

**Math:** Let $E_0$ be the expected flips from no streak and $E_1$ from one head. Then $E_0 = 1 + \tfrac12 E_1 + \tfrac12 E_0$ and $E_1 = 1 + \tfrac12 E_0$. The solution is $E_0 = 6$ and $E_1 = 4$. For k heads in a row with heads probability p,

$$
E = \frac{1-p^k}{p^k(1-p)}, \qquad k=2:\ E = \frac{1+p}{p^2}, \qquad p=\tfrac12:\ E = 2^{k+1}-2.
$$

**Intuition:** A failure sends you back to the start, so each extra head roughly doubles the wait for a fair coin.

**Next follow-up:** Why does HT take only 4 flips? After the first H, a wrong flip gives another H, and you keep your progress. After a wrong flip in HH you lose everything. The pattern HH overlaps with itself, so its appearances cluster, and the average wait for the first one is longer. The overlap rule for a fair coin adds $2^j$ for every length j at which the start of the pattern equals its end. HH gives $2 + 4 = 6$, and HT gives 4.

**Second follow-up:** Which comes first, HH or TH? TH wins with probability 3/4, because HH can win only if the first two flips are both heads.

## Concept 4: Longest run

**One-breath answer:** Count the expected number of runs that reach length k, and find the k at which this count falls to about one. This rule gives $\log_2 n - 1$ for the heads in n fair flips. The true mean is slightly higher, at about $\log_2 n - 0.67$ for large n.

**Math:** A run of at least k heads starts at position 1 with probability $2^{-k}$. It starts at each of the next $n-k$ positions with probability $2^{-(k+1)}$, because a tail must come before it. So

$$
E[\text{runs of at least } k] = 2^{-k} + (n-k)\,2^{-(k+1)}.
$$

For n = 10 and k = 3 this is $1/8 + 7/16 = 9/16$.

**Intuition:** A streak of length k is rare at any one position, but there are n positions where it can start. The two effects cancel when $2^{k+1}$ is close to n.

**Next follow-up:** A trader wins 7 days in a row in a 250-day year. Is this evidence of skill? With fair odds, the expected number of winning runs of 7 or more days is $1/128 + 243/256 \approx 0.96$. Such a streak is normal luck, so it is weak evidence.

## Concept 5: Difference of two uniforms

**One-breath answer:** The absolute difference D has density $2(1-d)$ on (0, 1), its mean is 1/3, and $P(D > d) = (1-d)^2$.

**Math:** In the unit square, the event $|X-Y| > d$ is two right triangles with legs $1-d$. Their joint area is $(1-d)^2$. It follows that

$$
E[D] = \int_0^1 (1-d)^2\,dd = \frac13, \qquad E[D^2] = \operatorname{Var}(X-Y) = \frac{2}{12} = \frac16,
$$

$$
\operatorname{Var}(D) = \frac16 - \frac19 = \frac1{18}.
$$

The signed difference $X-Y$ has the triangle density $1-|t|$ on (-1, 1).

**Intuition:** Two random points cut a unit stick into three pieces with the same mean length. The middle piece is the difference, so its mean is 1/3.

**Next follow-up:** What changes on the range (a, b)? The mean scales by the length and becomes $(b-a)/3$. The variance scales by the square of the length and becomes $(b-a)^2/18$.

## Concept 6: Meeting problems

**One-breath answer:** Scale the hour to 1, draw the square, and subtract the two corner triangles. For equal waits w, the chance to meet is $1-(1-w)^2$.

**Math:** With w = 1/6 the answer is $1 - 25/36 = 11/36$. For waits a and b,

$$
P(\text{meet}) = 1 - \frac{(1-a)^2 + (1-b)^2}{2}.
$$

**Intuition:** The meeting region is a band around the diagonal. For a small wait, the band has area close to 2w, and the exact answer $2w - w^2$ is slightly smaller.

**Next follow-up:** One trader waits 10 minutes and the other waits 20. What is the chance? It is $1 - (25/36 + 16/36)/2 = 31/72 \approx 0.431$.

## Concept 7: Conditioning on the difference

**One-breath answer:** A condition on two uniforms leaves a smaller region with uniform density. An expected coordinate is then the centroid of that region.

**Math:** Take the triangle where Y is larger and $Y - X > 1/2$. Its corners are (0, 1/2), (0, 1) and (1/2, 1). The centroid has y value

$$
\frac{1/2 + 1 + 1}{3} = \frac56.
$$

By symmetry, the other triangle gives the same answer for the larger value.

**Intuition:** A large gap forces the larger value to be high. Without the condition its mean is 2/3, and the condition raises it to 5/6.

**Next follow-up:** Given D = d exactly, where is the smaller value? It is uniform on $(0, 1-d)$, so the mean of the larger value is $(1-d)/2 + d = (1+d)/2$. The mean of D given D > 1/2 is 2/3, and $(1 + 2/3)/2 = 5/6$ confirms the result.

## Concept 8: Order statistics and gaps

**One-breath answer:** Sort n uniforms on (0, 1). They leave $n+1$ gaps, and each gap has mean $1/(n+1)$.

**Math:** The k-th smallest value has mean $k/(n+1)$, so

$$
E[\max - \min] = \frac{n-1}{n+1}.
$$

The smallest of the $n-1$ inner gaps satisfies $P(\text{gap} > d) = (1-(n-1)d)^n$, and integrating gives

$$
E[\text{smallest gap}] = \frac{1}{(n-1)(n+1)} = \frac{1}{n^2-1}.
$$

**Intuition:** All the gaps are exchangeable. To see this, place n + 1 points on a circle and cut the circle at one of them.

**Next follow-up:** Do both formulas agree with concept 5? For n = 2 there is only one inner gap. Both give 1/3, as they should. For n = 4 the range has mean 3/5 and the smallest gap has mean 1/15.

## Concept 9: An even split in one round

**One-breath answer:** For 2n fair choices, the chance of a perfect split is the central binomial coefficient over $2^{2n}$. It is close to $1/\sqrt{\pi n}$.

**Math:**

$$
P(\text{tie}) = \binom{2n}{n}\frac{1}{4^n} \approx \frac{1}{\sqrt{\pi n}}.
$$

For ten people this is $252/1024 = 63/256 \approx 0.246$, and the approximation gives 0.252. If each person picks A with probability p, the answer becomes $\binom{2n}{n}(p(1-p))^n$.

**Intuition:** The split has a standard deviation of $\sqrt{2n}/2$, so the probability spreads over about $\sqrt{n}$ values. The exact center is the most likely single result, but it becomes less likely as the group grows.

**Next follow-up:** How large is the typical imbalance? The expected absolute difference between the two sides is $2n\binom{2n}{n}/4^n \approx \sqrt{4n/\pi}$. For ten people it is about 2.46. The imbalance grows like the square root of the group size, and the imbalance as a fraction shrinks to zero.

## Concept 10: Repeat the round until it balances

**One-breath answer:** Each round is a fresh trial with the same success chance, so the number of rounds is geometric with mean 1/p.

**Math:** For four people $p = \binom{4}{2}/16 = 3/8$, so the mean is $8/3$ rounds. The variance is $(1-p)/p^2 = 40/9$. For 2n people,

$$
E[\text{rounds}] = \frac{4^n}{\binom{2n}{n}} \approx \sqrt{\pi n}.
$$

**Intuition:** Failed rounds teach you nothing, because everybody chooses again. The expected remaining time is always the same.

**Next follow-up:** How many rounds do 100 people need? The approximation gives $\sqrt{50\pi} \approx 12.5$, and the exact value is about 12.56. This is much smaller than most people guess.

## Concept 11: Families with a stopping rule

**One-breath answer:** Half of all children are girls. Every birth is a fair coin, and a rule about when to stop cannot change the odds of any birth.

**Math:** Each family has exactly one girl. The expected number of boys is $\sum_{k\ge1} 2^{-k} = 1$. In a very large population the fraction of girls tends to $1/(1+1) = 1/2$.

**Intuition:** Read all the births in the country as one long sequence of fair coins. The families only decide where to place the dividers.

**Next follow-up:** Is the expected fraction of girls inside one family also 1/2? No, because a mean of ratios differs from a ratio of means. A family has k children with probability $2^{-k}$, and its fraction of girls is 1/k, so

$$
E\!\left[\frac{\text{girls}}{\text{children}}\right] = \sum_{k\ge1}\frac{1}{k\,2^k} = \ln 2 \approx 0.693.
$$

For n families pooled together, the expected fraction is about $1/2 + 1/(4n)$. It is about 0.525 for ten families, and it approaches 1/2 as n grows.

**Second follow-up:** What if a family stops once it has both a boy and a girl? The first child sets one sex, and the wait for the other has mean 2. The expected size is 3.

## Concept 12: Choices that arrive one at a time

**One-breath answer:** The difference between the two counts is a simple random walk. It returns to zero with probability 1, but the expected time to the first tie is infinite.

**Math:** The first tie happens after exactly 2n people with probability

$$
f_{2n} = \frac{1}{2n-1}\binom{2n}{n}\frac{1}{4^n}, \qquad f_2 = \frac12,\quad f_4 = \frac18.
$$

The chance of no tie through step 2n is

$$
P(T > 2n) = \binom{2n}{n}\frac{1}{4^n} \approx \frac{1}{\sqrt{\pi n}}.
$$

This goes to zero, so a tie is certain in the end. The sum of these tails diverges, so $E[T] = \infty$.

**Intuition:** Most walks tie quickly. A few drift far away and take an extremely long time, and those few dominate the mean.

**Next follow-up:** What changes when each person picks A with probability $p \ne 1/2$? The walk drifts, and it ever ties with probability $1 - |2p-1| = 2\min(p, 1-p)$. For p = 0.6 the chance is 0.8.

**Second follow-up:** What does this say about families that stop when boys equal girls? Such a family would stop with probability 1, but its expected size would be infinite. Every family that has stopped has equal numbers, so the fraction of girls among the children of completed families is exactly 1/2. Any real limit on family size makes the mean finite. With a limit of four children, half the families stop at two and the rest reach four, so the mean is 3.

## Concept 13: People who switch sides

**One-breath answer:** When a random person switches at each step, the larger side loses people more often. The group is pulled toward balance, and the time to reach it is short.

**Math:** Let k people out of N be on side A. The next step goes to $k-1$ with probability $k/N$ and to $k+1$ with probability $1-k/N$. Let $d_k$ be the expected time to go from k to $k-1$. Then

$$
d_k = \frac{N}{k}\left(1 + \frac{N-k}{N}\,d_{k+1}\right), \qquad d_N = 1.
$$

For N = 4, the time from all on A to 2 and 2 is $d_4 + d_3 = 1 + 5/3 = 8/3$. For N = 10, the time to reach 5 and 5 is $563/63 \approx 8.94$ steps.

**Intuition:** This is the Ehrenfest urn model. Its long-run distribution is Binomial(N, 1/2), so it spends most of its time near the middle.

**Next follow-up:** How often is a group of ten exactly balanced in the long run? It is balanced a fraction 63/256 of the time. The mean time between visits to 5 and 5 is therefore $256/63 \approx 4.06$ steps. Switching has a pull toward the center, and independent arrivals in concept 12 have none. This is why one mean is finite and the other is infinite.

## Concept 14: Stop or continue

**One-breath answer:** Work backward. Keep the current value when it beats the value of continuing.

**Math:** One last roll is worth 3.5, so you keep 4, 5 or 6 and reroll the rest. The value is

$$
\tfrac12\cdot 5 + \tfrac12\cdot 3.5 = 4.25.
$$

**Intuition:** The right to reroll is an option. It adds 0.75 to the plain value of 3.5, and you use it only when the current roll is poor.

**Next follow-up:** What is the game worth with two rerolls? Continuing is now worth 4.25, so you keep only 5 or 6. The value is $\tfrac13\cdot 5.5 + \tfrac23\cdot 4.25 = 14/3 \approx 4.67$.

## Concept 15: Bayes with odds

**One-breath answer:** Multiply the prior odds by the likelihood ratio, and turn the odds into a probability at the end.

**Math:** The prior odds are 1 to 9 for the two-headed coin. Three heads are 8 times more likely with it, so the posterior odds are 8 to 9, and

$$
P(\text{two-headed} \mid HHH) = \frac{8}{17} \approx 0.471.
$$

**Intuition:** Every extra head doubles the odds. The prior was weak, so three heads are not yet enough to pass one half, and four heads are.

**Next follow-up:** What is the chance that the next flip is also a head? It is $\frac{8}{17}\cdot 1 + \frac{9}{17}\cdot\frac12 = \frac{25}{34} \approx 0.735$.

## Concept 16: Collecting every type

**One-breath answer:** Split the wait into stages, one for each new type. Each stage is geometric, and the means add.

**Math:** With n types and i already seen, the next new type takes $n/(n-i)$ draws on average. So

$$
E[T] = n\sum_{k=1}^{n}\frac1k \approx n\ln n + 0.577n, \qquad n=6:\ E[T] = 14.7.
$$

**Intuition:** The last few types cause most of the wait. For a die, the final face alone takes 6 rolls on average.

**Next follow-up:** How many different faces do you expect after 6 rolls? Use an indicator for each face, which gives $6(1-(5/6)^6) \approx 3.99$.

## Concept 17: The smaller of two groups

**One-breath answer:** Let K be the binomial count at one place. Average min(K, N-K), and use symmetry so that you list only half of the cases. For 5 people the answer is 25/16.

**Math:** The splits 0 and 5, 1 and 4, and 2 and 3 have probabilities 1/16, 5/16 and 10/16. So

$$
E[\min] = 0\cdot\tfrac1{16} + 1\cdot\tfrac5{16} + 2\cdot\tfrac{10}{16} = \frac{25}{16}.
$$

For any N,

$$
E[\min] = \frac N2 - E\left|K-\frac N2\right| = \frac N2 - \frac{N}{2^N}\binom{N-1}{\lfloor (N-1)/2\rfloor}.
$$

**Intuition:** The smaller group is half the crowd minus half the imbalance. The two head counts always add to N, so the larger group has mean $5 - 25/16 = 55/16$.

**Next follow-up:** What is the answer for 6 people? The splits 0, 1, 2 and 3 have probabilities 2/64, 12/64, 30/64 and 20/64. The mean of the smaller group is $132/64 = 33/16$.

## Concept 18: A difference inside a band

**One-breath answer:** Scale the range to 1. Subtract the chance of a gap above the upper limit from the chance of a gap above the lower limit. The answer to R3 is 0.21.

**Math:** With $D = |X-Y|/100$ and $P(D \ge d) = (1-d)^2$,

$$
P(0.5 \le D \le 0.8) = 0.5^2 - 0.2^2 = 0.25 - 0.04 = 0.21.
$$

**Intuition:** The region is two strips parallel to the diagonal of the square. Each pair of corner triangles is easy to measure, so the strips are a difference of two areas.

**Next follow-up:** Given that the gap is at least 50, how likely is it to be at most 80? The answer is $0.21/0.25 = 0.84$.

## Concept 19: Three uniforms in the cube

**One-breath answer:** Three uniforms are one uniform point in the unit cube, so a probability is a volume. Sort the values, or look for the one that can break the condition.

**Math:** The range R of three uniforms satisfies

$$
P(R \le d) = 3d^2 - 2d^3, \qquad P(R \le \tfrac12) = \tfrac12.
$$

Three lengths fail to form a triangle when one exceeds the sum of the other two. Each such event has volume 1/6, and only one can happen at a time, so

$$
P(\text{triangle}) = 1 - 3\cdot\frac16 = \frac12.
$$

**Intuition:** The bad region is three corner pyramids of the cube. A stick broken at two random points is a different model, and it forms a triangle with probability 1/4.

**Next follow-up:** How likely is it that every pair differs by at least 0.2? Removing the required gaps leaves a smaller cube of side $1 - 2(0.2)$, so the answer is $0.6^3 = 0.216$.

## Concept 20: Buffon's needle

**One-breath answer:** Use the distance from the needle's center to the nearest line and the needle's angle. Both are uniform, and the crossing chance is 2L/(πd) when L is at most d.

**Math:** The distance x is uniform on $(0, d/2)$, and the angle $\theta$ to the lines is uniform on $(0, \pi/2)$. A crossing needs $x \le (L/2)\sin\theta$, so

$$
P = \frac{4}{\pi d}\int_0^{\pi/2}\frac L2\sin\theta\,d\theta = \frac{2L}{\pi d}.
$$

**Intuition:** The expected number of crossings is proportional to length. Each small piece of the needle adds the same amount.

**Next follow-up:** What if the needle is longer than the spacing? The expected number of crossings is still $2L/(\pi d)$ by linearity. It no longer equals the probability, because the needle can cross more than one line.

## Concept 21: Symmetry of positions

**One-breath answer:** In a uniform shuffle, the special cards cut the other cards into gaps with equal mean length. This gives the mean position of the first special card with no sum.

**Math:** With k black cards among n cards, the $n-k$ red cards fall into $k+1$ gaps, so

$$
E[\text{position of first black}] = 1 + \frac{n-k}{k+1} = \frac{n+1}{k+1}.
$$

For R1 this is $11/5 = 2.2$.

**Intuition:** No gap is special, because relabeling the gaps does not change the chance of any shuffle.

**Next follow-up:** Where is the last black card on average? By the mirror image it is $11 - 2.2 = 8.8$.

## Concept 22: Counting draws without replacement

**One-breath answer:** Count the favorable hands and divide by all hands. For means, use one indicator per draw.

**Math:** Drawing 3 cards from the 6 red and 4 black cards,

$$
P(\text{exactly 2 red}) = \frac{\binom62\binom41}{\binom{10}3} = \frac{60}{120} = \frac12, \qquad E[\text{red}] = 3\cdot\frac6{10} = 1.8.
$$

**Intuition:** Order does not matter for a hand, so count sets on both the top and the bottom.

**Next follow-up:** Given at least one red card, how likely are all three to be red? There are $\binom63 = 20$ all-red hands and $120 - \binom43 = 116$ hands with a red card. The answer is $20/116 = 5/29$.

## Rapid fire

1. **Two cards from a deck are both aces:** The chance is 1/221.
2. **Cards drawn until the first ace appears:** The mean is 53/5 = 10.6. The four aces leave five equal gaps among the other 48 cards.
3. **Two socks drawn from 4 black and 4 white:** They match with probability 3/7.
4. **Red cards next to red cards in a shuffled deck:** The expected number of such neighbor pairs is 12.5.
5. **The last ball drawn from r red and b blue is red:** The chance is r/(r+b), the same as for the first ball.
6. **THH against HHH with a fair coin:** THH comes first with probability 7/8.
7. **Rolls until two sixes in a row:** The mean is 42.
8. **Larger of two uniforms:** The mean is 2/3, and the smaller one has mean 1/3.
9. **Sum of two uniforms is below 1/2:** The chance is 1/8.
10. **Ratio X/Y of two uniforms is below 1/2:** The chance is 1/4.
11. **Two random cuts of a stick form a triangle:** The chance is 1/4.
12. **Uniforms added until the sum passes 1:** The expected count is e, about 2.718.
13. **Absolute difference of two standard normals:** The mean is $2/\sqrt{\pi} \approx 1.128$.
14. **Absolute difference of two dice:** The mean is 35/18, about 1.94.
15. **Larger of two dice:** The mean is 161/36, about 4.47.
16. **Exactly 50 heads in 100 fair flips:** The chance is about 0.080.
17. **Even number of heads in n flips with bias p:** The chance is $(1+(1-2p)^n)/2$, which is 1/2 for a fair coin.
18. **Letters that land in the right envelope at random:** The expected number is 1 for any n.
19. **At least one six in four rolls:** The chance is 671/1296, about 0.518.
20. **Fair gambler with 3 dollars who stops at 0 or 10:** He reaches 10 with probability 3/10, after an expected 3 times 7 = 21 bets for either end.
21. **Three random points on a circle lie in one half:** The chance is 3/4.
22. **A family of two has at least one boy:** Both are boys with probability 1/3.
23. **Smallest group with a shared birthday more likely than not:** It is 23 people, with a chance of about 0.507.
24. **Three people choose A or B with fair coins:** The split is 2 to 1 with probability 3/4.
25. **Larger group among 5 people:** Its mean size is 55/16.
26. **Gap of two uniforms on 0 to 100 above 80:** The chance is 0.04.
27. **Same-color neighbors with 6 red and 4 black cards:** The mean is 4.2, and the mean number of runs is 5.8.
28. **Sum of three uniforms is below 1:** The chance is 1/6.

## Common mistakes

- **Dependence and linearity:** Expected values add even when the events depend on each other. Variances need the covariance terms.
- **Replacement:** Read whether the draws are with or without replacement. The answer to item 1 would be 25.5 with replacement.
- **Off by one:** Check whether the count includes the last, successful trial. Item 11 includes it.
- **Certain does not mean fast:** An event can have probability 1 and still have an infinite mean time.
- **Ratios:** The mean of a ratio usually differs from the ratio of the means.
- **Size check:** A wait for an event of probability p in independent trials has mean 1/p. Use this as a quick size check.
