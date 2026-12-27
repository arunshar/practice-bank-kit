# l025: Text-embedding recommender training pipeline

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** MLE | **Level:** untagged | **Round:** phone screen | **Reported month:** Sep 2026 | **Mentions:** 1

**Source:** a reported LinkedIn interview (Sep 2026). This is a single report. The source gives the class name, three method names, the data fields and one short data excerpt. It gives no model shape, no loss, no file layout and no expected output. The source itself tags the question as an ambiguous specification.

## Problem

You get a half-written class named `RecommenderTrainer`. It should learn whether a member will click an item, using only the text of the member's profile and the text of the item. Complete the class. You may add helper methods and classes.

**The data:**

- **Member profiles, one JSON file:** Each record has `memberId`, `headline`, `title`, `positions` and `educations`. A position has a company, a description, a start date and an end date. An education has a school, a description, a start date and an end date. An end date can be null.
- **Item texts, one JSON file:** Each record has `itemId` and `text`.
- **Labeled interactions, a folder:** Each record has `memberId`, `itemId` and `label`. The label is `"clicked"` or `"skipped"`.

**The provided class:** `LocalLLM` takes a model path. Its method `generate_embeddings(texts)` returns one vector for each text.

**The methods to complete:**

1. The initializer. In this bank it is `RecommenderTrainer(llm, config)`, where `llm` is a ready `LocalLLM` object.
2. `load_data(profile_text_path, item_text_path, labeled_dataset_folder)` reads the three inputs.
3. `prepare_features(...)` turns interactions into model input. In this bank it returns a `FeatureTable` with `rows`, `labels`, `pairs` and `skipped`.
4. `train(...)` fits a binary classifier. In this bank it takes a `FeatureTable` and returns a `TrainingHistory`.

The interviewer also asked for a multilayer perceptron (MLP) written by hand. In this bank it is the class `MLP(input_size, hidden_size, seed)` with these methods:

- `forward(rows)` returns one logit per row.
- `loss_and_gradients(rows, labels)` returns the mean loss and a `Gradients` object.
- `apply_gradients(grad, learning_rate)` updates the parameters.

I added five small public helpers so that each step can be tested. They are `profile_to_text`, `split_indices`, `sigmoid`, `binary_log_loss` and `RecommenderTrainer.predict(pairs)`.

## Examples

This excerpt comes from the source. The dots are in the source, and it shows no output.

```python
LABELED_DATASET = [
    {"memberId": 12345, "itemId": 23456, "label": "clicked"},
    {"memberId": 12345, "itemId": 34567, "label": "skipped"},
    ...
]
```

The remaining examples are mine.

**Features:** Suppose the embedder returns `[1, 2]` for the profile text of member 12345, `[3, 4]` for item 23456 and `[5, 6]` for item 34567. The two interactions above then give this table.

| Field | Value |
|---|---|
| `rows` | `[[1, 2, 3, 4], [1, 2, 5, 6]]` |
| `labels` | `[1, 0]` |
| `pairs` | `[(12345, 23456), (12345, 34567)]` |
| `skipped` | `0` |

**Loss:** `binary_log_loss([0.0], [1])` is $\ln 2 \approx 0.6931$, and `binary_log_loss([1000.0], [0])` is `1000.0`.

**Split:** With 10 distinct pairs and a fraction of 0.25, two pairs go to validation.

## Constraints

- The source gives no data sizes, no embedding size and no time limit.
- The sample data in the interview was only an illustration, and it could not be run.
- The interviewer asked for pseudocode, and the expected level of detail was not clear.
- The interviewer first described loader and trainer work, and later said that a data loader was not needed while asking for the MLP.
- This entry uses only the Python standard library, so the tests use a small stub in place of `LocalLLM`.

## Variants

The source lists no variants.

## Follow-ups

The first follow-up comes from the source. The others are mine, and they are for discussion only.

1. Write the MLP by hand, with no deep learning library.
2. How do you check that the hand-written gradients are right?
3. How would you serve this model when each member has millions of candidate items?
4. How should the train and validation split change for real click logs?
5. Most shown items are skipped. What do you change?
6. What do you do for a new member or a new item?
7. How would you move from frozen embeddings to fine-tuning the text model?

## Assumptions

The source leaves all of these points open. Each choice below is mine unless it says otherwise.

- **Files:** Each JSON file holds one array of objects. The labeled folder may hold several files. Every file directly in it whose name ends in `.json` is read, in order of file name. Other files and subfolders are ignored. An empty folder gives no interactions.
- **Date field names:** The source describes the date fields without their exact keys. I use `startDate` and `endDate`.
- **IDs:** An ID is an integer or a non-empty string. The integer 1 and the string `"1"` are different IDs. Booleans, floats and null raise `ValueError`, also in `prepare_features` and `predict`, and also with `on_missing="skip"`. An ID that appears twice in the profile file or in the item file raises `ValueError`.
- **Labels:** `clicked` becomes 1 and `skipped` becomes 0. The match is exact, so `Clicked` or any other value raises `ValueError`. Code that takes numeric labels accepts only the integers 0 and 1.
- **Failed load:** If any record is bad, `load_data` raises `ValueError` and keeps the data from the earlier load.
- **Profile text:** The text has one line per field, joined by newlines, with positions and educations in file order. The lines are `headline: H`, `title: T`, `position: COMPANY | DESCRIPTION | START to END` and `education: SCHOOL | DESCRIPTION | START to END`. A null or missing end date reads `present`, and an empty string stays empty. Any other null or missing field reads as an empty string. A field of the wrong type raises `ValueError`.
- **Item text:** The `text` field is used unchanged, and it must be a string.
- **Embedding calls:** The embedding model is the slow part. Each distinct text that is needed goes to the model once in the life of the trainer, in batches of at most `embed_batch_size` texts. Profiles and items without an interaction are not sent.
- **Embedding checks:** The model must return one vector per text. All vectors must have the same non-zero length and finite values. Anything else raises `ValueError`.
- **Feature row:** A row is the member vector followed by the item vector. The source suggests this as a practice choice and not as a requirement.
- **Unknown IDs in an interaction:** With `on_missing="raise"`, the default, this raises `ValueError`. With `"skip"`, the row is left out and counted in `skipped`. In `predict` it raises in both cases, because each output must match an input.
- **Repeated interactions:** They stay as separate rows, even when their labels disagree.
- **Split:** All rows with the same (member, item) pair go to the same side. With $G$ distinct pairs, validation gets `int(fraction * G)` pairs. This is raised to 1 when the fraction is above 0 and $G \ge 2$. A single distinct pair stays in training, and then `validation_loss` is empty. The fraction must be in $[0, 1)$.
- **Leakage:** Any preprocessing that learns from data is fitted on training rows only.
- **Model:** The network has one hidden layer and one output: $z = w_2 \cdot \tanh(W_1 x + b_1) + b_2$. The attributes are `w1` (one list per hidden unit), `b1`, `w2` and `b2`. `Gradients` has the same four names and shapes.
- **Loss:** The loss is the mean binary cross-entropy on the logits, and it must stay finite for large logits.
- **Training:** Rows are shuffled in every epoch, and the last short batch is used. `train_loss` and `validation_loss` hold the mean loss after each epoch. The defaults for hidden size, learning rate, epochs and batch size are placeholders and not tuned values.
- **Repeatability:** The same table, config and seed give the same result.
- **Order of calls:** `predict` before `train` raises `RuntimeError`. An empty table raises `ValueError` in `train`, and so does a feature value that is not finite.
