# s049: Tiny next-token prediction model in PyTorch: fill in the TODOs

**Metadata:** kind coding | topic ML coding from scratch | roles MLE, RS and RE | level Senior Researcher | round MSR live round in a take-home style, 60 minutes | difficulty medium | reported month untagged | mentions 1

**Source:** a reported Microsoft interview (month not shown). Only a short listing summary was available. It names five gaps in a tiny PyTorch repository: the DataLoader, the model layers, the forward pass, the training loop, and the inputs and targets for next-token prediction. Its topic tags include PyTorch and Transformer. The summary shows no code, signature, data, example or limit. Every such detail below is my choice.

## Problem

You receive a small PyTorch repository that should train a language model. The model reads token ids and predicts the next token at every position. Several parts of the code are missing, and you must fill them in until the model trains.

The gaps that the source names are:

1. Prepare the inputs and the next-token targets from a list of token ids.
2. Build the DataLoader that serves batches of them.
3. Define the layers of the model.
4. Write the forward pass from token ids to scores over the vocabulary.
5. Write the training loop.

**The PyTorch practice file:** `tiny_lm_torch_todo.py` holds my version of the repository with the gaps. Fill it in, then run `TINY_LM=tiny_lm_torch_todo python3 check_tiny_lm_torch.py`. Both files need torch.

**The tested version:** The bank's tests run without torch, so they check the same parts in NumPy. This version also asks for the gradients that PyTorch would compute for you. The tests call:

- `TokenDataset(tokens, block_size, stride=1)` supports `len(data)` and `data[i]`, which returns one `(inputs, targets)` pair. Both arrays have length `block_size`. The target at a position is the token that follows the input at that position.
- `BatchLoader(dataset, batch_size, *, shuffle=False, drop_last=False, seed=0)` yields `(inputs, targets)` with shape `(B, block_size)`. One pass over it is one epoch.
- `cross_entropy(logits, targets)` returns the mean loss in nats for scores of shape `(B, T, V)` and targets of shape `(B, T)`.
- `TinyLM(vocab_size, block_size, d_model=32, n_heads=2, seed=0)` is the model. `forward(token_ids)` returns scores of shape `(B, T, V)`. `loss_and_grads(token_ids, targets)` returns the mean loss and a dict of gradients. `params` is a dict from a name to an array.
- `train(model, batches, *, epochs, lr=1e-2)` updates the model and returns one mean loss per epoch.
- `evaluate(model, batches)` returns the mean loss per target.

Here `B` is the batch size, `T` is the window length and `V` is the vocabulary size. The score at a position may depend only on the token there and on earlier tokens.

## Examples

The source showed no examples. All of these are mine, and the tests check each one.

**Example 1 (one pair per window):**

```
tokens = [5, 6, 7, 8, 9],  block_size = 3
data[0] = ([5, 6, 7], [6, 7, 8])
data[1] = ([6, 7, 8], [7, 8, 9])
len(data) = 2
```

**Example 2 (the loss by hand):**

```
probabilities at two positions = [0.5, 0.25, 0.25] and [0.1, 0.8, 0.1]
targets = [0, 1]
loss = (-ln 0.5 - ln 0.8) / 2 = 0.4581
```

**Example 3 (training that needs context):**

```
tokens = [0, 1, 0, 2] repeated 10 times,  block_size = 8,  40 epochs
```

After a 0, the next token is 1 or 2, and the token before the 0 decides which. A model that sees only the last token cannot score below $\ln(2)/2 \approx 0.347$. Your trained model must score within 0.02 of $\ln(2)/16 \approx 0.043$, the lowest possible mean on these windows. From the prompt `[0, 1]` it must continue `0, 2, 0, 1, 0, 2, ...`.

**Example 4 (documents of different lengths, for Variant 1):**

```
documents = [[1, 2, 3, 4], [5, 6]],  pad_id = 0
inputs  = [[1, 2, 3], [5, 0, 0]]
targets = [[2, 3, 4], [6, -100, -100]]
```

## Constraints

The source gave no numeric limits. These limits are mine:

- Token ids are integers from 0 to `vocab_size - 1`.
- $1 \le T \le$ `block_size`, and `n_heads` divides `d_model`.
- The text has at least `block_size + 1` tokens.
- One forward pass must score all `T` positions of the window.
- The test models are tiny, and the whole test file must finish in under 10 seconds on a laptop CPU.

## Variants

The source shows none. I added these two for practice, and the tests cover both.

1. **Documents of different lengths:** Write `pad_documents(documents, pad_id=0)`, which puts several documents into one batch. The filler must not change the loss.
2. **Text generation:** Write `generate(model, prompt, max_new_tokens, *, temperature=0.0, seed=0)`, which returns the prompt followed by the new tokens.

## Follow-ups

The source shows none. These are my practice questions.

1. How do you check that the code is right before you start a long run?
2. The training loss falls close to 0 within a few steps on ordinary text. What do you suspect?
3. How would you split the text into training and validation parts, and what do you report?
4. What changes when the text has billions of tokens?
5. The GPU runs out of memory. What do you change first?
6. How would you make generation faster?
7. How would you change the model or the training to get a lower validation loss?

## Assumptions

- **Model type:** The source states no design beyond its Transformer tag. I use one small Transformer block in the NumPy version, and the PyTorch file accepts a number of blocks. The tests check behavior, so another design with the same interface can pass.
- **Windows:** Windows start at 0, `stride`, `2 * stride` and so on. A window exists only when all of its inputs and its last target exist. Leftover tokens at the end are not used. The PyTorch file uses a stride of 1.
- **Index rule:** `data[i]` raises IndexError when `i` is negative or not below `len(data)`.
- **Batches:** The last batch may be smaller unless `drop_last` is set. Shuffling visits each pair once per epoch, with a new order each epoch. The same seed gives the same run.
- **Ignored targets:** The target value -100 is the public constant `IGNORE_INDEX`, as in PyTorch. Such targets leave both the sum and the count. A batch in which every target is ignored raises ValueError, where PyTorch returns NaN.
- **Epoch loss:** Each target that is not ignored counts equally, so a short last batch does not get extra weight. The training loss of a batch is measured before its update.
- **Optimizer:** The source names none. Any optimizer that reaches the losses above is fine. The updates must change `model.params` in place or through the same dict.
- **Generation:** Temperature 0 takes the highest score, and the lowest id wins a tie. When the text is longer than `block_size`, the model sees only the last `block_size` tokens. Zero new tokens returns the prompt.
- **Padding:** Filler goes on the right. A document with fewer than 2 tokens has no target, so it raises ValueError.
- **Bad input:** The functions raise ValueError for an id or a target outside the vocabulary, for ids that are not integers, for a wrong shape, for a window longer than `block_size`, for scores that are not finite, for sizes below 1, and for a learning rate that is not positive and finite. `train` and `evaluate` raise ValueError when there are no batches.
- **Precision:** The NumPy version uses float64, so gradients can be compared with finite differences.
