# c063: Fifteen probability questions in thirty minutes

**Kind:** ml-fundamentals | **Topic:** probability and statistics | **Roles:** MLE, RS, all (trading) | **Level:** not stated | **Round:** trading online assessment, 30 min | **Reported month:** Nov 2025 | **Mentions:** 1

**Source:** a reported Citadel interview (Nov 2025). The latest version of the source gives the format and 3 of the 15 real questions. The other 12 are not known.

## Problem

You sit a timed online assessment for a trading role. It has 15 questions on probability and expected value, and you have 30 minutes, which gives you about 2 minutes per question. The difficulty is reported as medium.

The answers are multiple choice or typed numbers, and you write no code. The platform is HackerRank or a similar one, and you work with pen and paper.

The report names three families of questions, and it says that the items are standard ones for quant interviews:

1. **Color-pair runs:** You reason about neighbors, pairs or streaks of matching colors.
2. **Differences of uniform pairs:** You reason about the gap between two uniform random variables.
3. **Balancing a population:** Every member of a group makes a two-way choice, and you reason about when or how often the two sides are equal.

The other questions cover expected value, conditional probability, simple combinatorics, and geometric probability on the unit square or cube.

The time limit rewards you for recognizing the pattern of a question quickly. A slow derivation from first principles uses up the time of the next question.

**Your task:** First answer the 3 reported questions in 6 minutes. Then answer the 15 practice questions in 30 minutes. Write a final number for each one, and keep one line of working.

## Examples

### Reported questions

These three come from one reported sitting. They are restated in the bank's words, and the data is unchanged.

**R1. Neighbors in a short deck:** You shuffle 6 red and 4 black cards uniformly and lay them in a row. How many neighboring pairs of the same color do you expect?

| Input | Value |
|---|---|
| red cards | 6 |
| black cards | 4 |

**R2. The less crowded place:** Each of 5 people picks one of two places, independently and with equal chances. What is the expected number of people at the place that gets fewer of them?

| Input | Value |
|---|---|
| people | 5 |
| places | 2 |

**R3. A gap inside a range:** X and Y are independent uniform real numbers between 0 and 100. What is the probability that they differ by at least 50 and at most 80?

| Input | Value |
|---|---|
| range of X and Y | 0 to 100 |
| allowed gap | 50 to 80 |

### Bank practice set

**The 15 items below are the bank's own practice set, and they are not reported questions.** They cover the three named families and the general expected-value topics around them. All answers are in `answer.md`.

**Color pairs and runs**

1. You shuffle a standard deck of 26 red and 26 black cards. What is the expected number of neighboring positions whose two cards have the same color?
2. You deal the same shuffled deck two cards at a time. A pair of reds goes to pile A, a pair of blacks goes to pile B, and a mixed pair is thrown away. What is the probability that A and B end with the same number of cards?
3. You flip a fair coin until you see two heads in a row. What is the expected number of flips?
4. You draw all the balls, one at a time, from an urn with 5 red and 3 blue balls. A run is a longest block of one color. What is the expected number of runs?

**Differences of uniforms**

5. X and Y are independent and uniform on (0, 1). What is P(|X - Y| > 1/2)?
6. For the same X and Y, what are E|X - Y| and E[(X - Y)^2]?
7. Two traders each reach a cafe at an independent uniform time between 12:00 and 13:00, and each waits 10 minutes. What is the probability that they meet?
8. For the same X and Y as in item 5, you are told that |X - Y| > 1/2. What is the expected value of the larger one?

**Balancing binary choices**

9. Ten people each pick left or right with a fair coin. What is the probability of a 5 to 5 split?
10. Every family has children until its first girl and then stops. Boys and girls are equally likely. What fraction of all children in a very large population are girls?
11. Four people choose A or B at the same time with fair coins. If the split is not 2 to 2, all four choose again. What is the expected number of rounds, including the last one?
12. People arrive one at a time, and each picks A or B with a fair coin. What is the probability that the two counts are equal for the first time right after the fourth person?

**General expected value**

13. You roll a fair die and may reroll once. You are paid the final face value. What is the game worth under the best strategy?
14. A bag holds 10 coins. Nine are fair and one has two heads. You pick one at random, flip it three times, and see three heads. What is the probability that you hold the two-headed coin?
15. You roll a fair die until every face has appeared. What is the expected number of rolls?

## Constraints

- The test has 15 questions and lasts 30 minutes.
- The average budget is 2 minutes per question.
- The answers are multiple choice or numeric, and there is no code.
- The topics are expected value, conditional probability, simple combinatorics and geometric probability.
- The source does not state the scoring rule or whether a calculator is allowed.

## Variants

The source shows no variants of this quiz. Two other reports mention probability questions without giving their text. One was a card-drawing question from a well-known quant interview book in a phone screen, and one closed an intern video interview. Neither is known to be part of this assessment.

The bank adds these variants for practice:

- **Uneven deck:** Repeat item 2 with r red and b black cards.
- **Biased coin:** Repeat item 3 when heads has probability p.
- **Unequal patience:** Repeat item 7 when one trader waits 10 minutes and the other waits 20.
- **Sequential families:** Repeat item 10 when every family stops as soon as its boys and girls are equal in number.
- **Switching sides:** Ten people all stand on side A. At each step one random person crosses over. How long does it take to reach 5 to 5?
- **Round table:** Repeat R1 when the 10 cards lie in a circle.
- **More people:** Repeat R2 with 6 people, so that a tie is possible.
- **Three numbers:** Repeat R3 with three numbers, and ask that the largest and smallest differ by at most 50.
- **Cube and triangle:** Three independent uniform numbers on (0, 1) are used as side lengths. How often do they form a triangle?
- **Needle on lines:** A needle of length L falls on parallel lines that are d apart, with L at most d. How often does it cross a line?
- **Without replacement:** You draw 3 of the 10 cards in R1. What is the chance of exactly 2 red cards?

## Follow-ups

The source shows no follow-ups, and an online assessment normally has none. The bank adds these for the interview that may come later, and `answer.md` answers each one:

1. What is the variance of the number of runs in a shuffled two-color deck?
2. Why does HH take longer than HT on average, when both have probability 1/4?
3. What is the expected longest run of heads in n flips, roughly?
4. What is the expected gap between the largest and smallest of n uniforms, and what is the smallest gap?
5. How fast does the chance of an exact split fall as the group grows?
6. Is the expected fraction of girls in one single family also 1/2?
7. A fair sequence of choices balances with probability 1. Why is the expected time still infinite?
8. How does the reroll game change when you have two rerolls?
9. What is the variance of the number of same-color neighbor pairs in R1?
10. What is a formula for the expected size of the smaller group with N people?
11. In R3, given that the gap is at least 50, how likely is it to be at most 80?
12. Where does the first black card of R1 appear on average?

## Assumptions

- **Real questions:** Only R1, R2 and R3 are reported. The other 12 are not given, so the bank uses its own practice set and labels it as such.
- **Neighbors in R1:** The cards lie in a row, so there are 9 neighboring positions. The first and last cards are not neighbors.
- **Fewer people in R2:** The count is the smaller of the two head counts. It can be 0, and a tie cannot happen with 5 people.
- **Endpoints in R3:** A gap of exactly 50 or 80 counts. This choice does not change a continuous probability.
- **Answer to R3:** The source gives the method and no number, so the bank computed the value in `answer.md`.
- **Meaning of color-pair runs:** The bank covers neighbors of the same color, pairs dealt from a deck, and streaks.
- **Meaning of uniform differences:** The bank assumes independent uniforms, and it rescales for other ranges.
- **Meaning of population balancing:** The phrase has several readings. The bank covers an even split, the smaller group, repeated rounds, family stopping rules, arrivals in sequence and people who switch sides.
- **Answer format:** For practice, write an exact fraction, plus a decimal to three digits when it is useful.
- **Scoring:** The bank assumes one point per correct answer and no penalty for a wrong one. Read the test instructions first, because a penalty changes the guessing rule.
- **Tools:** The bank assumes pen and paper with no calculator and no AI tool.
- **Order:** The source advises you to skip a hard question and return to it. If the real test locks each answer, use a firm limit of 2 minutes per question.
- **Level:** It is not stated.
