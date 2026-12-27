# c050: Train and run a binary classifier for short sequences

**Kind:** coding (topic ML coding from scratch). **Roles:** RE (Research Engineer). **Level:** not stated. **Round:** Citadel Securities onsite coding, 45 minutes with about 35 minutes of work time. **Reported month:** Sep 2026. **Mentions:** 1. **Source:** a reported Citadel interview (Sep 2026).

## Problem

You work in a shared Python playground. Write a model that can be trained and can then make predictions, and have both parts running before the session ends.

- One input is a sequence of 16 points, and each point has 6 numeric features.
- The output is one label, `0` or `1`, for the whole sequence.
- The prompt is short on purpose. It gives no data set, no loss, no accuracy target and no required model, so you must ask about what the data means.

PyTorch is allowed in the real round, but it is not required. An optional built-in AI chatbot is also allowed.

For this bank, write the class `FixedLengthClassifier(num_points=16, num_features=6, linear=False, epochs=40, seed=0)` with these methods:

- `fit(sequences, labels)` trains from scratch and returns the object.
- `predict_proba(sequences)` returns the probability of label 1 for each sequence.
- `predict(sequences, threshold=0.5)` returns one label for each sequence.

The later parts change the length, the order of the points and the presence of features. Ask what you would keep before you commit to a model.

## Examples

The source gives only the shapes in example 1. The other examples are additions for this bank.

| # | Input | Expected result | Origin |
|---|---|---|---|
| 1 | one sequence of 16 points with 6 features each | one label, `0` or `1` | source |
| 2 | 60 unseen sequences, where feature 0 is centered at +0.6 for label 1 and at -0.6 for label 0 | at least 90% correct after training on 100 others | added |
| 3 | 8 sequences of random numbers with labels `0 1 1 0 1 0 0 1` | all 8 training labels are reproduced after enough epochs | added |
| 4 | `num_points=1, num_features=2`, points `(-1,-1) (-1,1) (1,-1) (1,1)`, labels `0 1 1 0` | all 4 labels are reproduced by the default model | added |

## Constraints

- The first version has exactly 16 points per sequence and 6 features per point.
- Later sequences have 16 to 100 points.
- Labels are `0` or `1`.
- The code must really run. About 35 minutes are available for all parts.
- For this bank, the tests use only the Python standard library and small data sets. The whole test file should finish in under 10 seconds.

## Variants

The question page lists no separate variants. A list of coding titles in the source has one matching title, about classifying sets of features when order does not matter and sizes differ. Only that title was available. Follow-ups 1 and 2 together cover it.

## Follow-ups

Follow-ups 1 to 4 come from the source. Follow-ups 5 to 7 are practice steps that the page suggests, and it does not say that the interviewer asked them. The class and function names are choices of this bank.

1. **Different lengths:** Sequences now have 16 to 100 points. The model itself must handle this. The interviewer did not accept upsampling, downsampling or data augmentation. Write `VariableLengthClassifier(num_features=6, min_points=16, max_points=100, order_matters=False, use_length=False, epochs=40, seed=0)` with the same three methods.
2. **Order not fixed:** The points can now arrive in any order. Which assumptions of your first model break? With `order_matters=False`, a reordered sequence must get the same probability. With `order_matters=True`, the model must be able to tell a rising sequence from the same points in reverse.
3. **Linear model:** Can a linear model do this task? Support it with `FixedLengthClassifier(linear=True)`, where the raw score is a linear function of the inputs.
4. **Missing features:** Some feature values are missing, as `None` or NaN. Choose a treatment and defend it. The interview discussed filling with the mean and the reasons to avoid filling with zero. Write `fit_fill_values(sequences, num_features=6)`, which returns the mean of the observed values for each feature. For three features and the sequences `[[1, None, None], [2, 4, NaN]]` and `[[6, NaN, None]]`, it returns `[3, 4, 0]`.
5. **Batches:** Sequences of different lengths must share one rectangular batch. Write `pad_batch(sequences, num_features=6, pad_value=0.0)`, which returns the points and a mask of real points. Also write the method `predict_proba_padded(points, mask)` on `VariableLengthClassifier`. The added points must not change any prediction.
6. **Score, loss and cut-off:** Write `probability_from_score(score)` and `binary_loss(scores, labels)`, which stay finite for very large scores. Write `choose_threshold(probabilities, labels)`, which returns the cut-off with the best accuracy on held-out data.
7. **Prove that training is right:** Both classes offer `get_weights()`, `set_weights(weights)`, `loss(sequences, labels)` and `loss_gradient(sequences, labels)`. A test compares the gradient with small changes of the loss. A model without weights, such as a decision tree, has no such gradient. Skip `GradientTests` if you choose one.

## Assumptions

- **Source detail:** One full question page was available in two captures with the same content, plus a listing card and a trend guide that repeat it. The page marks its modeling advice as practice approaches, so no expected model is known.
- **Not specified by the source:** The source fixes no missing-value policy, no loss function and no training API. The method names, the loss in follow-up 6 and the fill rule are choices of this bank.
- **Kind of question:** One extract of the source files this as ML system design. The bank keeps it as coding, because the round asks for code that trains and predicts.
- **Reported choice of model:** The candidate reconsidered a first Transformer and finished a decision tree. This is one person's approach and not a required model. Permission to use PyTorch does not require a neural network.
- **AI assistant:** The built-in chatbot returned plain text that needed manual reformatting. This cost the candidate several minutes, so plan for that in a timed drill.
- **Reported course of the round:** The interviewer first agreed to treat the points as a time series. The later question about order then removed that assumption.
- **What a point means:** The source leaves this open. The first version treats the position of a point as fixed. Later versions follow the `order_matters` setting.
- **Labels:** Any label that is not equal to 0 or 1 raises `ValueError`. This includes -1. Training data with only one label is legal.
- **Shapes:** A wrong number of points or features, a value outside $-10^{100}$ to $10^{100}$ (which includes infinity), a label count that differs from the sequence count, or an empty training set raises `ValueError`. `FixedLengthClassifier` also rejects missing values. Predicting for an empty list returns an empty list.
- **Length limits:** Both ends count, so 16 and 100 points are legal, and 15 and 101 points raise `ValueError`. A sequence with no points is never legal for a model, because `min_points` must be at least 1.
- **Cut-off tie:** A probability equal to the threshold gives label 1.
- **Choosing the cut-off:** The candidates are the distinct probabilities and infinity. Infinity means that every prediction is 0. The lowest candidate wins a tie.
- **Length as a signal:** With `use_length=False`, the number of points is not given to the model as an input. With `use_length=True`, it is.
- **Missing values:** `None` and NaN mean the same thing. A real 0 is an observed value. The model may use the fact that a value is missing.
- **Training data only:** Every fill value and scale comes from the training sequences. Prediction never changes them.
- **Feature never seen in training:** Its fill value is 0. If that feature shows a value at prediction time, the model ignores it. A feature that was constant in training is ignored in the same way.
- **First missing value at prediction time:** If a feature was never missing in training, a missing value acts exactly like the training mean.
- **Padding:** New points go at the end of a sequence. The mask is separate from missing features, so a real point may have missing values. When no real points are left, the length rule raises `ValueError`.
- **Repeatability:** The same data and seed give the same model. The global `random` state is left alone, and a second `fit` starts again from scratch.
- **Before training:** Using a model before `fit` raises `RuntimeError`.
- **Bank tools:** The source allows PyTorch. The bank tests need only the standard library, so its data sets are small.
