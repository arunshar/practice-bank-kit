# Answer bank: NLP origins and embedding models

**How to use this file:** Say the main answer aloud in about three minutes. Then drill each concept as a one-breath answer, and read the math and the follow-up after you have tried it yourself.

**What the round tests:** The history part checks breadth. The pros and cons part checks judgment, and that is where the reported candidate struggled. Every model you name should come with one strength, one weakness and one case where you would choose it.

**Status of the facts:** This file was written from general knowledge, without a web check. Items marked "check" are vendor facts that can change.

## The three-minute answer

> NLP began around 1950 with machine translation. Weaver's 1949 memo treated translation as a decoding problem, and the 1954 Georgetown-IBM demo translated Russian sentences with a small set of hand-written rules. Rules were brittle, and the 1966 ALPAC report led to large cuts in US funding. Statistical methods took over around 1990, neural methods took over in the 2010s, and the Transformer arrived in 2017.
>
> Embeddings come from the distributional hypothesis, which says that words in similar contexts have similar meanings. Latent semantic analysis in 1990 built dense vectors with an SVD of a term-document matrix. Bengio's neural language model in 2003 learned word vectors by predicting the next word. Word2vec in 2013 made that cheap enough for billions of words, and GloVe and fastText followed. Those vectors are static, so "bank" gets one vector for all its senses. ELMo and BERT in 2018 made vectors depend on context, and Sentence-BERT in 2019 made them useful for sentence similarity.
>
> Modern text embedding models are usually trained with a contrastive loss, and many recent ones start from an LLM. The open-weight Qwen3-Embedding family is a clear example. Other current models are Gemini Embedding, Amazon's Titan and Nova embeddings, and OpenAI's text-embedding-3 models. OpenAI has not published how its models are built, so I do not claim that they are LLM-based.
>
> On trade-offs, text-embedding-3-small is cheap and compact, so I would use it as the baseline. Text-embedding-3-large retrieves better, especially across languages, but it costs several times more per token and its full vectors are twice as long. Both are closed, so I cannot fine-tune the weights, and a vendor change forces me to re-embed everything. An open model such as Qwen3-Embedding gives me control and fine-tuning, but I must run the GPUs. I would choose by measuring recall and latency on our own queries, because a public benchmark may not match our traffic.

## Timeline to memorize

| Year | Milestone | Why it matters |
|---|---|---|
| 1949 | Weaver's translation memo | It framed translation as decoding |
| 1950 | Turing's imitation game | It made conversation a test for machine intelligence |
| 1954 | Georgetown-IBM demo, and Harris on distributional structure | The first showed rule-based translation, and the second gave the idea behind embeddings |
| 1957 | Chomsky's *Syntactic Structures*, and Firth on meaning from context | They represent the formal and the distributional views |
| 1966 | ELIZA and the ALPAC report | Pattern matching looked clever, and translation funding fell |
| 1972 | Inverse document frequency (Sparck Jones) | Rare words get more weight |
| 1975 | Vector space model (Salton and colleagues) | Documents became vectors |
| About 1990 | IBM statistical translation, and latent semantic analysis | Data replaced rules, and text got dense vectors |
| 2003 | Neural probabilistic language model (Bengio and colleagues) | A network learned word vectors |
| 2013 to 2014 | word2vec, then GloVe | Word vectors became cheap and popular |
| 2016 to 2017 | fastText, then the Transformer | Subwords helped rare words, and attention replaced recurrence |
| 2018 | ELMo, then BERT | Vectors became contextual |
| 2019 to 2020 | Sentence-BERT, then DPR and ColBERT | Encoders became practical for similarity and retrieval |
| 2022 | Matryoshka representation learning, and E5 | Vectors could be shortened, and weak supervision scaled up |
| 2023 onward | LLM-based embedders such as E5-Mistral | Large decoders became embedding backbones |

## Concept 1: Where NLP began

**One-breath answer:** NLP started around 1950 with machine translation, moved from hand-written rules to statistics around 1990, moved to neural networks in the 2010s, and now centers on pretrained Transformers.

**Math:** The noisy-channel model of statistical translation captures the shift from rules to data. For a source sentence $f$ and a target sentence $e$,

$$
\hat e = \arg\max_e P(e \mid f) = \arg\max_e P(f \mid e)\,P(e).
$$

An n-gram language model supplies $P(e)$ with a short memory:

$$
P(w_1,\dots,w_T) \approx \prod_{t=1}^{T} P(w_t \mid w_{t-n+1},\dots,w_{t-1}).
$$

**Intuition:** One model checks that the translation matches the source, and the other checks that it reads like the target language. Both can be estimated from text, so nobody writes the rules by hand.

**Next follow-up:** Why did rules lose to statistics?

**Answer:** Language has many exceptions, so rule sets grow and conflict. A statistical model ranks the options and improves with more data. Rules still help where precision and auditability matter, such as input validation.

## Concept 2: Sparse vectors before embeddings

**One-breath answer:** One-hot, bag-of-words and TF-IDF vectors have one dimension per vocabulary term. They are simple and interpretable, but they cannot see that "couch" and "sofa" are related.

**Math:** With term frequency $\mathrm{tf}(t,d)$, $N$ documents and document frequency $\mathrm{df}(t)$,

$$
\mathrm{tfidf}(t,d) = \mathrm{tf}(t,d)\,\log\frac{N}{\mathrm{df}(t)}.
$$

Two different one-hot vectors always have $e_i^\top e_j = 0$, so every pair of distinct words looks equally unrelated.

**Intuition:** A sparse vector is a checklist of exact words. It works well when the user types the exact product code and fails when the user types a synonym.

**Next follow-up:** Is lexical search obsolete?

**Answer:** No. BM25 is a strong baseline for exact names, codes and rare terms. Many systems run lexical and dense retrieval together, merge the two lists and rerank the result.

## Concept 3: The distributional hypothesis and latent semantic analysis

**One-breath answer:** Words in similar contexts tend to have similar meanings. Latent semantic analysis uses that idea by factoring a term-document matrix with a truncated SVD, which gives short dense vectors.

**Math:** Let $X \in \mathbb{R}^{V \times N}$ hold weighted counts. Keep the top $k$ singular values:

$$
X \approx X_k = U_k \Sigma_k V_k^\top .
$$

By the Eckart-Young theorem, $X_k$ is the best rank-$k$ approximation in Frobenius norm. The rows of $U_k\Sigma_k$ are term vectors, and the rows of $V_k\Sigma_k$ are document vectors.

**Intuition:** "Car" and "automobile" may never share a document, but they share neighbors such as "engine" and "driver". Compression to $k$ dimensions pushes them together.

**Next follow-up:** What are the weaknesses?

**Answer:** The method ignores word order and gives one vector per word. The SVD is costly on a large matrix, and adding new documents needs an approximate fold-in or a refit. Raw counts also let frequent words dominate, so TF-IDF or log weighting is needed first.

## Concept 4: The neural probabilistic language model

**One-breath answer:** Bengio and colleagues trained a network in 2003 to predict the next word from the previous few. The input lookup table became a set of learned word embeddings.

**Math:** Let $C(w)\in\mathbb{R}^d$ be the row of the lookup table for word $w$, and let $x$ join the context vectors:

$$
x = [C(w_{t-n+1});\dots;C(w_{t-1})], \qquad
P(w_t = i \mid \text{context}) = \frac{\exp(y_i)}{\sum_{j=1}^{V}\exp(y_j)}, \qquad
y = b + Wx + U\tanh(h + Hx).
$$

**Intuition:** An n-gram table learns nothing about "the cat sat" from "the dog sat". Here the two words get nearby vectors, so what the model learns for one helps the other.

**Next follow-up:** Why did it take ten more years to become popular?

**Answer:** The softmax sums over the whole vocabulary for every training position, which costs $O(V)$ on top of the hidden layer. Word2vec removed the hidden layer and replaced the full softmax with a cheaper objective.

## Concept 5: Word2vec

**One-breath answer:** Word2vec learns word vectors with a shallow model. CBOW predicts a word from its context, skip-gram predicts the context from a word, and negative sampling turns the expensive softmax into a few binary decisions.

**Math:** For center word $w$, true context word $c$ and $k$ noise words $n_i$, skip-gram with negative sampling maximizes

$$
\ell = \log\sigma(u_c^\top v_w) + \sum_{i=1}^{k}\mathbb{E}_{n_i\sim P_n}\left[\log\sigma(-u_{n_i}^\top v_w)\right],
\qquad P_n(w)\propto \mathrm{count}(w)^{3/4}.
$$

For sampled noise words, the gradient for the center vector is

$$
\frac{\partial \ell}{\partial v_w} = \left(1-\sigma(u_c^\top v_w)\right)u_c - \sum_{i=1}^{k}\sigma(u_{n_i}^\top v_w)\,u_{n_i}.
$$

The cost per pair falls from $O(Vd)$ to $O(kd)$.

**Intuition:** The true neighbor pulls the word vector closer, and random words push it away. A pair that is already correct has a small gradient, so training spends its effort on mistakes.

**Next follow-up:** What does skip-gram with negative sampling optimize in terms of counts?

**Answer:** Levy and Goldberg showed that it implicitly factors a shifted pointwise mutual information matrix. For one pair, the expected objective in $x = u_c^\top v_w$ is

$$
\ell(x) = \#(w,c)\log\sigma(x) + k\,\frac{\#(w)\#(c)}{|D|}\log\sigma(-x).
$$

This form uses plain unigram noise. Setting the derivative to zero gives

$$
x^\ast = \log\frac{\#(w,c)\,|D|}{\#(w)\#(c)} - \log k = \mathrm{PMI}(w,c) - \log k.
$$

The result assumes that the dimension is large enough for each pair to reach its own optimum.

**Worked example:** Let $|D|=1000$, $\#(w)=20$, $\#(c)=40$, $\#(w,c)=8$ and $k=5$. Then $\mathrm{PMI}=\log(8\cdot1000/800)=\log 10\approx 2.303$. The optimum is $\log 10-\log 5=\log 2\approx 0.693$.

## Concept 6: GloVe and fastText

**One-breath answer:** GloVe fits word vectors directly to global co-occurrence counts. FastText adds character n-grams, so it can build a vector for a word that it never saw.

**Math:** With co-occurrence count $X_{ij}$, GloVe minimizes

$$
J = \sum_{i,j:\,X_{ij}>0} f(X_{ij})\left(w_i^\top \tilde w_j + b_i + \tilde b_j - \log X_{ij}\right)^2,
\qquad f(x)=\min\left((x/x_{\max})^{\alpha},\,1\right).
$$

The usual settings are $x_{\max}=100$ and $\alpha=0.75$. FastText scores a word through its set of n-grams $G_w$, which also includes the word itself:

$$
s(w,c)=\sum_{g\in G_w} z_g^\top u_c.
$$

**Intuition:** Word2vec reads the text one window at a time, while GloVe reads a summary table of all windows. FastText knows that "unhappiness" shares pieces with "happy".

**Next follow-up:** When would you still use static vectors today?

**Answer:** They fit when latency, memory or data is very limited, since a lookup needs no GPU. FastText also handles typos and languages with rich word forms. The cost is that each word keeps one vector for all its senses.

## Concept 7: Contextual embeddings

**One-breath answer:** A contextual model computes a token's vector from its whole sentence, so "bank" near "river" differs from "bank" near "loan". ELMo did this with bidirectional LSTMs, and BERT did it with a Transformer encoder.

**Math:** A static model uses $v = E[w]$. A contextual model uses $h_t = f_\theta(w_1,\dots,w_T)_t$. In a Transformer, one attention layer computes

$$
\mathrm{Attn}(Q,K,V)=\mathrm{softmax}\left(\frac{QK^\top}{\sqrt{d_k}}\right)V .
$$

BERT trains by hiding a set $M$ of tokens and predicting them:

$$
\mathcal{L}_{\mathrm{MLM}} = -\sum_{t\in M}\log P_\theta(w_t \mid \tilde w_{1:T}).
$$

**Intuition:** A static vector is a dictionary entry. A contextual vector is the meaning of the word in this sentence.

**Next follow-up:** Can you average raw BERT token vectors to get a sentence embedding?

**Answer:** You can, but similarity is often poor. Masked language modeling never asks two similar sentences to be close. The vectors also crowd into a narrow cone, so even unrelated sentences get a high cosine. A contrastive or similarity-based fine-tune fixes both problems.

## Concept 8: Sentence embeddings and the two kinds of encoder

**One-breath answer:** A bi-encoder embeds each text separately, so document vectors can be computed ahead of time and searched quickly. A cross-encoder reads both texts together, so it is more accurate but too slow for a full corpus.

**Math:** With token states $h_t$ and attention mask $m_t$, mean pooling and cosine similarity are

$$
e = \frac{\sum_t m_t h_t}{\sum_t m_t}, \qquad
\cos(a,b)=\frac{a^\top b}{\lVert a\rVert\,\lVert b\rVert}.
$$

For unit vectors, $\lVert a-b\rVert^2 = 2-2\cos(a,b)$, so cosine, dot product and Euclidean distance give the same ranking.

**Worked example:** Comparing every pair among 10,000 sentences takes $10{,}000\cdot 9{,}999/2 = 49{,}995{,}000$ cross-encoder passes. A bi-encoder needs 10,000 passes and then cheap vector products.

**Intuition:** The bi-encoder writes a summary card for each document and compares cards. The cross-encoder reads the two documents side by side.

**Next follow-up:** How do you get both speed and accuracy?

**Answer:** Retrieve about 100 candidates with the bi-encoder and rerank them with the cross-encoder. A late-interaction model such as ColBERT sits in between. It keeps one vector per token and scores $\sum_i \max_j q_i^\top d_j$, which costs more storage.

## Concept 9: How modern embedding models are trained

**One-breath answer:** They start from a pretrained Transformer and use a contrastive loss that pulls a query toward its positive document and away from other documents in the batch. Hard negatives, large batches and task instructions raise quality.

**Math:** For a batch of $N$ pairs with similarity $s_{ij}=\cos(q_i,d_j)$ and temperature $\tau$, the InfoNCE loss is

$$
\mathcal{L} = -\frac1N\sum_{i=1}^{N}\log p_{ii}, \qquad
p_{ij}=\frac{\exp(s_{ij}/\tau)}{\sum_{m=1}^{N}\exp(s_{im}/\tau)} .
$$

The gradient of the loss $\mathcal{L}_i$ for one query is

$$
\frac{\partial \mathcal{L}_i}{\partial s_{ij}} = \frac{p_{ij}-\mathbf{1}[i=j]}{\tau}.
$$

**Intuition:** The model takes a multiple-choice test in which one document is right and the rest of the batch is wrong. A negative with a high score gets a large $p_{ij}$, so hard negatives teach the most.

**Next follow-up:** What goes wrong with in-batch negatives?

**Answer:** Some "negatives" are actually relevant, and the loss then pushes good documents away. Remove duplicates, mask known positives and filter hard negatives with a cross-encoder. A very small $\tau$ makes this worse, because it focuses on the highest-scoring negatives.

## Concept 10: LLM-based embedders

**One-breath answer:** These models use a large decoder as the backbone. They take the hidden state of the last token, or a pooled state, and fine-tune it with contrastive data, some of which an LLM writes. OpenAI has not published the architecture of its text-embedding-3 models, so do not claim it.

**Math:** With last-token pooling, the embedding of an instruction and a text is

$$
e = \frac{h_T}{\lVert h_T\rVert}, \qquad h_T = f_\theta(\text{instruction},\,\text{text})_T .
$$

A causal decoder lets token $t$ see only tokens $1,\dots,t$, so only the last position has read the whole input.

**Intuition:** The LLM already knows facts and many languages. Fine-tuning teaches it to place that knowledge in one vector.

**Next follow-up:** When is an LLM backbone a poor choice?

**Answer:** It is a poor choice when queries need very low latency on small hardware. A small encoder tuned on your own click or relevance data can win on both cost and quality. One compromise is to distill the large model into a small one.

## Concept 11: Pros and cons of the models you name

**One-breath answer:** Small and large hosted models trade quality against cost. Hosted and open models trade convenience against control. I choose with a test on our own data.

| Model | Strengths | Weaknesses | Choose it when |
|---|---|---|---|
| text-embedding-3-small | It has a low price and a simple API, and its 1,536 default dimensions can be shortened | It is weaker on hard and multilingual retrieval, and its weights are closed | You need a cheap baseline or have a reranker |
| text-embedding-3-large | It is the stronger of the pair, and its 3,072 default dimensions can also be shortened | It costs about 6.5 times more per token (check), and full vectors double the storage | Recall is the bottleneck, or content spans many languages |
| Qwen3-Embedding (0.6B, 4B, 8B) | It has open weights, can be fine-tuned, takes instructions and covers many languages | You run the serving, and the 8B model is heavy | You need control, private hosting or domain tuning |
| Gemini Embedding | It is a strong general multilingual model with flexible output size (check, and check which media types it accepts) | It is closed and hosted, so it shares the lock-in risk | You already build on Google Cloud |
| Amazon Titan Text Embeddings V2 | It runs in Bedrock and offers 256, 512 or 1,024 dimensions | It is closed, and text only | Data must stay in AWS and the workload is text |
| Amazon Nova Multimodal Embeddings | It places text, images, documents, video and audio in one space (check) | It is newer, so test it on your data first | Search must cross media types |

**Figures for the reported pair, from memory (check each one before quoting):**

| Item | 3-small | 3-large |
|---|---|---|
| Release | January 2024 | January 2024 |
| Default dimensions | 1,536 | 3,072 |
| Maximum input | 8,191 tokens | 8,191 tokens |
| Launch price per million tokens | $0.02 | $0.13 |
| Launch MTEB English average | 62.3 | 64.6 |
| Launch MIRACL multilingual average | 44.0 | 54.9 |

**Math:** A flat index of $n$ vectors with $d$ dimensions and $b$ bytes per number needs

$$
S = n\,d\,b \text{ bytes}.
$$

For $n=10^7$ vectors in float32 ($b=4$), $d=1536$ needs 61.44 GB and $d=3072$ needs 122.88 GB. At $d=256$ the index needs 10.24 GB. Graph links and metadata add to these totals. Embedding $10^7$ documents of 500 tokens is 5 billion tokens, which costs $100 or $650 at the launch prices above.

**Intuition:** The embedding fee is paid once per document version. Memory and search latency are paid all the time, so vector length often matters more than the token price.

**Next follow-up:** The large model scores about two points higher on MTEB. Is it worth it?

**Answer:** The average alone cannot decide that. MTEB mixes many tasks, and models may have seen similar data in training. I would measure recall@k and nDCG on a labeled sample of our own queries, then compare the gain with latency and cost. If a reranker closes the gap, I keep the small model.

## Concept 12: Shorter vectors and quantization

**One-breath answer:** Matryoshka training makes the first dimensions of a vector useful alone, so you can cut the vector and keep most of the quality. Quantization stores each number with fewer bits.

**Math:** For a set of prefix lengths $\mathcal{M}$ and weights $c_m$, Matryoshka training minimizes

$$
\mathcal{L}_{\mathrm{MRL}} = \sum_{m\in\mathcal{M}} c_m\,\mathcal{L}(e_{1:m}).
$$

After cutting, normalize again:

$$
\hat e_{1:m} = \frac{e_{1:m}}{\lVert e_{1:m}\rVert}.
$$

One bit per dimension stores 3,072 dimensions in 384 bytes. That is 32 times smaller than float32.

**Intuition:** The vector is written like a news story, with the most important content first. You can stop reading early and still know the main point.

**Next follow-up:** How do you recover the lost accuracy?

**Answer:** Search the short or binary vectors first, keep extra candidates, and rescore them with the full vectors. Cutting a vector from a model without Matryoshka training is risky, because nothing forced its early dimensions to matter most.

## Concept 13: Limits of a single vector

**One-breath answer:** One fixed-size vector must compress a whole text. It struggles with negation, exact numbers, rare codes, long documents with many topics and queries that combine several conditions.

**Math:** With query matrix $Q\in\mathbb{R}^{m\times d}$ and document matrix $D\in\mathbb{R}^{n\times d}$, the score matrix is

$$
S = QD^\top, \qquad \mathrm{rank}(S)\le d .
$$

A fixed $d$ therefore limits which score patterns, and so which top-$k$ sets, the model can represent.

**Intuition:** A one-line summary of a book cannot answer every question about the book.

**Next follow-up:** What do you do about it?

**Answer:** Split long documents into chunks, add lexical search, use metadata filters for exact conditions, and rerank with a cross-encoder. Multi-vector models help when token-level matches matter.

## Concept 14: Choosing and running an embedding model in production

**One-breath answer:** Build a labeled query set, compare a lexical baseline with two or three models, check latency and cost, and then run an online test. Plan the re-embedding path before launch, because vectors from different models usually cannot be compared.

**Math:** For query $q$ with relevant set $R_q$ and top-$k$ results $T_k(q)$,

$$
\mathrm{Recall@}k = \frac1{|Q|}\sum_{q\in Q}\frac{|R_q\cap T_k(q)|}{|R_q|}, \qquad
\mathrm{DCG@}k=\sum_{i=1}^{k}\frac{2^{rel_i}-1}{\log_2(i+1)}, \qquad
\mathrm{nDCG@}k=\frac{\mathrm{DCG@}k}{\mathrm{IDCG@}k}.
$$

**Intuition:** Recall asks whether the right item reached the reranker. nDCG asks whether it ended near the top.

**Next follow-up:** How do you upgrade the model without downtime?

**Answer:** Build a second index with the new model while the old one serves traffic. Send new documents to both. Compare the two on shadow traffic, move traffic in steps, and keep the old index until rollback is no longer needed. Store the model name and version with every vector.

**Follow-up for the Ads team:** Would you use a general text embedding for ad retrieval?

**Answer:** I would use it as a feature and as help for new ads with no clicks. General similarity is not the same as click or purchase intent. A two-tower model trained on engagement data can learn that intent, but it needs correction for popularity and position bias.

## Rapid-fire round

1. **What was the Georgetown-IBM demo?** It was a 1954 demonstration that translated Russian sentences into English with a small vocabulary and a few rules.
2. **What did the ALPAC report do?** It judged machine translation progress poor in 1966, and US funding then fell sharply.
3. **What was ELIZA?** It was a 1966 chatbot by Weizenbaum that used pattern matching and had no understanding.
4. **What is the distributional hypothesis?** It says that words in similar contexts tend to have similar meanings.
5. **Is TF-IDF an embedding?** It is a vector representation, but it is sparse and not learned by a network. Most people reserve "embedding" for dense vectors.
6. **CBOW or skip-gram for rare words?** Skip-gram usually does better on rare words, and CBOW trains faster.
7. **Why raise counts to the power 3/4 for noise words?** It samples rare words more often than their raw frequency would. The value was chosen by experiment.
8. **Does word2vec use word order?** It mostly ignores order inside the window.
9. **Is "king minus man plus woman equals queen" exact?** No. Queen is the nearest vector after the input words are excluded, and many analogies fail.
10. **Why do antonyms get similar vectors?** "Hot" and "cold" appear in similar contexts, and the model sees only contexts.
11. **How does BERT handle unknown words?** It splits them into WordPiece subwords.
12. **How does ELMo differ from BERT?** ELMo combines forward and backward LSTM states, while BERT attends to both sides at once in every layer.
13. **Why normalize embeddings?** It removes length effects and makes the dot product equal to the cosine.
14. **What does a lower temperature do?** It sharpens the softmax and puts more weight on hard negatives.
15. **Why do query and document prompts differ in some models?** A short question and a long passage play different roles, and the prompt tells the model which one it reads.
16. **Can you compare vectors from 3-small and 3-large?** No. They live in different spaces, even if you cut them to the same length.
17. **What is MTEB?** It is a public benchmark that averages embedding quality over many tasks, such as retrieval, clustering and classification.
18. **What does HNSW do?** It is a graph index for approximate nearest neighbor search. It gives up a little recall for much faster search.
19. **Do larger vectors always win?** No. Gains shrink with size, and storage and search cost grow linearly with it.
20. **Are embeddings anonymous?** No. Inversion attacks can recover parts of the text, so protect vectors like the source data.
21. **How can embeddings carry bias?** They copy associations in the training text, so test outcomes across groups before using them in ranking.

## Mistakes to avoid

- Do not spend two minutes on the 1950s. The interviewer moves to modern models and trade-offs.
- Do not say that word2vec invented embeddings. Latent semantic analysis and the 2003 neural language model came earlier.
- Do not name a model and stop. Add a strength, a weakness and a case where you would use it.
- Do not quote a benchmark score as proof. Say how you would test the model on your own data.
- Do not guess at the internals of a closed model. Say that the vendor has not published them.
