# q048: Answer bank

Each concept has a one-breath answer, the math, an intuition and the next follow-up. Say the one-breath answer first and stop. Go deeper only when the interviewer asks.

**Notation:** $T$ is the sequence length, $d$ is the model width, $h$ is the number of heads, $d_k = d/h$ is the head size, $d_{ff}$ is the feed-forward width and $L$ is the number of layers.

## The two minute answer

> A Transformer turns each token into a vector and adds position information. It then passes the vectors through a stack of identical blocks. Each block has two parts. Attention lets every position collect information from other positions, and the feed-forward network then processes each position alone. A residual connection around each part keeps gradients healthy, and layer norm keeps the activations at a steady scale. The last layer turns each vector into scores over the vocabulary or, in a recommender, over the games.

| Part | How it is built | What it is for | What breaks without it |
|---|---|---|---|
| Embedding | A lookup table of shape $\lvert V\rvert \times d$ | Turns ids into vectors | The model has no input it can learn from |
| Positional encoding | A vector added per position, or a rotation of $q$ and $k$ | Tells the model the order | The input is treated as a set |
| Scaled dot-product attention | $\mathrm{softmax}(QK^\top/\sqrt{d_k})\,V$ | Mixes information across positions | Each position sees only itself |
| Multiple heads | $h$ attentions of size $d_k$, joined and multiplied by $W_O$ | Tracks several relations at once | One average must serve every relation |
| Mask | $-\infty$ added to forbidden scores | Hides the future and the padding | The model copies the answer in training |
| Feed-forward block | Two linear maps with a nonlinearity between them | Transforms each position and holds most weights | The stack loses most of its nonlinear power |
| Residual connection | $x + F(x)$ | Gives gradients a direct path | Deep stacks become very hard to train |
| Layer norm | Standardizes each token over its $d$ features | Keeps the scale steady | Training becomes unstable |
| Output layer | A linear map to scores, then a softmax | Makes the prediction | There is no distribution to train on |

**Order for 15 to 20 minutes:** Draw one pre-norm block with shapes. Write attention and justify the scale. Add heads, positions, layer norm and the feed-forward block. Close with where the model fits in the game ranker.

## 1. The whole architecture

**One breath:** A Transformer embeds tokens, adds positions, and applies $L$ identical blocks. Each block mixes across positions with attention and then transforms each position with a feed-forward network.

**Math:** For $X \in \mathbb{R}^{T \times d}$, a pre-norm block computes

$$
X' = X + \mathrm{MHA}(\mathrm{LN}(X)), \qquad Y = X' + \mathrm{FFN}(\mathrm{LN}(X')).
$$

The shape stays $T \times d$ from the first block to the last, so blocks can be stacked freely.

**Intuition:** Attention is the step where positions talk to each other. The feed-forward block is the step where each position thinks alone.

**Next follow-up:** Why did this design replace recurrent networks?

**Answer:** A recurrent network must process tokens in order, and information from far back passes through many steps. Attention connects any two positions in one step, and training handles all positions in parallel. The price is a cost that grows with $T^2$.

## 2. Token embeddings and the output layer

**One breath:** The embedding table maps each id to a learned vector. At the other end, a linear layer scores each vector against every id, and a softmax turns the scores into probabilities.

**Math:** With a table $E \in \mathbb{R}^{|V| \times d}$, a token id $x_t$ and a final state $y_t$,

$$
e_t = E_{x_t}, \qquad p(x_{t+1} = j \mid x_{\le t}) = \frac{\exp(y_t^\top E_j)}{\sum_{l=1}^{|V|} \exp(y_t^\top E_l)}.
$$

This form shares one table between the input and the output, which is called weight tying. It saves $|V| \cdot d$ weights.

**Intuition:** The final state is a guess at the embedding of the next item. The softmax asks which row of the table is closest in dot product.

**Next follow-up:** What changes when the ids are games and not words?

**Answer:** The catalog can be very large and it changes every day. I train with sampled negatives because the full softmax is expensive. I also add content features to the game vector, so a new game has a useful vector before anyone plays it.

## 3. Scaled dot-product attention from first principles

**One breath:** Attention is a soft dictionary lookup. Each query scores every key with a dot product, softmax turns the scores into weights, and the output is the weighted average of the values.

**Math:** Start with $Q = XW_Q$, $K = XW_K$ and $V = XW_V$. For one query $q$ with scores $s_j = q \cdot k_j$, choose the weights that favor high scores but keep some spread:

$$
\max_{p}\ \sum_j p_j s_j + \tau H(p) \quad \text{subject to} \quad \sum_j p_j = 1, \qquad H(p) = -\sum_j p_j \log p_j.
$$

The Lagrange condition is $s_j - \tau(\log p_j + 1) - \lambda = 0$, which gives

$$
p_j = \frac{e^{s_j/\tau}}{\sum_l e^{s_l/\tau}}.
$$

Setting $\tau = \sqrt{d_k}$ and stacking all queries gives

$$
\mathrm{Attention}(Q,K,V) = \mathrm{softmax}\!\left(\frac{QK^\top}{\sqrt{d_k}}\right)V.
$$

The softmax runs over the key axis, so each row sums to 1.

**Why softmax:** The weights are positive, they sum to 1, and they are differentiable everywhere. The largest scores dominate, and adding a constant to every score changes nothing. A masked score of $-\infty$ gives a weight of exactly 0.

**Intuition:** The query says what a position is looking for. The key says what a position offers, and the value is the content that it hands over.

**Without it:** Each position would see only its own token, and the model could not use context.

**Next follow-up:** What does attention cost?

**Answer:** The scores and averages take $O(T^2 d)$ time, and the projections add $O(Td^2)$. A direct implementation stores $O(hT^2)$ attention weights. The $T^2$ term dominates at long context.

## 4. Why divide by the square root of $d_k$

**One breath:** The variance of a dot product grows linearly with $d_k$. Large scores push the softmax toward a one-hot output, where its gradient is close to zero. Dividing by $\sqrt{d_k}$ brings the variance back to 1.

**Math:** Let the entries of $q$ and $k$ be independent with mean 0 and variance 1. Each product $q_i k_i$ has mean 0 and variance 1, so

$$
\mathrm{Var}(q \cdot k) = \sum_{i=1}^{d_k} \mathrm{Var}(q_i k_i) = d_k, \qquad \mathrm{Var}\!\left(\frac{q \cdot k}{\sqrt{d_k}}\right) = 1.
$$

The softmax Jacobian is

$$
\frac{\partial p_i}{\partial s_j} = p_i(\delta_{ij} - p_j).
$$

Every entry goes to 0 when $p$ approaches a one-hot vector.

**Numeric check:** A local PyTorch simulation drew 20,000 random queries with 16 keys each. The last two columns average over the queries. A new seed changes these values by a few percent at most.

| $d_k$ | Scores | Variance | Largest weight | Jacobian trace |
|---|---|---|---|---|
| 8 | raw | 7.95 | 0.562 | 0.573 |
| 64 | raw | 64.05 | 0.846 | 0.219 |
| 512 | raw | 512.86 | 0.945 | 0.079 |
| 512 | scaled | 0.99 | 0.247 | 0.868 |

**Intuition:** The divisor is a temperature that keeps the starting attention pattern soft enough to learn from.

**Next follow-up:** Why not divide by $d_k$?

**Answer:** The variance would become $1/d_k$. The scores would be nearly equal, and attention would start as a plain average. The independence assumption holds only near initialization. After training, the model can learn larger scores when it needs sharp attention.

## 5. Multiple heads

**One breath:** One head produces one weighted average per query, so different relations get blended. Several heads run separate attention patterns in smaller subspaces at the same total parameter count.

**Math:**

$$
\mathrm{head}_i = \mathrm{Attention}(XW_Q^{(i)}, XW_K^{(i)}, XW_V^{(i)}), \qquad \mathrm{MHA}(X) = \mathrm{Concat}(\mathrm{head}_1,\dots,\mathrm{head}_h)\,W_O.
$$

With $d_k = d/h$, the parameter count does not depend on $h$:

$$
3 \cdot h \cdot d \cdot \frac{d}{h} + d^2 = 4d^2.
$$

For $d = 32$, both one head and four heads give 4,096 weights.

**Head size trade-off:** The score matrix $Q_iK_i^\top$ has rank at most $d_k$. Very small heads can express only simple patterns. A few very large heads give fewer separate patterns. The multiply count stays about the same, but a direct implementation stores $hT^2$ weights, so more heads need more memory for the attention map.

**Intuition:** One head might track the previous token while another links a pronoun to its noun. A single softmax would have to average the two patterns.

**Next follow-up:** Are all heads useful?

**Answer:** No. Published pruning studies removed many heads after training with a small loss in quality. Heads still help during training, and their redundancy is one reason that sharing key and value heads works.

## 6. Self-attention and cross-attention

**One breath:** In self-attention, the queries, keys and values all come from the same sequence. In cross-attention, the queries come from one sequence and the keys and values come from another.

**Math:** With decoder states $Y \in \mathbb{R}^{T_y \times d}$ and encoder states $X \in \mathbb{R}^{T_x \times d}$,

$$
\text{self: } Q=YW_Q,\ K=YW_K,\ V=YW_V \qquad \text{cross: } Q=YW_Q,\ K=XW_K,\ V=XW_V.
$$

The cross-attention weight matrix has shape $T_y \times T_x$, so it need not be square.

**Intuition:** Self-attention lets a sentence read itself. Cross-attention lets the output read the input.

**Next follow-up:** Which mask does cross-attention need, and how is it cached?

**Answer:** It needs only the source padding mask, because the whole source is already known. The encoder keys and values are computed once and reused at every decoding step.

## 7. Masks

**One breath:** A mask sets forbidden scores to $-\infty$ before the softmax, so their weights become exactly 0. The causal mask hides the future, and the padding mask hides filler tokens along the key axis.

**Math:**

$$
A = \mathrm{softmax}\!\left(\frac{QK^\top}{\sqrt{d_k}} + M\right), \qquad M_{ij} = \begin{cases} 0 & j \le i \text{ and } j \text{ is a real token} \\ -\infty & \text{otherwise.} \end{cases}
$$

The condition $j \le i$ includes the diagonal, so each position attends to itself. A strict $j < i$ is the most common mask bug. It also leaves row 0 with no allowed key, and the softmax then returns NaN.

| Location | Causal mask | Padding mask |
|---|---|---|
| Encoder self-attention | No | Source |
| Decoder self-attention | Yes | Target |
| Cross-attention | No | Source |

**Intuition:** Training scores every position in parallel. Without the causal mask, position $t$ could copy the answer at $t+1$.

**Next follow-up:** Why not set the weights to zero after the softmax?

**Answer:** The remaining weights would no longer sum to 1. The hidden tokens would also have changed the denominator, so information about the future would still leak.

**Second follow-up:** What changes when several documents share one packed training sequence?

**Answer:** The causal mask becomes block-diagonal, so a document cannot attend to its neighbor. Position indices usually restart for each document as well.

## 8. Positional encoding

**One breath:** Attention alone ignores order, because permuting the inputs only permutes the outputs. Positional encoding adds the order back. The original method adds a fixed vector of sines and cosines to each token.

**Why it is needed:** For any permutation matrix $P$ and unmasked self-attention,

$$
\mathrm{Attn}(PX) = P\,\mathrm{Attn}(X).
$$

A causal mask breaks this symmetry in part, but the model still gets only a weak position signal.

**Math:** For position $m$ and pair $i = 0, \dots, d/2 - 1$,

$$
PE_{m,2i} = \sin(m\omega_i), \qquad PE_{m,2i+1} = \cos(m\omega_i), \qquad \omega_i = 10000^{-2i/d}.
$$

**Why sines and cosines:** A shift by $k$ positions is a rotation that does not depend on $m$:

$$
\begin{pmatrix} \sin((m+k)\omega_i) \\ \cos((m+k)\omega_i) \end{pmatrix} =
\begin{pmatrix} \cos k\omega_i & \sin k\omega_i \\ -\sin k\omega_i & \cos k\omega_i \end{pmatrix}
\begin{pmatrix} \sin m\omega_i \\ \cos m\omega_i \end{pmatrix}.
$$

It also follows that $PE_m^\top PE_n = \sum_i \cos((m-n)\omega_i)$, so the similarity of two positions depends only on their distance.

**Intuition:** Each pair is a clock hand with its own speed. Fast hands separate neighbors, and slow hands separate distant positions.

**Next follow-up:** How do the other position methods compare?

**Answer:**

| Method | Where it acts | Learned weights | Behavior past the trained range |
|---|---|---|---|
| Sinusoidal | Added to the embeddings | None | It is defined, but quality usually falls |
| Learned absolute | Added to the embeddings | $T_{\max} \cdot d$ | No vector exists for new positions |
| RoPE | Rotates $q$ and $k$ in every layer | None | It is defined, but quality falls without scaling |
| ALiBi | Subtracts a penalty from the score that grows with distance | None | It was designed to extrapolate and favors nearby tokens |

**Second follow-up:** What does RoPE do, and why is it popular?

**Answer:** RoPE rotates each pair of query and key features by an angle proportional to the position. With $R_m$ as the rotation for position $m$,

$$
(R_m q)^\top (R_n k) = q^\top R_{n-m}\, k.
$$

For fixed $q$ and $k$, the score depends on position only through the offset $n - m$. RoPE adds no weights, and it leaves the values free of position information.

**Third follow-up:** What is a good position signal for a play history?

**Answer:** The order of plays matters, but so does time. Two plays an hour apart differ from two plays a month apart. I would encode the order and also add a bucketed time gap as an embedding.

## 9. Layer normalization

**One breath:** Layer norm takes one token vector, subtracts the mean of its features and divides by their standard deviation. A learned gain and shift follow. It keeps every token at a steady scale, so deep stacks train smoothly.

**Math:** For one token $x \in \mathbb{R}^d$,

$$
\mu = \frac{1}{d}\sum_{i=1}^{d} x_i, \qquad \sigma^2 = \frac{1}{d}\sum_{i=1}^{d}(x_i - \mu)^2, \qquad \mathrm{LN}(x) = \gamma \odot \frac{x - \mu}{\sqrt{\sigma^2 + \epsilon}} + \beta.
$$

The gain $\gamma$ and the shift $\beta$ have $d$ weights each. When $\epsilon$ is negligible, $\mathrm{LN}(ax + b) = \mathrm{LN}(x)$ for any $a > 0$, so the result ignores the scale of the input.

**Check by hand:** The input $[1, 2, 3, 6]$ has mean 3 and variance 3.5. The output is about $[-1.069, -0.535, 0, 1.604]$.

**Intuition:** Each token gets its own volume control. No sublayer has to cope with an input that is suddenly ten times louder.

**Next follow-up:** Why not batch norm?

**Answer:**

| Question | Batch norm | Layer norm |
|---|---|---|
| Which axis gives the statistics? | The batch, for each feature | The features, for each token |
| Does it depend on other examples? | Yes | No |
| Does it act the same in training and inference? | No, because inference uses running averages | Yes |
| Do padding and varying lengths cause trouble? | Yes | No |

Sequences have different lengths, and decoding often runs with one sequence at a time. Batch statistics are unreliable in both cases.

**Second follow-up:** What is RMSNorm?

**Answer:** It divides by the root mean square and skips the mean and the shift:

$$
\mathrm{RMSNorm}(x) = \gamma \odot \frac{x}{\sqrt{\frac{1}{d}\sum_i x_i^2 + \epsilon}}.
$$

It is a little cheaper, and it works about as well in practice. Many current language models use it.

## 10. Residual connections and the place of the norm

**One breath:** A residual connection adds the input of a sublayer to its output, so each sublayer learns a correction. Pre-norm puts the norm inside the branch and keeps the main path clean. Post-norm puts it on the main path.

**Math:**

$$
\text{pre-norm: } x_{l+1} = x_l + F_l(\mathrm{LN}(x_l)) \qquad \text{post-norm: } x_{l+1} = \mathrm{LN}(x_l + F_l(x_l)).
$$

Unrolling the pre-norm form with $N$ sublayers gives

$$
x_N = x_0 + \sum_{l=0}^{N-1} F_l(\mathrm{LN}(x_l)), \qquad \frac{\partial x_N}{\partial x_0} = I + \frac{\partial}{\partial x_0}\sum_{l=0}^{N-1} F_l(\mathrm{LN}(x_l)).
$$

The identity term gives the gradient a direct path from the loss to the first layer.

**Intuition:** The main path is a shared notebook. Each sublayer reads it and adds a note, and nobody rewrites the whole page.

**Next follow-up:** Which one do you choose?

**Answer:** I choose pre-norm for a deep model, because it trains stably and depends less on careful learning rate warmup. It needs one more norm after the last block, because the main path is never normalized. Post-norm can match or beat it in shallow models, but it is harder to train when the stack is deep.

**Second follow-up:** Why must every sublayer output have width $d$?

**Answer:** The sum $x + F(x)$ needs equal shapes. This is one reason that $W_O$ and the second feed-forward map both return to width $d$.

## 11. The feed-forward block

**One breath:** The feed-forward block is a two-layer network applied to each position separately with the same weights. It widens the vector, applies a nonlinearity and projects back. It adds nonlinear processing and holds about two thirds of the weights in a standard block.

**Math:**

$$
\mathrm{FFN}(x) = W_2\,\phi(W_1 x + b_1) + b_2, \qquad W_1 \in \mathbb{R}^{d_{ff} \times d},\quad W_2 \in \mathbb{R}^{d \times d_{ff}}.
$$

The usual width is $d_{ff} = 4d$. Without biases, the block has $8d^2$ feed-forward weights and $4d^2$ attention weights, so the feed-forward share is

$$
\frac{8d^2}{8d^2 + 4d^2} = \frac{2}{3}.
$$

**Why attention is not enough:** For fixed attention weights, the output is a linear function of the values. The softmax is nonlinear, but it only chooses how to average. The feed-forward block gives each position a real nonlinear transformation.

**Intuition:** Attention gathers the notes, and the feed-forward block reads them. One useful view treats each row of $W_1$ as a pattern detector and each column of $W_2$ as what to write when the pattern appears.

**Next follow-up:** Which activation do you use?

**Answer:** The original design uses ReLU, and BERT and GPT-2 use GELU. Many current models use SwiGLU, which multiplies two projections:

$$
\mathrm{SwiGLU}(x) = W_2\left(\mathrm{SiLU}(W_1 x) \odot W_3 x\right).
$$

It has three matrices, so the width is usually cut to about $\frac{8}{3}d$ to keep the weight count the same.

**Second follow-up:** How does a mixture of experts change this block?

**Answer:** It replaces one feed-forward block with several experts and a small router. Each token uses only a few experts, so capacity grows much faster than compute per token. The new problems are load balance across experts and communication between devices.

## 12. Encoder, decoder and model families

**One breath:** An encoder reads the whole input in both directions and returns a representation. A decoder reads only the past and generates one token at a time. I use both when a separate input must be turned into a separate output.

| Design | Self-attention | Usual training goal | Good fit | Families |
|---|---|---|---|---|
| Encoder-only | Bidirectional | Masked tokens | Classification, tagging, embeddings, reranking | BERT, RoBERTa, DeBERTa, ModernBERT |
| Decoder-only | Causal | Next token | Generation, chat, code, in-context learning | GPT, Llama, Mistral, Qwen, DeepSeek |
| Encoder-decoder | Bidirectional, then causal plus cross-attention | Sequence to sequence | Translation, summarization, speech to text | T5, BART, Whisper |

**Math:** The encoder models a masked token from both sides, and the decoder factorizes the joint probability:

$$
\text{encoder: } p(x_i \mid x_{\setminus i}) \qquad \text{decoder: } p(x_{1:T}) = \prod_{t=1}^{T} p(x_t \mid x_{<t}).
$$

**Intuition:** An encoder can use the end of a sentence to understand its start. A decoder cannot, because the end does not exist yet during generation.

**Next follow-up:** Why did decoder-only models become the default for language models?

**Answer:** One next-token objective trains on every position of unlabeled text. Prompting turns most tasks into generation, and the KV cache makes serving simple. An encoder is still the cheaper choice for a high-volume classifier or retriever, because it needs one forward pass and can be small.

## 13. Weights and cost of one block

**One breath:** Attention has $4d^2$ weights and the feed-forward block has $8d^2$. Compute has one part that grows linearly with $T$ and one that grows with $T^2$, so long sequences are limited by attention.

**Math:** The multiply-add count for one block and one sequence is about

$$
\underbrace{4Td^2}_{\text{projections}} + \underbrace{2T^2 d}_{\text{scores and averages}} + \underbrace{8Td^2}_{\text{feed-forward}}.
$$

The quadratic part passes the rest when $2T^2 d > 12Td^2$, which means $T > 6d$. The attention map passes the token vectors in memory much sooner, because it stores $hT^2$ numbers and one layer output stores $Td$.

**Worked count:** Take $d = 512$, $h = 8$ and $d_{ff} = 2048$ with biases.

| Part | Formula | Weights |
|---|---|---|
| Attention | $4(d^2 + d)$ | 1,050,624 |
| Feed-forward | $2 d\, d_{ff} + d_{ff} + d$ | 2,099,712 |
| Two layer norms | $4d$ | 2,048 |
| Total | | 3,152,384 |

**Intuition:** The weights do not depend on the sequence length. Only the work and the activation memory do.

**Next follow-up:** What do you change for long sequences?

**Answer:** I first ask which resource runs out.

- **Attention memory in training:** Flash Attention computes the exact result in small tiles and never stores the $T \times T$ map. The time stays quadratic.
- **Repeated work in decoding:** A KV cache stores past keys and values. Attention work for a new token falls from $O(T^2 d)$ to $O(Td)$ per layer, and the cache uses memory.
- **Cache memory:** Grouped-query attention shares key and value heads between query heads, so the cache shrinks.
- **Quadratic time:** A sliding window or sparse attention lowers the work, but it changes the result.
- **Recommender histories:** I would keep the recent plays in full and summarize or retrieve from the older ones.

## 14. Where a Transformer fits in a game recommender

**One breath:** A play history is a sequence, so a Transformer can read it the way a language model reads text. I use it as the user encoder for retrieval, or as a feature extractor inside the ranker.

**Three uses:**

| Use | Input | Output | Mask |
|---|---|---|---|
| Next-game model for retrieval | Past games with time and playtime | A user vector to match with game vectors | Causal |
| History features for the ranker | Past games plus the candidate game | A vector that joins the other features | Padding only |
| List re-ranking | The top games as a set | New scores that see the whole list | Padding only |

**Math:** The user vector $u_t$ is the last hidden state, and the next-game loss over sampled candidates $S_t$ is

$$
\mathcal{L} = -\sum_t \log \frac{\exp(u_t^\top g_{x_{t+1}})}{\sum_{j \in S_t \cup \{x_{t+1}\}} \exp(u_t^\top g_j)}.
$$

**Intuition:** Attention weights show which past plays matter for the next choice. A user with both racing and roleplay sessions does not get one blurred average of the two.

**Next follow-up:** Does the re-ranker need positional encoding?

**Answer:** It depends on what the position means. If the input is a plain set of candidates, no position is needed, and the lack of order is an advantage. If the first-pass rank carries information, I add it as a feature.

**Second follow-up:** Can you encode the user once and score many candidates?

**Answer:** Yes for retrieval, because the user vector does not depend on the candidate. No for a ranker that puts the candidate inside the sequence. That ranker runs only on a few hundred candidates, so the cost stays bounded.

## 15. Follow-up: a model for each stage

**One breath:** Retrieval must search the whole catalog quickly, so I use two towers and a nearest neighbor index. Ranking sees few candidates, so it can use a heavier model with features that cross the user and the game.

| Stage | Model | Labels | Loss | Offline metric |
|---|---|---|---|---|
| Retrieval | Two towers, with a Transformer over the play history in the user tower | Games that the user went on to play well | Softmax with in-batch negatives | Recall at K |
| Ranking | A multi-task network over user, game, context and crossed features | Click, play, long play, return | Weighted sum of one loss per task | AUC, log loss, NDCG |
| Re-ranking | Rules or a small list model | Behavior on the whole list | A list loss, or a tuned rule | NDCG plus diversity |

**Math:** In-batch negatives appear in proportion to popularity, so popular games get punished too often. The correction subtracts the log of the sampling probability $Q(j)$:

$$
s'(u, j) = s(u, j) - \log Q(j).
$$

**Intuition:** Retrieval asks which games could fit. Ranking asks which of them fits best right now.

**Next follow-up:** Why not train the ranker on random negatives?

**Answer:** The ranker sees only games that passed retrieval, and random games are far too easy. I train it on games that were really shown, with position as a training feature to reduce position bias.

## 16. Follow-up: new games and users with few plays

**One breath:** An id vector needs interactions, so for cold items I rely on content and exploration. For cold users I rely on context, popularity and a quick reaction to the first plays.

- **New game:** The game tower uses genre, text, images and creator history next to the id. I drop the id at random in training, so the tower learns to work without it.
- **Exploration:** A small share of slots goes to new games, with a bandit rule such as Thompson sampling. The logs then hold some data on every new game, and logged show probabilities let me correct the remaining bias.
- **New user:** I start with popular games by region, device and age group, plus what friends play when the user has friends.
- **Few plays:** The Transformer accepts a short history with a padding mask, so the model needs no separate path.

**Math:** A shrunken average stops one lucky session from dominating. With $n$ plays, a game mean $\bar y$, a global mean $\mu_0$ and a prior strength $\kappa$,

$$
\hat y = \frac{n\,\bar y + \kappa\,\mu_0}{n + \kappa}.
$$

**Intuition:** The estimate starts at the average of all games and moves toward the game's own data as plays arrive.

**Next follow-up:** How do you check that cold start works?

**Answer:** I report metrics by game age and by user history length. An overall metric hides this group, because heavy users and old games dominate it.

## 17. Follow-up: the training objective and the loss

**One breath:** The product goal is lasting enjoyment, which I cannot train on directly. I train on several signals that stand for it, give each one its own loss, and combine the predictions in a tuned score.

**Math:** With a play label $c$, a playtime $y$ in minutes, predictions $\hat c$ and $\hat r$, and task weights $w$,

$$
\mathcal{L} = w_1\,\mathrm{BCE}(c, \hat c) + w_2\, c\,\big(\log(1+y) - \hat r\big)^2 + \dots
$$

The playtime term counts only when the user played. The logarithm stops a few very long sessions from controlling the gradient. Turning $\hat r$ back into minutes with an exponential gives roughly the median and not the mean. Entry q046 uses a log-normal loss that corrects this.

**Intuition:** Clicks reward a good thumbnail. Playtime and next-day return reward a good game, so the score needs both kinds.

**Next follow-up:** How do you choose the weights?

**Answer:** The loss weights balance learning, and I tune them on validation metrics for each task. The weights in the final score are a product choice, so I set them with online A/B tests and watch safety and retention as guardrails.

## 18. Code drill

This program implements the five named parts, a block and a small next-item model. It ran locally with PyTorch 2.12.1 and printed `all checks passed, loss 4.02 -> 0.0042`. The checks compare attention, layer norm and both block types with the PyTorch versions. They also confirm the permutation property, the position table, the weight count, the causal mask and that the model can overfit one batch.

```python
import math
import torch
import torch.nn as nn
import torch.nn.functional as F

def attention(q, k, v, mask=None):
    """q: (B, H, Tq, D), k and v: (B, H, Tk, D). mask is True where attention is allowed."""
    scores = q @ k.transpose(-2, -1) / math.sqrt(q.size(-1))     # (B, H, Tq, Tk)
    if mask is not None:
        scores = scores.masked_fill(~mask, float("-inf"))
    return scores.softmax(dim=-1) @ v                            # (B, H, Tq, D)

class MultiHeadAttention(nn.Module):
    def __init__(self, d, h):
        super().__init__()
        assert d % h == 0
        self.h, self.dk = h, d // h
        self.wq, self.wk, self.wv, self.wo = (nn.Linear(d, d) for _ in range(4))

    def forward(self, x, context=None, mask=None):
        context = x if context is None else context              # a context gives cross-attention
        B, T, d = x.shape

        def split(t):                                            # (B, T, d) -> (B, H, T, dk)
            return t.view(B, -1, self.h, self.dk).transpose(1, 2)

        y = attention(split(self.wq(x)), split(self.wk(context)), split(self.wv(context)), mask)
        return self.wo(y.transpose(1, 2).reshape(B, T, d))       # join the heads, then mix them

def sinusoidal(T, d, base=10000.0):
    """Return the (T, d) table that is added to the token vectors. d must be even."""
    pos = torch.arange(T, dtype=torch.get_default_dtype())[:, None]
    freq = base ** (-torch.arange(0, d, 2, dtype=pos.dtype) / d)
    pe = torch.zeros(T, d)
    pe[:, 0::2] = torch.sin(pos * freq)
    pe[:, 1::2] = torch.cos(pos * freq)
    return pe

class LayerNorm(nn.Module):
    def __init__(self, d, eps=1e-5):
        super().__init__()
        self.gain, self.shift, self.eps = nn.Parameter(torch.ones(d)), nn.Parameter(torch.zeros(d)), eps

    def forward(self, x):                                        # statistics of each token alone
        mean = x.mean(-1, keepdim=True)
        var = x.var(-1, keepdim=True, unbiased=False)            # divide by d, not d - 1
        return self.gain * (x - mean) / torch.sqrt(var + self.eps) + self.shift

class FeedForward(nn.Module):
    def __init__(self, d, d_ff):
        super().__init__()
        self.up, self.down = nn.Linear(d, d_ff), nn.Linear(d_ff, d)

    def forward(self, x):                                        # the same weights at every position
        return self.down(F.relu(self.up(x)))

class Block(nn.Module):
    def __init__(self, d, h, d_ff, pre_norm=True):
        super().__init__()
        self.attn, self.ffn = MultiHeadAttention(d, h), FeedForward(d, d_ff)
        self.n1, self.n2, self.pre_norm = LayerNorm(d), LayerNorm(d), pre_norm

    def forward(self, x, mask=None):
        if self.pre_norm:
            x = x + self.attn(self.n1(x), mask=mask)
            return x + self.ffn(self.n2(x))
        x = self.n1(x + self.attn(x, mask=mask))
        return self.n2(x + self.ffn(x))

class NextItemModel(nn.Module):
    """A causal Transformer over item ids. The output layer shares the embedding table."""

    def __init__(self, n_items, d, h, d_ff, layers):
        super().__init__()
        self.emb = nn.Embedding(n_items, d)
        nn.init.normal_(self.emb.weight, std=d ** -0.5)
        self.blocks = nn.ModuleList(Block(d, h, d_ff) for _ in range(layers))
        self.final = LayerNorm(d)
        self.scale = math.sqrt(d)

    def forward(self, ids):                                      # (B, T) -> (B, T, n_items)
        T = ids.size(1)
        x = self.emb(ids) * self.scale + sinusoidal(T, self.emb.embedding_dim)
        causal = torch.ones(T, T, dtype=torch.bool).tril()
        for block in self.blocks:
            x = block(x, causal)
        return self.final(x) @ self.emb.weight.T

if __name__ == "__main__":
    torch.set_default_dtype(torch.float64)
    torch.manual_seed(0)
    q, k, v = (torch.randn(2, 4, 6, 8) for _ in range(3))
    tril = torch.ones(6, 6, dtype=torch.bool).tril()
    assert torch.allclose(attention(q, k, v, tril), F.scaled_dot_product_attention(q, k, v, attn_mask=tril))

    x = torch.randn(2, 6, 32) * 3 + 1
    assert torch.allclose(LayerNorm(32)(x), nn.LayerNorm(32)(x))

    mha, perm = MultiHeadAttention(32, 4), torch.randperm(6)     # no mask and no positions
    assert torch.allclose(mha(x[:, perm]), mha(x)[:, perm])      # order is invisible to attention

    # Position table: row 0, one entry by hand, and dot products that depend only on distance.
    pe = sinusoidal(9, 4)
    assert torch.allclose(pe[0], torch.tensor([0.0, 1.0, 0.0, 1.0]))
    assert math.isclose(pe[3, 2].item(), math.sin(3 / 100))
    gram = pe @ pe.T
    assert torch.allclose(gram[1:, 1:], gram[:-1, :-1])

    # Copy our weights into the PyTorch layer and compare the outputs, post-norm and pre-norm.
    for pre in (False, True):
        ours = Block(32, 4, 64, pre_norm=pre)
        ref = nn.TransformerEncoderLayer(32, 4, 64, dropout=0.0, batch_first=True, norm_first=pre)
        a = ours.attn
        with torch.no_grad():
            ref.self_attn.in_proj_weight.copy_(torch.cat([a.wq.weight, a.wk.weight, a.wv.weight]))
            ref.self_attn.in_proj_bias.copy_(torch.cat([a.wq.bias, a.wk.bias, a.wv.bias]))
            ref.self_attn.out_proj.load_state_dict(a.wo.state_dict())
            ref.linear1.load_state_dict(ours.ffn.up.state_dict())
            ref.linear2.load_state_dict(ours.ffn.down.state_dict())
        assert torch.allclose(ours(x), ref(x))
    assert sum(p.numel() for p in Block(512, 8, 2048).parameters()) == 3_152_384

    # Overfit one batch: the next id is the current id plus the one before it, modulo 11.
    ids = torch.randint(0, 11, (16, 12))
    for t in range(2, 12):
        ids[:, t] = (ids[:, t - 1] + ids[:, t - 2]) % 11
    model = NextItemModel(11, 32, 4, 64, layers=2)
    changed = ids.clone()
    changed[:, 7:] = (changed[:, 7:] + 1) % 11                   # edit only the future
    assert torch.allclose(model(changed)[:, :7], model(ids)[:, :7])
    opt = torch.optim.AdamW(model.parameters(), lr=3e-3)
    for step in range(300):
        logits = model(ids[:, :-1])[:, 1:]                       # positions that have two known ids
        loss = F.cross_entropy(logits.reshape(-1, 11), ids[:, 2:].reshape(-1))
        first = loss.item() if step == 0 else first
        opt.zero_grad()
        loss.backward()
        opt.step()
    assert loss.item() < 0.05 < first
    print(f"all checks passed, loss {first:.2f} -> {loss.item():.4f}")
```

**Order for 15 minutes:** Write `attention` first, then `MultiHeadAttention`. Add `LayerNorm`, `FeedForward` and `Block`. Write `sinusoidal` last, because it stands alone.

**Points to say aloud:**

- `transpose` comes after `view`, because a direct `view` to `(B, H, T, dk)` would mix tokens with heads.
- The output needs `reshape`, or `contiguous` followed by `view`, because the transposed tensor is not contiguous.
- Layer norm uses the variance that divides by $d$, so `unbiased=False` matters when you compare with PyTorch.
- The embedding is multiplied by $\sqrt{d}$, so the position vectors do not drown it.

## 20. Rapid fire

1. **What is the shape of the attention weights?** They have shape $(B, h, T_q, T_k)$, and each row over $T_k$ sums to 1.
2. **Over which axis does the softmax run?** It runs over the keys, which are the last axis.
3. **Which parts mix information across positions?** Only attention does. The feed-forward block, the norm and the residual all act on one position at a time.
4. **Does the weight count depend on the sequence length?** No, unless the model uses learned position embeddings.
5. **Do more heads add weights?** No. The head size shrinks to $d/h$, so the total stays $4d^2$.
6. **What does $W_O$ do?** It mixes the outputs of the heads back into one vector.
7. **Why are $W_Q$ and $W_K$ separate?** A shared matrix would make the raw scores symmetric. Token $i$ would then score $j$ exactly as $j$ scores $i$.
8. **Why have a separate $W_V$?** The features that decide a match differ from the content that should be passed on.
9. **Why use dot products and not additive attention?** Dot products run as one fast matrix multiplication. Additive attention uses a small network for each pair.
10. **What happens if every key in a row is masked?** The softmax returns NaN, so at least one key must stay allowed.
11. **Why does the causal mask keep the diagonal?** Position $t$ predicts token $t+1$, so it may see token $t$.
12. **Can we add positions and not concatenate them?** Yes. The model can learn to keep them in nearly separate directions, and the width does not grow.
13. **How many weights does one layer norm have?** It has $2d$, a gain and a shift for each feature.
14. **Does layer norm use other tokens?** No. It uses the features of one token only.
15. **Why does pre-norm need a final norm?** The main path is never normalized, so its scale grows with depth.
16. **Is the feed-forward block a convolution?** It equals two convolutions with kernel size 1 and a nonlinearity between them.
17. **Where does dropout go?** The original design applies it to each sublayer output before the sum and to the embeddings plus positions. Many code versions also apply it to the attention weights.
18. **Why use learning rate warmup?** Early Adam statistics are noisy, and small first steps prevent unstable updates.
19. **What is teacher forcing?** Training feeds the true previous tokens, so all positions are scored in one pass.
20. **What is label smoothing?** It moves a little probability from the true class to the others, so the model becomes less overconfident.
21. **Do attention weights explain a prediction?** Only in part. They show where the model read from, and the residual path and later layers also shape the output.
22. **How do you initialize the last layer of each branch?** Many models scale it down with depth, so each block starts close to the identity.
23. **When is a Transformer the wrong choice?** It is a poor choice with little data, a tight latency limit or plain tabular features. A boosted tree or a small network is a better first baseline there.
24. **How do you test your own block?** Compare it with a library version using the same weights, change a future token to test the mask, and overfit one batch.

## 21. Mistakes to avoid

- Do not only list part names. Give the construction and the purpose of each one.
- Do not say that $\sqrt{d_k}$ is only for numerical stability. Give the variance argument and the gradient argument.
- Do not say that heads add weights. The gain comes from separate attention patterns.
- Do not say that layer norm averages over the batch or over the sequence.
- Do not skip the feed-forward block. It holds most of the weights.
- Do not spend the whole hour here. The round also needs serving and monitoring for the ranking pipeline, even if you only name them.

**Related entries:** q046 covers the full game recommendation design, and q047 covers game genre classification.
