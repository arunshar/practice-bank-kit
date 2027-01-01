# a048: GRPO reward exercise in NumPy

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** Research Scientist (the notes name an AGI Applied Scientist onsite) | **Level:** not given | **Round:** onsite coding, third of three rounds | **Reported month:** Sep 2026 | **Difficulty:** untagged | **Frequency:** single report | **Mentions:** 1

**Source:** a reported Amazon interview (Sep 2026). The full page was available, but it holds only a short summary of the task. The source confirms four facts. The task is a notebook on GRPO basics, it uses NumPy operations, it covers how GRPO assigns process rewards, and it covers how GRPO assigns something called "shape reward". The source says that the reward formulas, array shapes, function signatures and the meaning of "shape reward" are unknown.

A second report describes the same onsite. It names the other two rounds as attention coding and the ML design of a chatbot, and it calls the onsite not very hard. It words the topic as how GRPO processes rewards and shapes them. In that wording, "process" and "shape" may be verbs and not two named kinds of reward.

Parts 1 and 2 follow the practice baseline that the source suggests. Parts 3 and 4 are the bank's own reconstruction of the two reported topics, so treat them as practice and not as the real notebook.

## Problem

GRPO (Group Relative Policy Optimization) trains a language model with rewards. For each prompt the model samples a group of completions, and each completion is judged against the others in its group. Write the NumPy functions that turn raw rewards into the numbers used for training.

There are `B` prompts, `G` completions per prompt and `T` token positions. A mask has shape `[B, G, T]` and holds 1 at a real position and 0 at a padded one.

**Part 1:** `aggregate_scores(scores, mask, reduction="sum", empty_value=0.0)` takes token scores of shape `[B, G, T]`. Return one reward per completion, with shape `[B, G]`. The reward is the sum or the mean over real positions only. A completion with no real position gets `empty_value`.

**Part 2:** `group_advantages(rewards, epsilon=1e-8)` takes rewards of shape `[B, G]`. Return the advantage of each completion,

$$A_{b,g} = \frac{r_{b,g} - \text{mean}_g(r_b)}{\text{std}_g(r_b) + \epsilon}$$

The mean and the population standard deviation use only the completions of the same prompt. A prompt whose rewards are all equal gets advantage 0 everywhere.

**Part 3 (process rewards):** `process_advantages(step_rewards, step_end, mask, epsilon=1e-8)` handles completions that are scored step by step. All three arrays have shape `[B, G, T]`. `step_end` is 1 at the last token of each step, and the reward of that step sits at the same position in `step_rewards`.

- Collect every step reward of a prompt, across all of its completions. Normalize each one with the mean and the population standard deviation of that whole collection, using the formula of Part 2.
- The advantage of a real token is the total of the normalized rewards of all steps that end at that token or later in the same completion.
- Padded tokens get 0.

**Part 4 (shaped rewards):** `shape_rewards(rewards, potentials, mask, gamma=1.0)` adds a hint to each token reward. All three arrays have shape `[B, G, T]`. `potentials[b, g, t]` is a score $\Phi_t$ of the text before token `t`. Return

$$r'_t = r_t + \gamma \, \Phi_{\text{next}} - \Phi_t$$

Here $\Phi_{\text{next}}$ is the potential at the next real token of the same completion, and it is 0 after the last real token. Padded tokens get 0.

Plan about 20 minutes for Parts 1 and 2, which is the practice target that the source suggests.

## Examples

The source shows no worked examples. It only names cases to check by hand: equal rewards, one completion, two prompts with different reward offsets, padding, and a completion with no real tokens. All the numbers below are mine. Advantages use the default `epsilon` and are rounded.

**Part 1:** `scores = [[[1, 2, 9], [4, 9, 9]]]` and `mask = [[[1, 1, 0], [1, 0, 0]]]`.

| `reduction` | Output |
|---|---|
| `"sum"` | `[[3, 4]]` |
| `"mean"` | `[[1.5, 4]]` |

**Part 2:**

| `rewards` | Output | Reason |
|---|---|---|
| `[[1, 3], [10, 10]]` | `[[-1, 1], [0, 0]]` | The second prompt has equal rewards. |
| `[[0, 2], [100, 102]]` | `[[-1, 1], [-1, 1]]` | An offset between prompts has no effect. |
| `[[7]]` | `[[0]]` | A single completion has nothing to compare with. |

**Part 3:** a 9 marks a value that must be ignored.

| Argument | Completion 0 | Completion 1 |
|---|---|---|
| `step_rewards` | `[9, 3, 9, 3]` | `[1, 9, 1, 9]` |
| `step_end` | `[0, 1, 0, 1]` | `[1, 0, 1, 0]` |
| `mask` | `[1, 1, 1, 1]` | `[1, 1, 1, 0]` |
| Output | `[2, 2, 1, 1]` | `[-2, -1, -1, 0]` |

The step rewards of the prompt are 3, 3, 1 and 1. Their mean is 2 and their standard deviation is 1.

**Part 4:** `rewards = [[[0, 0, 1]]]`, `potentials = [[[0.5, 0.2, 0.6]]]`, and every position is real.

| `gamma` | Output |
|---|---|
| `1.0` | `[[[-0.3, 0.4, 0.4]]]` |
| `0.5` | `[[[-0.4, 0.1, 0.4]]]` |

## Constraints

The source gives no limits. These are the bank's choices.

- NumPy is allowed, and the answer should use array operations where they fit.
- `B` and `T` may be 0. `G` is at least 1. The loss in variant 4 is the exception, because it needs at least one prompt and raises `ValueError` when `B` is 0.
- `epsilon` is positive, and `gamma` is between 0 and 1.
- Rewards, scores and potentials are finite at every position that is used, and their size stays below $10^{150}$ so that squares fit in a double. A padded position may hold any value, even `NaN`.
- Bad shapes, bad masks and out-of-range settings raise `ValueError`.

## Variants

The source shows no variants. These four are mine.

1. **Flat batch:** Rewards arrive as one array of shape `[N]`, together with an integer prompt id for each completion. Groups may be mixed in any order and may differ in size. Return the advantage of each completion with `group_advantages_flat(rewards, prompt_ids, epsilon=1e-8)`.
2. **Several reward terms:** This is a second reading of "shape reward". Each completion has `K` scores, such as correctness, format and length. Return their weighted sum, shape `[B, G]`, with `combine_rewards(components, weights)`, where `components` has shape `[K, B, G]`.
3. **Completion value on every token:** This is a third reading, where "shape" means the shape of an array. Return shape `[B, G, T]` with `spread_to_tokens(advantages, mask)`. Every real token holds the advantage of its completion, and padding holds 0.
4. **The loss:** Return the scalar training loss with `grpo_loss(logp_new, logp_old, advantages, mask, clip=0.2, logp_ref=None, kl_weight=0.0)`. For each real token let $\rho = \exp(\text{new} - \text{old})$. The token scores $\min(\rho A, \text{clip}(\rho, 1-c, 1+c) A) - \beta \, k$, where $c$ is `clip`, $\beta$ is `kl_weight` and $k = e^{\text{ref} - \text{new}} - (\text{ref} - \text{new}) - 1$. Average over the real tokens of each completion, then over all completions, and negate.

## Follow-ups

The source shows no follow-ups. These are mine.

1. **Effect of shaping:** With `gamma = 1` and summed rewards, how does Part 4 change the completion-level advantages of Part 2?
2. **No signal:** What does a prompt teach the model when all of its completions get the same reward, and what would you do about it?
3. **Sum or mean:** How does the choice in Part 1 change what the model learns about length?
4. **Why no critic:** What replaces the value network of PPO here, and what does that cost?
5. **Many machines:** The completions of one prompt are spread over several workers. What must change?

## Assumptions

- **Level of each reward:** Part 1 has token scores, Part 2 has completion rewards, Part 3 has step rewards at step ends, and Part 4 has token rewards. In a real interview, ask this first.
- **Meaning of "process reward":** The main reading is a reward for each reasoning step, as in Part 3. If "process" is only a verb, the topic may be the plain pipeline of Parts 1 and 2.
- **Meaning of "shape reward":** The main reading is potential-based shaping, as in Part 4. Variants 2 and 3 cover two other readings.
- **Standard deviation:** It is the population version, which divides by the count. `epsilon` is added to the standard deviation and not to the variance.
- **Equal rewards:** A group is constant when its smallest and largest rewards are equal as stored numbers. The result is then exactly 0. A group of one is constant.
- **Empty completion:** It gets `empty_value` in Part 1, and it then takes part in its group like any other reward. In the loss it scores 0 and still counts in the average.
- **Steps:** A step may be one token long. A step that ends at token `t` counts for token `t` itself. Real tokens after the last step get 0. A step end on a padded position is an error. A prompt with no steps gets 0 everywhere.
- **Padding:** It may be on the left, on the right or in the middle. Part 4 skips over a masked gap to the next real token.
- **Mask values:** Only 0, 1, `False` and `True` are valid. Any other value raises `ValueError`.
- **Prompt ids:** Any 64-bit signed integer is a valid id, including a negative one, because an id is only a name. A non-integer id raises `ValueError`.
- **Clip range:** `clip` is strictly between 0 and 1. At a ratio equal to `1 - clip` or `1 + clip`, the two values inside the minimum are equal.
- **Output type:** Every array result is `float64`, and the inputs are not changed.
