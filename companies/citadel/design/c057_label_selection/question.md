# c057: Choose 200 useful items to label out of 1 million

**Metadata:** kind ml-system-design | topic ML system design | roles SWE (EQR team) | level experienced hire, Master's tag | round technical phone screen, coding half | reported Sep 2026 | mentions 1

**Source:** a reported Citadel interview (Sep 2026)

## Problem

A team holds a very large set of raw items, and none of them has a label. People must add the labels, so only a small part of the set can be labeled. The interviewer first says that there are millions of items. When you ask for numbers, the task becomes 200 items out of 1 million.

Decide which 200 items are the useful ones to send for labeling, and explain how your method finds them. The interviewer gives the problem by voice, writes nothing down, and leaves the word "useful" undefined.

## Examples

| Input | Output |
|---|---|
| 1,000,000 unlabeled items | 200 items to label |

The report gives no sample items, no schema and no expected selection.

## Constraints

- The pool has 1,000,000 items.
- The labeling budget is 200 items.
- The selection function is called only once.
- The report states no limit on time, memory or cost, and it does not say what an item is.

## Variants

The report shows no variants. The five below are practice variants written for this bank.

1. **Scalar items:** Each item is a single number, such as a trade size.
2. **Existing model:** A weak model already scores every item, and the labels should improve it.
3. **Evaluation only:** The 200 labels must estimate the accuracy of a finished model.
4. **Two rounds:** The function may run twice, with 100 labels in each round.
5. **Given score:** The interviewer supplies a usefulness score for each item, and you return the 200 highest.

## Follow-ups

The report records no formal follow-up questions. It does record how the interviewer answered the candidate, and a drill can replay these replies.

1. The candidate asked what makes an item useful, and the interviewer did not answer.
2. The candidate asked how to sample, and the interviewer did not answer that either.
3. The candidate offered random sampling. The interviewer accepted it but said that it was not optimal.
4. The candidate then listed least recently used, most frequently used, the average, the median, p75 and p99. The interviewer replied that the function runs only once.
5. The candidate asked whether to assume an object and invent features for it. The interviewer said that he did not know what features were.

These likely follow-ups were written for this bank.

6. Why not take the 200 items that the current model is least sure about?
7. How would you prove that your 200 items beat 200 random ones?
8. What changes if one item in 10,000 is the kind you care about?
9. What do you do if the items are opaque and you can only see their ids?
10. How does the design change for 100 million items?

## Assumptions

The expected answer is unknown. Each choice below resolves one open point, and you should say it aloud in the interview.

- **Meaning of useful:** A set of 200 is useful if a model trained on its labels makes fewer errors on the full pool. The value belongs to the set, because two copies of one item teach little more than one.
- **Item type:** Each item is a short news text about a listed company. The label is its likely effect on the price: negative, neutral or positive.
- **Features:** A frozen encoder turns each text into a list of numbers. Similar texts get nearby lists.
- **Existing model:** No trained model and no labels exist at the start.
- **Called once:** The function returns all 200 ids together. It sees no labels before it returns, and it keeps no state for a later call.
- **Pool size:** The pool is a fixed snapshot of exactly 1,000,000 items.
- **Labelers:** Two people label each item, and a third person settles disagreements.
- **Run time:** An offline job of less than one hour is acceptable.
- **Firm:** The report names the EQR team, but its wording leaves some doubt about which of the two Citadel firms ran the screen. The design does not depend on this point.
