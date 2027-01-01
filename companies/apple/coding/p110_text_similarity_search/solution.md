# p110: solution

**Clarifying questions:**

- How do you want to split text? I need the rules for case, punctuation, digits and very common words.
- Is the vocabulary fixed from the corpus, and what happens to a query word outside it?
- Should I use plain counts, a yes or no per word, or a weight that lowers common words?
- Is cosine similarity the right measure for you?
- How many documents and queries are there? Does the corpus change?
- How should equal scores, an empty query and a `top_k` above the corpus size behave?

**Brute force:** For each document and each query token, scan the document again and count. This repeats the same work for every query token. The vector functions below count each document once.

**Optimal approach:** I build it in the five steps that the interviewer asks for.

1. `tokenize` puts the text in lower case and collects runs of letters and digits with a regular expression. This removes punctuation in the same step.
2. `build_vocab` collects the distinct tokens in a set and numbers them in sorted order. Sorting makes the columns the same on every run.
3. `vectorize` starts with zeros and adds 1 in the column of each known token.
4. `cosine_similarity` computes the dot product and both squared lengths in one loop. It returns 0 when a length is 0, because the formula would divide by zero.
5. `similarity_search` scores every document and keeps the best `top_k` with a heap.

Check the source example by hand. The query has 3 tokens, so its length is $\sqrt 3$. Document 1 has 5 different tokens and shares 2 of them. Its score is $2 / (\sqrt 3 \sqrt 5) \approx 0.516$. Document 2 also has 5 tokens and shares 1, so it gets half of that, about 0.258. Document 0 has `the` twice and four other tokens, so its length is $\sqrt{4 + 4} = \sqrt 8$. Its score is $1 / (\sqrt 3 \sqrt 8) \approx 0.204$.

**Why it is optimal:** For one query on a new corpus, an exact method has to read the corpus, since a document that was never read could be the best match. The dense version reads it a constant number of times, but it also fills $D \cdot V$ zeros. For real text most entries are zero, so the sparse version and the index of variant 3 do much less work. I do not claim that the dense version is the fastest method.

**Complexity:** Let $D$ be the number of documents, $C$ the number of characters in the corpus and the query together, $T$ the number of corpus tokens, $V$ the vocabulary size and $k$ the value of `top_k`. Tokens are short, so I count comparing or hashing one token as one step.

| Step | Time | Extra memory |
|---|---|---|
| `build_vocab` | $O(C + V \log V)$ | $O(V)$, plus the tokens of one document |
| `vectorize` all documents | $O(C + DV)$ | $O(V)$ at a time |
| score all documents | $O(DV)$ | $O(1)$ |
| keep the best | $O(D \log k)$ | $O(k)$ |
| building `TextIndex` | $O(C)$ | $O(C)$ |
| one search on `TextIndex` | $O(q + M + D_q \log k + k)$ | $O(q + D_q + k)$ |

In the last row, $q$ is the number of characters in the query. $M$ is the number of index entries for its tokens, and $D_q$ is the number of documents that share a token with it. The source gives $O(T)$ for turning all documents into dense vectors. That leaves out the zeros, and creating them already costs $O(DV)$.

My code makes one document vector at a time, so it needs $O(V)$ memory for vectors. Keeping all of them, as the source does, needs $O(DV)$.

**Variants:**

1. **Only the tokens that occur:** A dictionary holds the counts, so the memory follows the number of distinct tokens in the text. The dot product walks over the smaller dictionary. The two lengths still need a pass over each dictionary on every call, so one call costs the size of both. Store the document lengths once if you want the cost to follow the query length.
2. **Common words count less:** A token that occurs in nearly every document says little about any of them. The weight $\ln\frac{1+N}{1+d} + 1$ is 1 for a token in all documents and grows as the token gets rarer. The ones inside the fraction act like one extra document that contains every token. The last $+1$ keeps a token that is in all documents from dropping to weight 0. Multiply each count by this weight and keep the same cosine.
3. **Many queries on one corpus:** `TextIndex` computes the document weights once and divides them by the document length. The cosine is then just a dot product. It stores them by token, in an inverted index. Each token lists the documents that contain it. A query visits only the lists of its own tokens. Documents that share no token have score 0, and they fill the result at the end if there is room.

**Follow-ups:**

1. **Why cosine similarity?** It compares directions, so a text and the same text written twice get the same score. A raw dot product prefers long documents. Euclidean distance also reacts to length, and a short document can look close to any short query. On vectors of length 1, both give the same order, because $\lVert a - b \rVert^2 = 2 - 2\,a \cdot b$. Jaccard similarity divides the number of shared distinct tokens by the number of distinct tokens in either text. It ignores how often a token occurs.
2. **Unknown query words:** With a vocabulary from the corpus, they are dropped. `cosine_sparse` has no vocabulary, so an unknown word still makes the query vector longer. All scores of that query shrink by the same factor and the order stays the same. But the numbers differ. For the query `cat zebra`, document 1 of the source example gets $1/\sqrt 5$ in the dense form and $1/\sqrt{10}$ in the sparse form. So do not mix the two forms, and be careful with a fixed score threshold.
3. **Better ranking:** I would add the weights of variant 2 first. Then I would consider a stemmer, so that `dogs` matches `dog`, and pairs of neighboring words for short phrases. BM25 is the usual next step. It limits the effect of repeated words and treats document length with a parameter.
4. **Ten million documents:** Dense vectors are out of reach. With a vocabulary of 100,000 words, ten million dense vectors of 4-byte numbers need about 4 TB. I would use the inverted index, split it into shards by document, and merge the best `top_k` of each shard. Lists of very common words are long, so search engines skip entries that can no longer reach the top.
5. **What counts cannot capture:** They lose the word order, so `dog bites man` and `man bites dog` are the same. They also see no link between `car` and `automobile`. Dense embeddings from a language model can help with meaning. Many systems combine both, because exact words still matter for names and error codes.
6. **Documents come and go:** New documents can be appended to the lists. A deleted one is marked and removed later in a cleanup. The weights of variant 2 change with every document, and the stored lengths depend on them. I would freeze the weights and refresh them on a schedule.
7. **Measuring quality:** Collect queries with judged documents and report recall at $k$ and nDCG at $k$. Compare each change with the plain version on the same queries. In a product I would also watch clicks and the share of queries without a useful result.

**Pitfalls:**

- Splitting on spaces alone keeps punctuation, so `cat,` and `cat` become different tokens.
- Forgetting the zero check leads to a division by zero for an empty document.
- Numbering tokens in the order of a Python set gives different columns from run to run.
- Slicing with a negative `top_k` silently returns too many results. The code rejects it.
- Comparing raw floats for ties is risky. The cosine of `[1, 1]` with itself comes out as 0.9999999999999998 here. I round the scores to 12 places, which makes this problem rare but does not remove it. In 1,500 random checks, one score of `TextIndex` differed from `similarity_search` in the last digit.
- The simple token rule drops letters with accents and every other alphabet. Say so, and ask which languages matter.
- Building the vocabulary again for each query wastes time when the corpus stays the same.

**How to say it in the interview:**

1. "Before I code, I want to fix the token rules, the treatment of unknown words and the order of ties."
2. "I will write the five functions in order and test each one on a tiny input."
3. "Cosine similarity removes the effect of document length. I return 0 for an empty vector."
4. "Let me check the example by hand: two shared words out of three and five give about 0.516."
5. "This dense form costs documents times vocabulary. Most entries are zero, so for real text I would store only the words that occur."
6. "Next I would lower the weight of common words, then add an inverted index, and then consider embeddings for meaning."
