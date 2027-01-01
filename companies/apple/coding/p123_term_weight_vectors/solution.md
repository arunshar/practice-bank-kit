# p123: solution

I write $N$ for the number of texts, $V$ for the number of different words in the corpus, and $S$ for the total number of characters. $D$ is the number of different words in each text, added up over all texts.

**Clarifying questions:** The source says that the interviewer listens for these. Name each choice, pick one, and start to write within about half a minute.

- **Term frequency:** Is it the raw count, the count divided by the length of the text, or $1 + \ln(\text{count})$? I use the raw count, which is also scikit-learn's default.
- **Inverse document frequency:** Is it $\ln(N/\text{df})$, or the smoothed form $\ln\frac{1+N}{1+\text{df}} + 1$? I use the smoothed form, which is also scikit-learn's default.
- **Scaling:** May I divide each vector by its Euclidean length? Then a dot product gives the cosine similarity.
- **Output:** Do you want dictionaries with the nonzero weights or a full matrix? I start with dictionaries.
- **Words:** Are lowercase runs of letters and digits fine, with no stopword removal and no stemming? I also say that a real system would use a proper tokenizer, such as the one in spaCy.

**Brute force:** For each word of each text, scan every text again to count how many contain it. This makes $D$ scans of the whole corpus, so the time is $O(D \cdot S)$. Most of these scans repeat the same work, because the document frequency of a word does not depend on the text that we are weighing.

**Optimal approach:** Two numbers describe a word. The term frequency says how much one text uses it, and the inverse document frequency says how rare it is over all texts. The weight is their product.

$$w(t, d) = \text{tf}(t, d) \cdot \left( \ln\frac{1 + N}{1 + \text{df}(t)} + 1 \right)$$

The key insight is that one table of document frequencies serves every text. So count once and then weigh once.

1. Split each text into words and count them with a `Counter`.
2. Go over the counters. Each counter adds 1 for each of its keys, so a word that occurs three times in one text still adds only 1 to its document frequency.
3. Turn each document frequency into an `idf` value.
4. For each text, multiply each count by the `idf` of the word.
5. Divide the weights of a text by the square root of the sum of their squares.

Here are the numbers for text 0 of the example, `the cat sat on the mat`.

| Word | Count | df | idf | Weight | Weight divided by 4.1099 |
|---|---|---|---|---|---|
| the | 2 | 2 | 1.2877 | 2.5754 | 0.6266 |
| cat | 1 | 2 | 1.2877 | 1.2877 | 0.3133 |
| sat, on, mat | 1 | 1 | 1.6931 | 1.6931 | 0.4120 |

The word `the` has the largest weight here. In three short texts its document frequency is no higher than that of `cat`, so only the count separates the two words.

The two additions in the smoothed form have different jobs. The 1 inside the fraction acts like one extra text that contains every word, so the fraction stays defined even for a document frequency of 0. The 1 outside keeps the value at 1 or more, so a word that occurs in every text still counts.

**Why it is optimal:** Take a corpus of lowercase words and change one letter. One word becomes a different word, and that changes the output. So a correct program must read every letter of such a corpus, which takes $\Omega(S)$ time. The dictionary version takes $O(S + N)$ expected time, so for texts that are not empty it is optimal up to a constant factor.

**Complexity:** Hash table times are expected.

| Function | Time | Memory |
|---|---|---|
| `fit_transform` | $O(S + N)$ | $O(S + N)$ while it runs, with $V + D$ numbers in the result |
| `fit_transform_dense` | $O(S + NV)$, plus sorting $V$ words | $O(S + NV)$ |
| `transform` | linear in the length of the text | linear in the length of the text |
| `similarity` | $O(\min(a, b))$ for dictionaries with $a$ and $b$ words | $O(1)$ |

Sorting the words takes $O(V \log V)$ comparisons, and each comparison costs at most the length of the shorter word.

**Variants:**

1. **Full matrix:** `fit_transform_dense` gives each word a column in sorted order, so the result is the same in every run. It fills the counts, multiplies every row by the vector of `idf` values, and divides each row by its length. A row of zeros gets the divisor 1. With the matrix $M$, all pairwise cosine similarities are $M M^\top$.
2. **New text:** `transform` uses the stored `idf` values. An unknown word has no column and no stored value, so it is left out. Leaving it out equals giving it weight 0.
3. **Similarity:** The function goes over the smaller dictionary and looks each word up in the larger one. Texts 0 and 1 share `the` and `cat`, so the result is $0.6266 \cdot 0.3730 + 0.3133 \cdot 0.3730 \approx 0.3506$.
4. **Other weightings:**
   - `"frequency"` divides all counts of one text by the same number. After scaling to length 1 that number cancels, so `"count"` and `"frequency"` give the same vectors up to rounding. They differ only with `normalize=False`.
   - `"log"` grows slowly. Ten uses of a word weigh about 3.3 times as much as one use.
   - `"textbook"` can give weight 0. A text that holds only such words has an empty vector.

I compared the three weightings `"count"`, `"log"` and `normalize=False` with scikit-learn 1.9.1 on 200 random corpora. The largest difference was about $2 \cdot 10^{-16}$. I had to set its word pattern to `[a-z0-9]+`, because its default pattern drops words of one character, such as `a`.

**Follow-ups:**

1. **A word in every text:** The textbook form gives $\ln(N/N) = 0$, so the word disappears from the vectors. The smoothed form gives $\ln 1 + 1 = 1$, which is its lowest possible value for a word of the corpus. Both are fine choices, so say which one you picked.
2. **Empty texts and unknown words:** An empty text has an empty dictionary, and its similarity to any text is 0. The code divides only the entries that exist, so it never divides by zero. An unknown word is left out of the vector. With the textbook form, computing an `idf` for it would mean dividing by a document frequency of 0.
3. **TF-IDF or plain counts:** In this small corpus the two are close, because `the` and `cat` have the same `idf`. In a large corpus, `the` is in nearly every text, so its smoothed `idf` is close to 1. A word in 10 of 1,000,000 texts has a smoothed `idf` of about 12.4. So shared rare words raise the similarity much more than shared common words. TF-IDF helps most when common words would otherwise dominate the counts. It still cannot see that `dog` and `dogs` are related, and it ignores word order.
4. **Dictionaries or a matrix:** A full matrix of 100,000 texts and 200,000 words holds $2 \cdot 10^{10}$ numbers, which is 160 GB with 8 bytes each. Most of them are zeros. Use dictionaries or a compressed sparse row matrix for real corpora. A full matrix is fine for a whiteboard, for small data, and for fast matrix products.
5. **Training a classifier:** Compute the `idf` values on the training part only. Then apply `transform` to the validation and test parts. Otherwise the features carry information about the test texts, and the measured quality can look too good. Store the `idf` table with the model, so that serving uses the same values.
6. **New texts all day:** Keep $N$ and the integer document frequencies, because those are easy to update when a text is added or removed. Compute `idf` from them when it is needed. Old vectors then go stale, because every new text changes $N$. Store the raw counts and apply the `idf` at query time, or recompute the vectors on a schedule.
7. **BM25:** In TF-IDF with raw counts, the weight before scaling grows in a straight line with the count. BM25 lets the effect of repeats level off, and it has one parameter for that and another for the length of the text. It often ranks short queries better without any training. I would still test both on the real queries.

**Pitfalls:**

- Counting a word once per occurrence for the document frequency is the most common bug. Count each text at most once per word.
- Picking a formula in silence loses points here, because the interviewer wants to hear the choice.
- The smoothed `idf` does not fall to 0 for common words. Its floor is 1. Only the textbook form reaches 0.
- Dividing by the length of an empty vector raises an error in Python and gives NaN values in NumPy.
- In Python, `\w` also matches letters and digits of other scripts. The pattern `[a-z0-9]+` does not, so `café` becomes `caf`. Ask whether the texts are English only.
- Building the matrix from a Python `set` without sorting gives a column order that can change between runs.

**How to say it in the interview:**

1. "TF says how often a word occurs in this text. IDF lowers the weight of words that occur in many texts. I multiply the two."
2. "I have a few choices to make. I will use raw counts, the smoothed IDF, vectors of length 1, and lowercase words. Tell me if you want another variant."
3. "I count the words of each text once. The document frequency gets 1 per text, no matter how often the word repeats."
4. "With the smoothed form I never divide by zero, and every IDF in the corpus is at least 1."
5. "Each vector has length 1, so the cosine similarity is a dot product. An empty text gives an empty vector and similarity 0."
6. "I return dictionaries because most weights are zero. If you want the scikit-learn shape, I sort the words into columns and fill a NumPy matrix."
