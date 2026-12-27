# g092: ML Fundamentals Deep Dive (AI/ML and MLE roles)

**Metadata:** kind ml-fundamentals | topic classical ML and the bias-variance trade-off | roles MLE, RS, SWE, RE | level L4 to L6, plus PhD new grad AI/ML | round phone screen, tech screen, onsite deep dive or onsite research round, 45 to 60 minutes | reported Apr to Sep 2026, last asked Sep 2026 | mentions 3

**Source:** Three reported Google interviews from two windows (Apr to Jun 2026 and Jul to Sep 2026). The most recent was a reported Google interview (Sep 2026).

## The problem in plain words

Every MLE or AI/ML loop at Google includes one domain round that lasts 45 to 60 minutes. The interviewer spends about 10 minutes on your resume and then runs a fast oral exam on machine learning fundamentals. The questions usually lean toward the track you chose when you scheduled the loop, which is LLM and NLP, computer vision, or recommender systems. You may be asked to sketch a short derivation on a whiteboard or in a shared doc.

The interviewer adapts the questions to your track, but every question comes back to the basics. A definition alone earns little credit. You must explain why a method works, what it costs, and when it fails. The round closes with a deep dive of about 15 minutes on one project from your resume.

## Core topics that appear in most loops

1. The bias-variance trade-off, how to diagnose high bias or high variance, and how to reduce each one.
2. Overfitting and underfitting, with concrete fixes for each.
3. Logistic regression, covering its loss, how it is optimized, and the shape of its decision boundary.
4. Gradient descent variants (full batch, mini-batch, SGD, momentum, Adam) and when each is the right choice.
5. A derivation of cross-entropy, and the reason it trains classifiers better than mean squared error.
6. L1 against L2 regularization, with a geometric argument for why L1 produces sparse weights and why L2 gives smoother solutions.
7. Forward and backward propagation through the chain rule, how gradients flow, and the parameter update step.
8. Bayesian and frequentist views of inference, the likelihood, and perplexity.
9. Why Transformers replaced RNNs, the cost of attention against the cost of a recurrent step, and the cost of autoregressive decoding.

## Track add-ons

### LLM and NLP track

1. Post-training, fine-tuning, prompt engineering and core Transformer mechanics. L4 add-on rounds may focus only on these.
2. Fine-tuning methods (full fine-tuning, LoRA, adapters, prefix tuning) and the trade-offs of each.
3. Inference with a KV cache, and decoding with greedy search, top-k, top-p (nucleus) and temperature.
4. Mixture-of-experts architectures.
5. Tokenizers compared: BPE, WordPiece and SentencePiece.
6. Autoencoders compared with VAEs and VQ-VAEs.
7. Using an LLM inside a product feature such as recommendations, and deciding when retrieval beats prompting alone.

### Recommender systems track

1. Several ways to handle cold start: content embeddings, collaborative filtering and contextual bandits.
2. Two-tower retrieval compared with a ranking model, and the trade-offs between the stages.
3. Online and offline evaluation, and counterfactual (off-policy) evaluation.
4. LSH or approximate nearest neighbor retrieval at scale, and how embedding size affects latency.
5. Human review loops that calibrate a moderation model with too many false positives.

### Computer vision track

1. ViT compared with CNNs, and when each one wins.
2. Vector databases for similarity search, and product quantization.
3. Quantization and pruning for production serving.

### Post-training and probabilistic modeling depth

1. Explain GRPO and pipeline parallelism, and place each in an LLM training stack.
2. Define KL divergence, perplexity and importance sampling, and connect each to modern LLM training.
3. Derive the VAE objective, covering the ELBO, the KL term and the reparameterization trick, and justify each part.
4. Compare post-training methods (SFT, RLHF with PPO, DPO, GRPO, RL from verifiable rewards) by the stage and the problem each one targets.
5. Name concrete reward-hacking behaviors, and explain how a post-training pipeline can prevent or detect them.

## Examples as data

These are representative prompts, written so you can rehearse them aloud.

| Prompt | What a strong answer shows |
|---|---|
| "Your training loss is 0.05 and your validation loss is 0.9. What is happening and what do you do?" | It names high variance and lists fixes in order of cost: more data, augmentation, regularization, early stopping, a smaller model. |
| "Derive the gradient of softmax plus cross-entropy with respect to the logits." | The result is $\hat{y} - y$, derived in about four lines. |
| "Why does L1 give exact zeros?" | The L1 ball has corners on the axes, and the loss contours touch a corner first. The proximal step soft-thresholds weights to 0. |
| "Attention costs $O(n^2 d)$. Why did it still win over RNNs?" | All positions run in parallel during training, and every pair of tokens is one step apart. |
| "Your model generates 500 tokens. Where does the time go?" | Decoding is bound by memory bandwidth, and the KV cache removes recomputation but grows linearly with length. |
| "A new item has no interactions. How do you rank it?" | It gives several options: content embeddings, a shared item tower, exploration with a bandit, and a popularity prior. |
| "Write the ELBO and say why you need the reparameterization trick." | It writes the ELBO as reconstruction minus KL and explains that sampling blocks gradients unless noise is moved outside the parameters. |

## Report variants

1. **Jul to Sep 2026 variant:** The round was described as AI and ML fundamentals combined with mining the resume for depth.
2. **PhD new grad AI/ML variant (Apr to Jun 2026):** The interviewer followed a standard script but steered it toward their own research area, so targeted preparation was hard. Questions also probed the candidate's own expertise. The interviewers held PhDs or advanced degrees, were friendly, and gave hints or even the answer when the candidate stalled.
3. **Level split:** L4 AI/ML loops weight the project deep dive more heavily. L5 and L6 loops weight fundamentals and architecture trade-offs more heavily.
4. **Role split:** Research scientist loops add two to five research rounds (a talk plus one-on-one deep dives). MLE loops fold all research discussion into this single round.

## Hints and preparation advice from the record

1. **Mechanism over vocabulary:** Naming a fact such as "L1 gives sparsity" earns little. You need to show the reason, for example how the corners of the L1 ball pull weights to 0.
2. **Whiteboard set:** Be ready to derive the softmax plus cross-entropy gradient, the attention forward pass, and the gradient path through a residual block.
3. **Script matching:** The interviewer may not know your subfield and may compare your words against a script. Give the textbook answer first and the modern variant second, and avoid opening with niche papers.
4. **Interviewer specialty:** In the PhD new grad path, questions can follow the interviewer's own research area, and the interviewer may explain a concept once you reach a gap.
5. **Geometric intuition:** The record suggests the 3Blue1Brown video series on deep learning and linear algebra for intuition about the L1 and L2 balls and gradient fields.
6. **Repetition:** Write the attention forward pass and the softmax and cross-entropy gradients by hand at least 3 times, until you can do them without thinking.
7. **LLM track reading:** Read the Anthropic and OpenAI documentation on fine-tuning, the KV cache and sampling, and memorize a trade-off table for top-p, top-k and temperature.
8. **Recsys track reading:** Study the TIGER generative retrieval paper, two-tower retrieval and FAISS, and keep a ready paragraph on cold start that mixes collaborative filtering with content embeddings.
9. **CV track reading:** Drill ViT against CNN and one quantization paper to whiteboard depth.
10. **Project rehearsal:** Prepare one or two of your own projects for a deep dive, and rehearse why you chose your approach over two alternatives.

## Follow-ups an interviewer is likely to ask

1. Show on the whiteboard why the corners of the L1 ball push weights to exactly 0.
2. Derive the softmax plus cross-entropy gradient by hand.
3. Write the attention forward pass with shapes, and explain the $\sqrt{d_k}$ scaling.
4. Explain how gradients flow through a residual block and why that prevents vanishing gradients.
5. Explain why MSE with a sigmoid output trains slowly when the model is confidently wrong.
6. Explain when Adam generalizes worse than SGD with momentum, and what AdamW changes.
7. Explain what changes in the bias-variance story for very large networks (double descent).
8. Explain how the KV cache size grows with batch, sequence length, layers and heads, and how GQA or MQA shrink it.
9. Explain how temperature, top-k and top-p interact when used together.
10. Explain how the KL penalty in RLHF relates to reward hacking.
11. In the project dive, explain why you rejected two alternatives, and what you would do differently now.

## Assumptions

**Assumptions:**

1. **Level:** This entry targets L4, which is the usual entry level for a new PhD graduate. It also covers L5 depth on architecture trade-offs in case the loop is leveled up.
2. **Format:** The round is oral with light derivation in a shared doc or on a whiteboard. No code is executed. Derivations should take under three minutes each.
3. **Depth per question:** Each fundamentals question gets about two minutes. A one-breath answer comes first, then the mechanism, then a single trade-off.
4. **Notation:** Inputs are $x \in \mathbb{R}^d$, labels are $y$, predictions are $\hat{y}$, the loss is $L$, the learning rate is $\eta$, and the sequence length is $n$.
5. **Undefined terms in the record:** "Human-in-the-loop calibration for moderation false positives" is read as using human review to set thresholds and relabel data so precision improves. "Compare post-training methods by stage" is read as SFT, preference tuning and RL with verifiable rewards.
