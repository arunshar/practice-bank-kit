# i049 answer bank: gradients, activations, normalization and learning rate

**How to use this file:** Say the one-breath answer, add the concrete example, and stop. That fits in 30 to 60 seconds. Give the math or the follow-up only when the interviewer asks.

**The answer to memorize first:** Vanishing gradients hit the layers near the input hardest, because the error signal starts at the loss and shrinks at every layer on its way back. The source gives this as the expected answer, and it says that most candidates who fail the quiz fail on this question.

**Where the measured numbers come from:** Several answers quote a small simulation that was run for this entry. It used 20 fully connected layers of width 256, a batch of 256 random inputs, a random error signal at the output, and five seeds. Each weight had standard deviation $g/\sqrt{256}$, where $g$ is the gain, and biases were zero unless an answer gives them. The reported number is the size of the first layer's weight gradient divided by the size of the last layer's. Single ReLU runs varied between about 0.7 and 1.1, so read those ratios as "close to 1".

## Part A: Gradient flow

### 1. Why gradients vanish or explode, and where

**One-breath answer:** Backpropagation multiplies one factor per layer, and each factor holds a weight matrix and an activation slope. If the factors are mostly below 1, the product shrinks exponentially with depth, and if they are mostly above 1, it grows. The product is longest for the layers near the input, so the input end suffers most. For example, a sigmoid has a slope of at most 0.25, so ten sigmoid layers contribute a factor of at most about $10^{-6}$ before the weights count.

**Math:** Write each layer as $z_l = W_l a_{l-1} + b_l$ and $a_l = \phi(z_l)$, with $a_0 = x$. Define the error signal as $\delta_l = \partial L/\partial z_l$.

$$
\delta_l = \big(W_{l+1}^\top \delta_{l+1}\big)\odot\phi'(z_l), \qquad \frac{\partial L}{\partial W_l} = \delta_l\,a_{l-1}^\top
$$

Taking norms gives a bound that is exponential in the distance to the output:

$$
\|\delta_l\| \le \|\delta_L\| \prod_{k=l+1}^{L} \|W_k\|\,\max_i|\phi'(z_{k-1,i})|
$$

**Three-layer derivation:** Use one unit per layer, so every symbol is a number.

$$
\frac{\partial L}{\partial w_3} = \delta_3\,a_2
$$

$$
\frac{\partial L}{\partial w_2} = \delta_3\;w_3\,\phi'(z_2)\;a_1
$$

$$
\frac{\partial L}{\partial w_1} = \delta_3\;w_3\,\phi'(z_2)\;w_2\,\phi'(z_1)\;x
$$

The last layer has no slope factor from a hidden unit. The middle layer has one, and the first layer has two.

**Worked example:** Take $x=1$, all weights 1, all biases 0, sigmoid units, label 0 and binary cross-entropy.

1. The forward pass gives $a_1 = 0.731$, $a_2 = 0.675$ and $\hat p = 0.663$.
2. The error signals are $\delta_3 = \hat p - y = 0.663$, $\delta_2 = 0.145$ and $\delta_1 = 0.029$.
3. The weight gradients are 0.447 for layer 3, 0.106 for layer 2 and 0.029 for layer 1.

The first layer learns about 16 times more slowly than the last one, and the network has only three layers.

**Intuition:** The loss sends a message back through a line of people, and each person repeats it more quietly. The person at the far end, next to the input, hears almost nothing.

**Next follow-up:** Do exploding gradients also hit the input end hardest?

**Answer:** Usually yes, because the same long product now grows. In the toy network, set $x=0.5$, every weight to 8 and every bias to $-4$. Every unit then sits at $z=0$, so each step back multiplies the error by $8\times0.25=2$. The weight gradients are 0.25, 0.5 and 1.0 from the output to the input.

**Second follow-up:** Is the input end always the worst place?

**Answer:** It is the right answer for deep sigmoid networks and for saturated tanh networks. A plain ReLU network without biases is an exception. If all weights are too small there, the error signal shrinks going back, but the activations also shrink going forward. The two effects cancel in $\delta_l a_{l-1}^\top$, so the weight gradients are about equal across layers. In the simulation with gain 1, the ReLU error signal fell to about 0.0014 of its output value, while the weight gradient ratio stayed close to 1.

**Third follow-up:** What damage do you see in training?

**Answer:** With vanishing gradients, the early layers stay close to their random start and the loss falls slowly or stalls. With exploding gradients, the loss jumps or becomes NaN. Recurrent networks show both problems strongly, because they apply the same matrix at every time step.

### 2. How to find and fix a gradient problem

**One-breath answer:** I log the gradient norm of each layer, and I also log the ratio of update size to weight size. A steady fall toward the input means vanishing, and sudden spikes mean exploding. For vanishing, I change the activation, the initialization, the normalization or the architecture. For exploding, I clip the gradient norm first and lower the learning rate.

**Math:** Clipping by the global norm with threshold $c$ keeps the direction and limits the length:

$$
g \leftarrow g\cdot\min\!\Big(1,\ \frac{c}{\|g\|}\Big)
$$

Initialization keeps the variance steady from layer to layer. With $n_{\text{in}}$ inputs and $n_{\text{out}}$ outputs:

$$
\mathrm{Var}(W)_{\text{Xavier}} = \frac{2}{n_{\text{in}}+n_{\text{out}}}, \qquad \mathrm{Var}(W)_{\text{He}} = \frac{2}{n_{\text{in}}}
$$

**Intuition:** Good initialization sets every factor in the product near 1 at the start. Clipping is a speed limit for the rare bad step.

**Next follow-up:** Does clipping fix vanishing gradients?

**Answer:** No. Clipping only shortens a long gradient. It cannot restore a signal that is already lost.

**Second follow-up:** Where does the factor 2 in He initialization come from?

**Answer:** ReLU zeroes half of a symmetric input, so it halves the second moment of the signal. Doubling the weight variance restores it. Xavier fits activations that are close to linear near zero, such as tanh.

**Third follow-up:** Could Adam hide a vanishing gradient?

**Answer:** Partly. Adam divides by a running gradient size, so a small but clean gradient still gives a normal step. It cannot help when the gradient is mostly noise, or when it falls to the level of the $\epsilon$ term in the denominator.

## Part B: Activations

### 3. Which activations resist vanishing gradients

**One-breath answer:** ReLU and its relatives resist it best, because their slope is 1 or close to 1 for positive inputs. Sigmoid is the worst common choice, since its slope never exceeds 0.25 and goes to zero at both ends. Tanh is better near zero, where its slope is 1, but it also saturates. In practice I use ReLU for a simple network and GELU or SiLU in Transformers.

**Math:**

$$
\sigma'(z) = \sigma(z)\big(1-\sigma(z)\big) \le \tfrac14, \qquad \tanh'(z) = 1-\tanh^2(z) \le 1
$$

$$
\mathrm{ReLU}'(z) = \mathbf 1[z>0], \qquad \mathrm{LeakyReLU}'(z) = \begin{cases}1 & z>0\\ \alpha & z<0\end{cases}
$$

$$
\mathrm{GELU}(z) = z\,\Phi(z), \qquad \mathrm{SiLU}(z) = z\,\sigma(z)
$$

| Activation | Slope | Main weakness |
|---|---|---|
| Sigmoid | at most 0.25 | It saturates at both ends, and its output is never negative. |
| Tanh | at most 1 | It saturates at both ends. |
| ReLU | 1 or 0 | A unit can die. |
| Leaky ReLU | 1 or $\alpha$ | It adds a slope parameter to choose. |
| GELU, SiLU | near 1 for large positive inputs | They cost slightly more than ReLU. |

**Concrete example:** In the 20-layer simulation, sigmoid with gain 1 gave a ratio of about $2\times10^{-12}$, so the first layer received almost no signal. ReLU with He initialization gave a ratio close to 1.

**Intuition:** A saturated unit is a dial turned to its stop. A small turn changes nothing, so no useful message passes back through it.

**Next follow-up:** What is a dead ReLU, and how do you fix it?

**Answer:** A dead unit receives a negative input for every training example, so its gradient is always zero and it cannot recover by itself. A very large update or a large negative bias often causes it. I lower the learning rate, use He initialization, add normalization, or switch to Leaky ReLU, GELU or SiLU.

**Second follow-up:** Does ReLU alone solve the problem?

**Answer:** No. It fixes the slope factor, but the weight matrices are still in the product. A deep ReLU network still needs good initialization, and usually normalization or residual connections as well.

**Third follow-up:** Why is sigmoid still used at the output?

**Answer:** The output needs a probability. Cross-entropy cancels the sigmoid slope there, as section 7 shows, so saturation does not block learning. LSTM gates also use sigmoid, because a gate needs a value between 0 and 1.

## Part C: Architecture

### 4. Residual connections and other design choices

**One-breath answer:** The strongest choice is the residual connection, which adds the input of a block to its output. The derivative of the block then contains the identity matrix, so the gradient has a path that no weight or slope can shrink. I combine it with normalization, ReLU-type activations and careful initialization. LSTM gates apply the same additive idea across time.

**Math:** A residual block computes $h_{l+1} = h_l + F_l(h_l)$. Let $J_k = \partial F_k/\partial h_k$.

$$
\frac{\partial L}{\partial h_l} = \Bigg[\prod_{k=l}^{L-1}\big(I + J_k\big)\Bigg]^{\!\top}\frac{\partial L}{\partial h_L}
$$

The factors are multiplied with the latest layer on the left. Expanding the product gives one term with no $J_k$ at all:

$$
\frac{\partial L}{\partial h_l} = \frac{\partial L}{\partial h_L} + \text{terms that contain at least one } J_k^\top
$$

A plain network has only the product of the $J_k$, so it has no such term.

**Concrete example:** In the 20-layer sigmoid simulation, the ratio was about $2\times10^{-12}$ without skip connections and about 0.3 with them. Nothing else changed.

**Intuition:** A plain network is a long chain of narrow side streets. The skip path is a highway beside them, and the side streets only add corrections.

**Next follow-up:** Do residual connections do anything beyond gradient flow?

**Answer:** Yes. A block can learn the identity by pushing $F$ to zero, which is easier than learning the identity through nonlinear layers. The original ResNet experiments used batch normalization, so their plain networks did not simply suffer from vanishing gradients. The deeper plain network still had a higher training error, and residual blocks fixed that optimization problem.

**Second follow-up:** What if the shapes do not match?

**Answer:** I put a linear projection on the skip path, often a $1\times1$ convolution. I use it only where the shape changes, because the clean identity is what protects the gradient.

**Third follow-up:** Can a residual network still explode?

**Answer:** Yes. The factors $I+J_k$ can have norm above 1, and the activations also grow with depth. Normalization inside the branch, or a small or zero initial scale on the last layer of the branch, controls that.

**Fourth follow-up:** What is the difference between a ResNet skip and a U-Net skip?

**Answer:** ResNet adds the input to the output of a short block. U-Net joins encoder features to the decoder by concatenation, usually across a long distance. Both shorten the gradient path, and the U-Net skip also returns fine spatial detail that downsampling removed.

## Part D: Normalization

### 5. What batch normalization and related methods do

**One-breath answer:** Batch normalization rescales each feature to zero mean and unit variance over the mini-batch, and then applies a learned scale and shift. This keeps the inputs of each layer in a steady range, so units saturate less and the network tolerates a higher learning rate. The noise in the batch statistics also regularizes a little. At inference it uses stored running averages.

**Math:** For one feature over a batch of size $B$:

$$
\mu = \frac1B\sum_{i=1}^{B}x_i, \qquad \sigma^2 = \frac1B\sum_{i=1}^{B}(x_i-\mu)^2
$$

$$
y_i = \gamma\,\frac{x_i-\mu}{\sqrt{\sigma^2+\epsilon}} + \beta
$$

The running averages are updated during training with momentum $\alpha$:

$$
\mu_{\text{run}} \leftarrow (1-\alpha)\,\mu_{\text{run}} + \alpha\,\mu
$$

**Concrete example:** The values 2, 4, 6 and 8 have mean 5 and variance 5. They become about $-1.342$, $-0.447$, $0.447$ and $1.342$.

| Method | Statistics come from | Training and inference | Typical use |
|---|---|---|---|
| Batch norm | one feature across the batch | differ | convolutional networks |
| Layer norm | all features of one example or token | same | Transformers and recurrent networks |
| RMSNorm | the root mean square of one token | same | many recent language models |
| Group norm | groups of channels in one example | same | vision with small batches |

**Intuition:** Each layer receives inputs on a familiar scale, so it does not have to chase the changes of the layers before it.

**Next follow-up:** Why does batch normalization really help?

**Answer:** The original paper said that it reduces internal covariate shift, which is the change of layer inputs during training. Later work questioned that and argued that it makes the loss surface smoother, so larger steps are safe. I state both, and I say that the practical benefit is better established than the reason.

**Second follow-up:** What is the classic bug?

**Answer:** Someone forgets to switch the model to evaluation mode. Each prediction then depends on the other examples in its batch, and the running averages keep changing.

**Third follow-up:** When do you choose layer normalization?

**Answer:** I choose it when batches are small, when sequence lengths vary, or when inference handles one item at a time. Batch statistics are noisy or unavailable in those cases. Layer normalization uses only the current example.

**Fourth follow-up:** Why keep $\gamma$ and $\beta$?

**Answer:** They let the network choose the scale and shift that it needs. Without them, a sigmoid unit would always receive inputs near zero, where it is almost linear.

**Fifth follow-up:** Where does the normalization go in a Transformer?

**Answer:** Most recent models use pre-norm, which normalizes the input of each sublayer. The residual path then stays a clean identity, so the gradient reaches early layers directly.

## Part E: Learning rate

### 6. Too high, too low, and where the loss starts to swing

**One-breath answer:** If the rate is too low, the loss falls smoothly but very slowly, and training may stop before it reaches a good solution. If the rate is too high, the loss swings, stalls at a high value or diverges to NaN. No single number marks the change, because it depends on the curvature. For gradient descent on a quadratic, the steps overshoot above $1/\lambda_{\max}$, and the loss diverges above $2/\lambda_{\max}$, where $\lambda_{\max}$ is the largest curvature.

**Math:** On $L(\theta)=\tfrac12\lambda\theta^2$ the gradient is $\lambda\theta$.

$$
\theta_{t+1} = (1-\eta\lambda)\,\theta_t
$$

| Range of $\eta$ | Factor $1-\eta\lambda$ | Behavior |
|---|---|---|
| $0<\eta<1/\lambda$ | between 0 and 1 | $\theta$ approaches the minimum from one side. |
| $\eta=1/\lambda$ | 0 | One step reaches the minimum. |
| $1/\lambda<\eta<2/\lambda$ | between $-1$ and 0 | $\theta$ jumps across the minimum but still converges. |
| $\eta=2/\lambda$ | $-1$ | $\theta$ bounces forever and the loss stays constant. |
| $\eta>2/\lambda$ | below $-1$ | The loss grows at every step. |

**Concrete example:** With $\lambda=10$ the two limits are 0.1 and 0.2. A rate of 0.02 gives losses 5.00, 3.20, 2.05 and 1.31. A rate of 0.25 gives 5.00, 11.25, 25.31 and 56.95.

**Detail that shows depth:** On this quadratic, the parameter swings above $1/\lambda$, but the loss itself still falls at every step until $2/\lambda$. In a real network, the loss curve also moves up and down because each mini-batch is different.

**Intuition:** You walk down a valley with a fixed stride. A tiny stride takes all day, and a huge stride lands higher on the opposite wall each time.

**Next follow-up:** How do you find the limit for a real model?

**Answer:** I run a learning rate range test. I raise the rate exponentially over a few hundred steps, plot the loss, and find where it stops falling and turns up. I start somewhat below that point, often 3 to 10 times lower, and confirm it with a short sweep on a log scale.

**Second follow-up:** What range is normal?

**Answer:** Common starting points are about 0.1 for SGD with momentum on image models, about $10^{-3}$ for Adam, and $10^{-5}$ to $10^{-4}$ for fine-tuning a pretrained Transformer. These are habits, and the curvature and the batch size of the task can move them.

**Third follow-up:** The loss swings at a fixed level late in training. What do you do?

**Answer:** Mini-batch noise keeps the parameters moving around the minimum. On the quadratic with gradient noise variance $s^2$, the steady spread is

$$
\mathrm{Var}(\theta) = \frac{\eta\,s^2}{\lambda\,(2-\eta\lambda)}
$$

The spread shrinks with the rate, so I decay the rate. A larger batch also helps, because it lowers $s^2$.

**Fourth follow-up:** Why use warmup?

**Answer:** Curvature is often high at the start, and Adam's second-moment estimate comes from only a few gradients. A small early rate avoids large bad steps. The rate then rises to its peak and decays with a cosine or linear schedule.

**Fifth follow-up:** How do momentum and Adam change the limit?

**Answer:** On a quadratic, heavy-ball momentum with coefficient $m$ raises the limit to $2(1+m)/\lambda_{\max}$. Adam rescales each coordinate, so its limit depends on the curvature after rescaling. This is one reason that an SGD rate does not transfer to Adam.

## Part F: Loss

### 7. Deriving binary cross-entropy

**One-breath answer:** I treat the label as a Bernoulli variable whose probability is the sigmoid of the model's score. I write the likelihood of all labels, take the log, flip the sign and average. The result is binary cross-entropy, so minimizing it is maximum likelihood. Its gradient with respect to the score is simply prediction minus label.

**Math:** Let $\hat p_i=\sigma(z_i)$ and $y_i\in\{0,1\}$.

**Step 1:** Write one label's probability in a single formula.

$$
P(y_i\mid x_i) = \hat p_i^{\,y_i}\,(1-\hat p_i)^{1-y_i}
$$

**Step 2:** Assume that the examples are independent, and multiply.

$$
P(y\mid x) = \prod_{i=1}^{N}\hat p_i^{\,y_i}\,(1-\hat p_i)^{1-y_i}
$$

**Step 3:** Take the negative log and average.

$$
\mathcal L = -\frac1N\sum_{i=1}^{N}\Big[y_i\log\hat p_i + (1-y_i)\log(1-\hat p_i)\Big]
$$

**Step 4:** Differentiate for one example. The sigmoid slope is $\hat p(1-\hat p)$, and it cancels.

$$
\frac{\partial\mathcal L_i}{\partial z_i} = \frac{\hat p_i-y_i}{\hat p_i(1-\hat p_i)}\cdot\hat p_i(1-\hat p_i) = \hat p_i-y_i
$$

**Concrete example:** For a true label of 1, a prediction of 0.9 costs 0.105, a prediction of 0.5 costs 0.693, and a prediction of 0.01 costs 4.605.

**Intuition:** The loss measures surprise. A confident wrong answer is very surprising, so it costs a lot.

**Next follow-up:** Why not use squared error?

**Answer:** With $\tfrac12(\hat p-y)^2$, the gradient keeps the slope factor:

$$
\frac{\partial\mathcal L_{\text{MSE}}}{\partial z} = (\hat p-y)\,\hat p(1-\hat p)
$$

Take $y=1$ and $z=-10$. The squared error gradient is about $-4.5\times10^{-5}$, and the cross-entropy gradient is about $-1.0$. Squared error therefore creates a vanishing gradient at the output, exactly when the model is confidently wrong.

**Second follow-up:** How do you compute it safely?

**Answer:** I compute it from the logit, which avoids $\log 0$ and overflow:

$$
\mathcal L_i = \max(z_i,0) - z_i y_i + \log\!\big(1+e^{-|z_i|}\big)
$$

**Third follow-up:** What loss do you expect before training?

**Answer:** With scores near zero, every prediction is about 0.5, so the loss is $\log 2\approx0.693$ for any class balance. A very different value points to a bug in the labels, the scale or the output bias.

**Fourth follow-up:** Is it convex?

**Answer:** It is convex in the score $z$, because the second derivative is $\hat p(1-\hat p)\ge0$. Logistic regression is therefore convex in its weights. A deep network is not, because $z$ is a nonlinear function of the weights.

## Rapid fire

1. **Which end of a deep sigmoid network has the smallest gradient?** The input end does, because its product of slopes is the longest.
2. **What is the largest slope of a sigmoid?** It is 0.25, at $z=0$.
3. **What is the largest slope of tanh?** It is 1, at $z=0$.
4. **What is $0.25^{10}$?** It is about $9.5\times10^{-7}$.
5. **What does gradient clipping fix?** It limits exploding gradients, and it does nothing for vanishing ones.
6. **Which initialization goes with ReLU?** He initialization does, with variance $2/n_{\text{in}}$.
7. **What is wrong with starting all weights at zero?** The units in a layer get equal gradients, so they never become different, and hidden gradients can be zero.
8. **How does a skip connection change the Jacobian?** It changes $J$ to $I+J$.
9. **How does an LSTM reduce vanishing gradients?** Its cell state is updated by addition, and a forget gate near 1 passes the gradient back almost unchanged.
10. **What does batch normalization use at inference?** It uses the running mean and variance from training.
11. **What happens to batch normalization with a batch of one in a dense layer?** The variance is zero, so every normalized value is zero and the input signal is lost.
12. **Does layer normalization depend on the batch?** No. It uses only the features of one example.
13. **Why drop the bias before batch normalization?** The mean subtraction removes it, and $\beta$ takes its place.
14. **What does a rate that is too low look like?** The loss curve falls smoothly and very slowly.
15. **When does gradient descent diverge on a quadratic?** It diverges when $\eta>2/\lambda_{\max}$.
16. **The loss became NaN at step 200. What do you check first?** I check the gradient norm just before that step, the learning rate, any log or division by zero, and the input data.
17. **How does the learning rate change with batch size?** For SGD, I scale it linearly as a first guess and add warmup.
18. **What is the gradient of binary cross-entropy with respect to the logit?** It is $\hat p-y$.
19. **What distribution stands behind binary cross-entropy?** The Bernoulli distribution does.
20. **What is the multi-class version?** It is $-\log\hat p_y$ with a softmax, and its logit gradient is $\hat p-y$ with a one-hot $y$.
21. **Why does ReLU often train faster than sigmoid?** Its slope is 1 for active units, and it is cheap to compute.
22. **Do Transformers suffer from vanishing gradients?** They suffer less, because residual paths and layer normalization protect the signal. Unstable or exploding gradients can still occur in large runs.

## Common mistakes

- Some candidates say "the output end" because the error starts there. The error is largest at the output, so that end is the healthy one.
- Some candidates say that batch normalization behaves the same in training and inference. It does not.
- Some candidates give one learning rate, such as 0.01, as the point where every loss swings. State the curvature limit and the range test.
- Some candidates say that ReLU removes the problem completely. The weights are still in the product.
- Some candidates spend three minutes on the first answer. Stop at 60 seconds and let the interviewer choose where to go deeper.
