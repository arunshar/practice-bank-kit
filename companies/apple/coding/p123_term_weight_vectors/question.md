# p123: Compute TF-IDF vectors for a small corpus with no library vectorizer

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** MLE (the page's tag says SWE) | **Level:** not stated | **Round:** first technical phone screen, coding | **Difficulty:** medium | **Reported:** Apr 2026 | **Mentions:** 1 (the page calls it a single report)

**Source:** a reported Apple interview (Apr 2026). The full question page was read. It gives the task, the points to clarify, a small corpus and a model answer. I restated all of it and wrote my own code. No earlier answer was reused.

## Problem

Turn a small collection of texts into TF-IDF vectors. TF-IDF stands for "term frequency times inverse document frequency". A library class such as scikit-learn's `TfidfVectorizer` is not allowed.

Write `fit_transform(corpus)`. The input is a list of texts. Return a pair `(idf, vectors)`:

- `idf` is a dictionary from each word of the corpus to its inverse document frequency.
- `vectors` is a list with one dictionary per text. It maps the words of that text to their weights.

The prompt leaves several choices open on purpose. The interviewer looks for three things:

- You know the formula and the job of each part.
- You can write working Python that splits, counts, weighs and combines.
- You name the open choices and say which ones you pick.

A short answer is enough. The source expects about 15 lines of Python and says that correct details count more than the amount of code. The report says that pseudocode was accepted from one candidate, but working Python makes a better impression.

Decide these points before you code:

- How do you count a word inside one text?
- Which form of the inverse document frequency do you use?
- Do you scale the final vectors?
- Do you return a full matrix or only the nonzero weights?
- How do you split a text into words?

Write down your own choices first. Then compare them with the Assumptions, which the tests follow.

## Examples

The corpus comes from the source. The source prints no numbers, so I computed these with the reference solution.

```text
corpus = [
    "the cat sat on the mat",
    "a dog chased the cat",
    "dogs and cats are pets",
]
```

| Item | Value |
|---|---|
| `idf["the"]` and `idf["cat"]`, which occur in 2 of 3 texts | 1.2877 |
| `idf` of every other word, which occurs in 1 of 3 texts | 1.6931 |
| `vectors[0]` | the: 0.6266, cat: 0.3133, sat: 0.4120, on: 0.4120, mat: 0.4120 |
| `vectors[1]` | a: 0.4905, dog: 0.4905, chased: 0.4905, the: 0.3730, cat: 0.3730 |
| `vectors[2]` | 0.4472 for each of its five words |
| cosine similarity of texts 0 and 1 | 0.3506 |
| cosine similarity of text 2 with either other text | 0 |

These examples are mine.

| Call | Result |
|---|---|
| `fit_transform([])` | `({}, [])` |
| `fit_transform(["", "cat", "?!"])` | `vectors` is `[{}, {"cat": 1.0}, {}]` |

## Constraints

The source states no limits on the input. It sets these rules.

- Use no library vectorizer. The base problem uses only the Python standard library.
- The first variant may use NumPy arrays.

## Variants

The first three come from the source's discussion. Their exact interfaces are mine, except for the shape of the first one.

1. **Full matrix:** Write `fit_transform_dense(corpus)`. Return the sorted list of words and a NumPy array with one row per text and one column per word.
2. **New text:** Write `transform(text, idf)`, which gives the vector of a text that was not in the corpus. The text may contain unknown words.
3. **Similarity:** Write `similarity(first, second)`, which returns the dot product of two vectors. For two scaled vectors this is their cosine similarity.
4. **Other weightings:** Let `fit_transform` take the options `tf`, `idf` and `normalize`. The source names all of these weightings as choices.

## Follow-ups

The first three come from the source's discussion. The others are mine.

1. What weight does a word get when it occurs in every text?
2. What happens with an empty text, and with a word that you have never seen?
3. When does TF-IDF beat plain word counts?
4. When do you return dictionaries, and when a full matrix?
5. You train a classifier on these vectors. On which data do you compute the `idf` values?
6. New texts arrive all day. How do you keep the `idf` values up to date?
7. Why do search engines often use BM25 in place of TF-IDF?

## Assumptions

- **Words:** The helper `tokenize(text)` returns the words of a text in order, with repeats. The text is changed to lowercase first. A word is then a longest run of the characters a to z and 0 to 9. Every other character separates words, so `isn't` gives `isn` and `t`. There is no stopword removal and no stemming.
- **Term frequency:** By default, `tf` is the number of times that the word occurs in the text (`tf="count"`). The option `"frequency"` divides this count by the number of words in the text. The option `"log"` uses $1 + \ln(\text{count})$.
- **Inverse document frequency:** $N$ is the number of texts, including empty ones, and $\text{df}$ is the number of texts that contain the word. The default is $\ln\frac{1 + N}{1 + \text{df}} + 1$ (`idf="smoothed"`). The option `"textbook"` uses $\ln\frac{N}{\text{df}}$.
- **Weight:** The weight of a word is its `tf` times its `idf`.
- **Scaling:** By default, each vector is divided by its Euclidean length, so the length becomes 1. With `normalize=False` the vectors stay as they are.
- **Zero weights:** A word with weight 0 is left out of the vectors. It stays in `idf`.
- **Empty texts:** A text without words has an empty dictionary, and its row in the matrix holds zeros.
- **New text:** `transform` uses the default count and scaling. It leaves out every word that is not in `idf`.
- **Bad input:** A single string as the corpus, a text that is not a string, or an unknown option raises `ValueError`.
