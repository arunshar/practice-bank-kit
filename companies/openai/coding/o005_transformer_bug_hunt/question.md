# o005: Transformer bug hunt, with a classifier or KV cache follow-up

**Kind:** coding | **Topic:** attention and Transformers | **Roles:** MLE, RS, RE | **Level:** untagged | **Round:** tech screen and onsite coding, 60 minutes | **Reported:** Oct 2026 | **Mentions:** 15 linked discussions, and 3 in the trend report for August to October 2026 | **Difficulty:** medium | **Frequency:** high

**Source:** a reported OpenAI interview (Oct 2026). The source describes the task, the kinds of bugs and the two follow-ups. It does not show the starter code or the tests. The two drill files, the names, the signatures and all the examples in this folder are mine.

## Problem

You receive a small Transformer that almost works, together with a training script and tests. About four bugs are planted in it. Find and fix them so that the training loss converges and the outputs are correct. Say why each defect is a bug, and what your fix changes in the behavior of the model.

The model is a decoder-only Transformer that predicts the next token at every position:

1. Each token id and each position picks a learned vector, and the model adds the two.
2. Each block applies `x = x + attention(norm(x))`, then `x = x + network(norm(x))`. The network is linear, ReLU, linear, and its middle width is four times the outer width.
3. A last norm and a linear head turn each vector into one score per vocabulary token.
4. A token may use itself and the tokens before it. It must never use a later token.

**How to drill:** The interview uses PyTorch. PyTorch is not needed here, because each drill file starts with a small NumPy stand-in for it that contains no planted bug.

- `starter_buggy.py` is the main drill. Copy it over `exercise.py`, run `practicebank test o005`, and repair Part 2 of the file.
- `starter_buggy_2.py` is a second set with quieter bugs.
- The base problem is done when the test classes `TestBaseExamples`, `TestBaseModel` and `TestBaseTraining` pass. `TestClassifier` and `TestCache` belong to the follow-ups.
- The generated blank `exercise.py` asks for the whole file, including the stand-in. Use it only when you want to write everything from memory.

**API that the tests use:**

| Name | Meaning |
|---|---|
| `Config(vocab_size, block_size, n_layer=2, n_head=2, n_embd=16, dropout=0.0, seed=0)` | the sizes, where `block_size` is the largest number of positions |
| `GPT(config).forward(tokens)` | takes ids `[B, T]` and returns scores `[B, T, V]` as a `Tensor` |
| `causal_mask(new_tokens, past_length=0)` | a Boolean array, True where a query row may look at a key column |
| `cross_entropy(logits, targets)` | the mean negative log probability of the targets, with the natural logarithm |
| `Adam(parameters, lr=1e-2)` | the optimizer, with `zero_grad()` and `step()` |
| `train_step(model, optimizer, x, y)` | one update, which returns the loss from before the update |

`named_parameters()` returns a dictionary. Its keys are `tok_emb`, `pos_emb`, `ln_f.*`, `head.*`, and for block `i` the keys `blocks.i.ln1.*`, `blocks.i.attn.query.*`, `blocks.i.attn.key.*`, `blocks.i.attn.value.*`, `blocks.i.attn.proj.*`, `blocks.i.ln2.*`, `blocks.i.up.*` and `blocks.i.down.*`. The star stands for `weight` or `bias`. A `Linear` layer computes `x @ weight + bias`, so its weight has shape `[inputs, outputs]`. This is the transpose of the PyTorch layout.

## Examples

The source gives no example. All of these are mine.

**Example 1, the loss of equal scores:** With `V = 4` and all scores equal to 0, every token has probability `1/4`. The loss is `ln 4`, which is about `1.3863`, for any targets.

**Example 2, who may look at whom:** `causal_mask(3)` is

| | key 0 | key 1 | key 2 |
|---|---|---|---|
| query 0 | True | False | False |
| query 1 | True | True | False |
| query 2 | True | True | True |

**Example 3, the training check:** Train `GPT(Config(vocab_size=4, block_size=8))` with `Adam` and `lr=1e-2` on the single sequence `1 1 1 2 2 2 3 3 3`. The input is the first eight tokens, and the target is the last eight. The first loss is within `0.1` of `ln 4`. After 151 steps the loss is below `0.02`, and the best-scored token equals the target at every position.

## Constraints

- The source states no numeric limits. The round is 60 minutes for the bugs and one follow-up.
- `n_embd` is a multiple of `n_head`, and `1 <= T <= block_size`.
- Token ids and targets are integers in `0 .. V - 1`.
- A repaired model gives the same result as a plain loop over tokens and heads, within `1e-9` in float64.

## Variants

1. **The marked version:** Reports from after April 2026 say that comments in the file point at the sections to fix. One account by location puts two bugs in self-attention, one in the setup of the positional embedding and one in the loss function. The candidate still has to explain each one.
2. **Quieter bugs:** Other reports describe an operation over the wrong axis, a missing scale factor and one-character typos. One candidate lost the rest of the round to a single wrong variable name. `starter_buggy_2.py` drills this kind.
3. **KV cache from scratch:** The candidate fixes 4 to 5 planted bugs and then writes the cache with no skeleton. The task is follow-up B below.

## Follow-ups

The source says that the interviewer picks one of the first two.

1. **Follow-up A, a classifier:** Turn the model into a classifier. Replace the final head, and change the prediction and the loss. Some interviewers want the mean over the tokens before the final scores. A common request is a binary classifier that says whether a number is odd or even.
   - `encode_number(number, width)` returns the decimal digits with zeros in front. My example 5 is `encode_number(47, 3) = [0, 4, 7]`.
   - `GPTClassifier(config, n_classes=2, pool="mean")` has `forward(tokens, lengths=None)`, which returns scores `[B, n_classes]`, and `predict(tokens, lengths=None)`, which returns class ids `[B]`. `pool` is `"mean"` or `"last"`. `lengths` gives the number of real tokens in each row, and the padding comes after them.
   - `train_step` must work on the classifier without a change.
2. **Follow-up B, a KV cache:** Add a cache to the model, so that decoding does not process old tokens again. In some rounds a skeleton class is supplied. The candidate connects it to attention, adjusts the positions and passes the new parameters through the model.
   - `KVCache(n_layer)` has `length`, `batch`, `layer_length(layer)`, `append(layer, k_new, v_new)` and `reset()`. Every layer stores its own two arrays with shape `[batch, heads, cached_length, head_dim]`. `append` returns all keys and all values.
   - `GPT.forward(tokens, cache=None)` takes only the new tokens when a cache is given. A call may carry one token or several.
   - `causal_mask(new_tokens, past_length)` must work with a past. My example 4 is `causal_mask(2, 3)`, which is `[[T, T, T, T, F], [T, T, T, T, T]]`.
   - `generate(model, prompt, new_tokens, use_cache=True)` appends the best-scored token again and again, and it returns `[B, T + new_tokens]`.
3. How do you prove that the cached model is correct? The source suggests a 20-minute drill that compares both modes for single tokens and for chunks. (from the source's preparation notes)
4. What must happen to the cache between two unrelated sequences, and what must happen to dropout? (from the source)
5. What does the cache cost in memory, and what does it save in time? (mine)
6. Does a classifier still need the causal mask? (mine)
7. The tests pass, but the loss on real data stays flat. What do you check, and in which order? (mine)

## Assumptions

- **The bugs:** The source names the kinds of bugs but not the exact lines. I planted four in each drill file, and `solution.md` says which ones the source names.
- **Framework:** The code uses NumPy, because the question is about arrays and gradients. The stand-in follows the PyTorch names where it can.
- **Numbers:** All arithmetic is float64. The layer norm divides by the square root of the variance plus `1e-5`, where the variance divides by the width.
- **Cache scaffolding:** I assume that no skeleton is supplied. Ask about this in the interview.
- **Position of a new token:** With `P` cached tokens, new token `i` has position `P + i`. Its query may look at key `j` when `j <= P + i`, so it sees itself.
- **Full table:** `P + T` may equal `block_size`. One more token raises `ValueError`.
- **Generation length:** The last chosen token is never fed back. The call is valid when `T + new_tokens - 1 <= block_size`, and `new_tokens = 0` returns the prompt, which must also fit.
- **Ties:** The smallest token id or class id wins.
- **Bad input:** Ids outside the range, non-integer ids, Booleans, empty input and wrong shapes raise `ValueError`. The same error is raised for a negative or non-integer `new_tokens`, `past_length`, `number` or `width`, and for a number with more than `width` digits. It is also raised for an `n_layer` below 1, a layer number outside `0 .. n_layer - 1`, a cache built for another number of layers, `n_classes` below 2 and an unknown `pool`. A call that fails these checks leaves the cache unchanged.
- **Cache and dropout:** A cached call in training mode with nonzero dropout raises `ValueError`. No gradient flows through the cache, because it serves decoding only.
- **Pooling:** The classifier supports both the mean and the last token, because the source does not fix one. A length must lie in `1 .. T`.
- **Classifier loss:** Two classes use two scores and the same cross-entropy.
