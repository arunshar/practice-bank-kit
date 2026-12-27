# a171: LoRA and other PEFT variants

**Kind:** ml-fundamentals | **Topic:** attention and Transformers | **Roles:** RS, MLE | **Level:** untagged | **Round:** concept round, 30 min | **Reported month:** untagged | **Mentions:** 3 | **Difficulty:** medium | **Listing frequency:** Low

**Source:** a reported Amazon interview (month untagged). Only a short listing summary was available, so no exact interviewer wording is known.

## Problem

You have 30 minutes of spoken concept questions on parameter-efficient fine-tuning (PEFT). PEFT adapts a pretrained model by training only a small number of parameters. The interviewer centers the discussion on low-rank adaptation (LoRA) and expects you to cover these six areas:

1. Describe the low-rank form of the LoRA update and say what the rank controls.
2. Explain how LoRA relates to full fine-tuning and how the two can be used together.
3. Explain how QLoRA adds quantization of the base model.
4. Explain what DoRA changes.
5. Explain what AdaLoRA changes.
6. Discuss how you would choose the hyperparameters in practice and what each choice costs.

## Examples

The source shows no examples. A concept round has no input and output format.

## Constraints

- The round lasts 30 minutes, which is about five minutes for each area.
- The source tags the topic as machine learning knowledge and transformers, at medium difficulty.
- The source states no model size, hardware limit or coding requirement.

## Variants

The source shows no variants.

## Follow-ups

The source lists no follow-ups. The follow-ups in answer.md are practice questions written for this bank, and they are not reported questions.

## Assumptions

1. **Format:** The round is spoken, with formulas on a shared editor or whiteboard. A short LoRA layer sketch is ready in case the interviewer asks for code.
2. **Setting:** The base model is a decoder-only transformer, and the task is supervised fine-tuning.
3. **Matrix convention:** A layer computes $h = Wx$ with $W \in \mathbb{R}^{d_{out} \times d_{in}}$.
4. **Meaning of combining with full fine-tuning:** The summary is ambiguous here. The answer covers the comparison, running one after the other, and mixing both in one model.
5. **Worked numbers:** The examples use a hidden size of 4096, 32 layers and 7 billion parameters. These numbers are illustrative and do not come from the source.
6. **Other PEFT methods:** The summary names only LoRA, QLoRA, DoRA and AdaLoRA. A short section on adapters, prefix tuning and similar methods is included because the title covers PEFT in general.
