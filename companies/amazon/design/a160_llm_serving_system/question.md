# a160: LLM serving system

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** untagged | **Level:** untagged | **Round:** untagged | **Reported month:** Sep 2026 | **Mentions:** 2 | **Frequency:** untagged | **Difficulty:** untagged

**Source:** a reported Amazon interview (Sep 2026). The trend guide gives only a title and two keywords, which are LLM serving and inference architecture. The scope below is the standard form of the problem, written for practice. It is not a record of what an interviewer said.

## Problem

Design the system that runs a large language model in production and answers user requests. The model is already trained. A client sends a prompt, and the system returns generated text while the model is still producing it.

The system must do the following:

- It accepts a prompt or a chat history, plus settings such as the maximum output length.
- It streams tokens to the client as they are generated.
- It serves many customers at once on a shared pool of GPUs, and no customer can starve the others.
- It meets a stated target for the time to the first token and for the time between later tokens.
- It keeps working when a GPU, a node or a whole zone fails.
- It lets the team release a new model version safely and roll it back quickly.

Your discussion should cover these areas:

- the path of one request from the client to the GPU and back
- how the GPU server batches requests and manages memory for the key-value (KV) cache
- how you size the GPU fleet, with the arithmetic shown
- routing, admission control, autoscaling and overload
- how you measure quality, latency, cost and safety

## Examples

The source shows no examples. The case below was made up for practice.

```text
Request:   model = "assistant-large", input = "Summarize this return policy ...",
           max_output_tokens = 300, stream = true

Events:    started   request_id = r-81, model_version = v12
           token     "Items"
           token     " can"
           token     " be"
           ...
           finished  reason = "stop", input_tokens = 1500, output_tokens = 212

Over quota:  HTTP 429, retry_after = 2 seconds, sent before any token
Overload:    HTTP 503, retry_after = 2 seconds, sent before any token
```

## Constraints

- The source gives no traffic, model size, hardware, latency or budget. State your own numbers before you size the fleet.
- Training and fine-tuning are outside the scope. Releasing a trained model version is inside it.
- The design is a discussion, so a full implementation is not required.

## Variants

The source reports no variants of this question. Two nearby entries in this bank cover related ground:

- **a174:** One AI infrastructure onsite for a Software Engineer (Sep 2026) had ML and system design rounds that mainly asked about large model architectures and common vLLM knowledge. Prepare that entry together with this one. The source does not say that the two entries come from the same interview.
- **a162 and a163:** These entries cover chatbots. They put more weight on training, retrieval and evaluation than on GPU serving.

## Follow-ups

The source reports no follow-ups. The questions below are likely ones, written for practice, and `answer.md` answers each of them.

1. Some prompts are 32,000 tokens long. What breaks, and what do you change?
2. Would you run prefill and decode on separate GPUs?
3. How would you cut the cost per request in half?
4. When does speculative decoding help, and when does it hurt?
5. How would you serve hundreds of customer fine-tunes of one base model?
6. Traffic triples in one minute. What happens?
7. A GPU node dies in the middle of a stream. What does the client see?
8. The model is a mixture-of-experts model that does not fit on one node. What changes?
9. When would you use a managed service and not build this?

## Assumptions

Each item settles one open point. All numbers are practice choices and none of them comes from the source.

1. **Product:** The service is a multi-tenant text API with streaming. Interactive traffic comes first, and batch jobs use spare capacity.
2. **Model:** It is a dense 70-billion-parameter decoder with 80 layers, 8 KV heads per layer and a head dimension of 128.
3. **Precision:** Weights use 8 bits, and KV cache entries use 16 bits.
4. **Traffic:** The average is 50 requests per second, and the peak is 200.
5. **Request shape:** The average input is 1,500 tokens and the average output is 300 tokens. The context limit is 32,000 tokens.
6. **Prefix reuse:** The cache already holds 40% of input tokens, because many requests share a system prompt or an earlier chat turn.
7. **Latency targets:** At the 95th percentile, the first visible token arrives within 1.5 seconds for inputs up to 4,000 tokens. Later tokens arrive within 50 ms of each other. The average gap is 30 ms.
8. **Availability:** The target is 99.9% of accepted requests per month. Peak traffic must survive the loss of one of three zones.
9. **Hardware:** Each GPU has 80 GB of memory, 3.35 TB/s of memory bandwidth and about 989 trillion 16-bit operations per second. Each node has 8 GPUs.
10. **Region:** One region is enough at first.
11. **Privacy:** Prompts are not used for training, and their text is not logged by default.
