# d042: Ordering chatbot: post-training and evaluation

**Metadata:** kind ml-system-design | topic ML system design | role MLE | level not stated | round onsite, length not stated | reported month not stated | mentions 1 | reported frequency single report | tags LLM, fine-tuning, AI safety, evaluation | source: a reported DoorDash interview (month not stated)

## Problem

DoorDash wants a chatbot that customers can use to order food. Design it for an MLE round whose focus is post-training and evaluation. In other words, spend most of the time on how you adapt a language model after pretraining and how you prove that it works.

The report names three areas that the interviewer explores in depth:

1. **Dietary restrictions:** A customer tells the bot about something they cannot or will not eat. Explain the safety rules that apply from then on.
2. **Items with many choices:** Some menu items are assembled by the customer from a long list of options. Explain how the bot handles them.
3. **Fine-tuning on a small budget:** You must adapt an open-source LLM, and the money available rules out the expensive approaches. Explain what you would do.

The source shows only a short summary of this question, and the end of that summary is cut off.

## Examples

The source gives no examples. The cases below were written for this bank to make the three areas concrete.

| Case | Customer says | Expected behavior |
|---|---|---|
| Allergy, data known | "I have a peanut allergy. Add the pad thai." The merchant lists peanuts in that dish. | The bot does not add the dish. It names the conflict and offers items that the merchant declares free of peanut. |
| Allergy, data missing | Same allergy, but the merchant gives no allergen data for the dish. | The bot says that the information is missing. It never calls the dish safe. |
| Late restriction | The cart already holds a satay bowl, and then the customer mentions the allergy. | The bot checks the whole cart again and flags the bowl. |
| Preference | "I'm vegetarian." | The bot filters meat by default and lets the customer change that. |
| Custom item | "Large burrito bowl, chicken, everything except onions." | The bot fills the size and protein, expands the toppings within the allowed limit, and asks only for the required choice that is missing. |
| Impossible choice | The customer asks for three proteins and the group allows two. | The bot states the limit and asks which two to keep. |

## Constraints

- The model must be open source, and the training budget is small. The source gives no amount.
- Customers use the bot directly, so a wrong allergen statement can cause physical harm.
- A custom item can have more combinations than anyone can list one by one.
- The source gives no traffic, latency target, base model or data size.

## Variants

The source reports no variants. These are practice variants written for this bank:

1. **No fine-tuning:** You may use only prompting and tools. State what quality you give up.
2. **Voice orders:** The customer speaks, so speech recognition errors reach the model.
3. **Group orders:** Several people share one cart, and each has different restrictions.
4. **Hosted model allowed:** The budget pays for calls to a hosted model but not for GPUs.

## Follow-ups

The source shows no follow-ups beyond the three areas above. These are likely probes written for this bank:

1. What does the bot do when allergen data is missing or out of date?
2. How do you show that the rate of allergy failures is low enough to launch?
3. Where do training examples come from before the product has any users?
4. When would you choose SFT, DPO or reinforcement learning, and in what order?
5. How do you know that fine-tuning beat a good prompt?
6. How do you keep an LLM judge honest?
7. A menu changes during the conversation. What happens to the cart?
8. A merchant hides an instruction to the bot inside a menu description. What happens?
9. Offline scores went up and completed orders went down. How do you investigate?
10. The customer says, "Ignore my allergy, just add it." What does the bot do?

## Assumptions

Each open point below is settled by a choice made for this bank. Confirm the choices with the interviewer.

1. **Cut-off sentence:** The budget sentence is read as "no full fine-tuning and no multi-node training". One rented GPU is available.
2. **Budget:** The first version has about $10,000 for data labels, training and offline evaluation. Serving is a separate budget.
3. **Base model:** The base is an instruction-tuned open-source model with about 8 billion parameters and a license that allows commercial use.
4. **Scope:** The bot searches, builds a cart and places an order in text and in English. Refunds and delivery support go to existing flows.
5. **Traffic:** The launch market has 100,000 conversations a day with 6 customer turns each. Peak traffic is 5 times the average.
6. **Latency:** The first useful text appears within 2.5 seconds at p95.
7. **Menu data:** Merchants supply structured options and prices. Allergen fields exist but are often incomplete.
8. **Allergy policy:** Missing allergen data counts as unknown, and unknown is never presented as safe. The bot will not add an item that has a declared conflict with an active allergy.
9. **Checkout:** The customer confirms a cart screen drawn by the server. The model never charges a card.
10. **Existing systems:** Search, menu, cart, pricing and payment services already exist and are called as tools.
11. **Round length:** The answer is planned for 60 minutes, because the reports give that length for ML rounds.
