# b063: Three boxes with wrong labels, a spoken puzzle

**Metadata:** kind coding, topic backtracking and recursion, roles SWE (TikTok infrastructure), level experienced hire, round four (together with the project deep dive), reported Oct 2026, difficulty easy (our reading of the candidate's words, because the source has no difficulty tag), mentions 1.

**Source:** a reported ByteDance interview (Oct 2026). Only part of the source was available. It shows the puzzle but no worked answer. The candidate described it as elementary-school math, and commenters also called it a brain teaser. The report does not mention any code for it, so we treat it as a spoken question.

## Problem

There are three closed boxes, and each one holds two balls. One box holds two red balls, one holds two white balls, and one holds a red ball and a white ball.

Each box carries a label that names one of these three contents, and each label is used once. Someone mixed up the labels, and now every label is on the wrong box.

You may pick one box and take one ball out of it. You see the color of that ball and nothing else. Is this enough to know the contents of all three boxes? Explain how, or explain why not.

**Coding form (ours):** Answer the spoken question before you read this part, because the coding form gives away whether one draw is enough. Write `solve_boxes(labels, draw)`. The list `labels` gives the label on each box. The call `draw(i)` takes one ball from box `i` and returns its color. The function may call `draw` once, and it returns a tuple with the true contents of each box. We write red as `R` and white as `W`, so the three contents are `RR`, `WW` and `RW`.

## Examples

The source gives only the three labels, which are "two red", "two white" and "one white, one red". It gives no sample draw. The examples below are our own. Each one shows what the hidden truth is and what the function must return.

| From | Labels on boxes 0, 1, 2 | Hidden truth | Output |
|---|---|---|---|
| Ours | `RR`, `WW`, `RW` | `WW`, `RW`, `RR` | `("WW", "RW", "RR")` |
| Ours | `RR`, `WW`, `RW` | `RW`, `RR`, `WW` | `("RW", "RR", "WW")` |
| Ours | `RW`, `RR`, `WW` | `RR`, `WW`, `RW` | `("RR", "WW", "RW")` |

## Constraints

- There are exactly three boxes with two balls each.
- The three contents are all different, and so are the three labels.
- Every label is wrong.
- You may take one ball from one box.

## Variants

The source shows no variant. The four variants below are our own practice guesses, and none of them is a reported version.

1. **Which boxes work:** List every box from which one draw is sure to settle the puzzle. The function is `boxes_that_settle(labels)`.
   - Example: for `RR`, `WW`, `BB` the answer is `[0, 1, 2]`. Then solve it for the three labels of the puzzle.
2. **A forced box:** The interviewer picks the box for you. Find the chance that one draw settles the puzzle. The function is `chance_one_draw_settles(labels, box)`, and it returns a fraction.
   - Example: for `RB`, `RW`, `BW` the chance is 1/2 for every box. Then solve it for the three labels of the puzzle.
3. **Labels that say nothing:** The labels may be right or wrong, so they give no information. Find the fewest draws that settle the contents in the worst case. The function is `fewest_draws(assignments)`, where `assignments` lists every possible truth. The helper `possible_assignments(labels, every_label_wrong=False)` builds that list.
   - Example: for the three boxes of the puzzle the answer is 4.
4. **Other box sets:** Every label is wrong again, but the number of boxes, the number of balls per box and the colors can change. Find the fewest draws in the worst case with the same `fewest_draws` function.
   - Example: for `RR`, `WW`, `BB` the answer is 1. For `RB`, `RW`, `BW` it is 2. For `RRR`, `RRW`, `RWW`, `WWW` it is 6.

## Follow-ups

The source shows no follow-up. These are our own guesses at what an interviewer could ask next.

1. Can you do it with no draw at all?
2. Why does a draw from the box labeled "two red" fail?
3. What changes if you only know that at least one label is wrong?
4. Can exactly one label be wrong?
5. How would you check your answer with a program?

## Assumptions

- **Wrong labels:** Every label differs from the true contents of its box. The function trusts this promise, because one draw cannot test it in general.
- **Label use:** Each of the three labels appears once. The code raises `ValueError` for any other set of labels.
- **Order inside a label:** "One white, one red" and "one red, one white" mean the same thing. The code accepts `WR` and `RW`, and it returns the sorted form `RW`.
- **Letter case:** Only capital `R` and `W` are valid in the base puzzle. Any other label or drawn color raises `ValueError`. Labels must come in a list or a tuple.
- **What you see:** You see one ball. You cannot look into the box, weigh it or feel the second ball.
- **Settled:** A draw settles the puzzle when exactly one assignment of contents still fits. A lucky draw does not count as "enough", so a box must work for every color that can come out.
- **Several draws:** A drawn ball stays out of its box. You may choose the next box after you see each color.
- **Chance model:** In variant 2, the assignments that fit the labels are equally likely, and each ball in the box is equally likely to come out.
- **General sets:** All boxes hold the same number of balls, which is at least one, and their contents are all different. The functions that take `labels` raise `ValueError` otherwise.
- **Input to `fewest_draws`:** This function accepts any list of assignments that agree on the size of each box, so it also covers boxes of different sizes. It raises `ValueError` when the sizes disagree, when a box is not a string, or when the list is empty.
- **Nothing left to find:** If only one assignment fits from the start, the fewest number of draws is 0, and every box counts as settling the puzzle.
- **No valid assignment:** With a single box, its own contents are the only possible label, so that label cannot be wrong. `possible_assignments` then returns an empty list, and the other functions raise `ValueError`.
- **Box index:** A box index must be an integer from 0 to the number of boxes minus 1. Negative numbers and booleans raise `ValueError`.
