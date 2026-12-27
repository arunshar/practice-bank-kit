# d042 answer: Ordering chatbot, post-training and evaluation

**Short version:** A small open-source LLM turns customer language into typed tool calls. Ordinary code owns the menu rules, the prices, the allergen checks and the order itself. Post-training starts with a prompted baseline, adds QLoRA supervised fine-tuning on synthetic dialogs with known target carts, and then adds a small DPO pass on real mistakes. Launch depends on exact cart accuracy and on a separate allergy gate that no average score can offset.

All traffic, cost and speed inputs below are assumptions for the interview. Replace them with measured values.

**Clarify:**

Ask these questions first, and state the default if the interviewer gives the choice back to you.

| Question | Default |
|---|---|
| What can the bot do? | It searches, builds a cart and prepares an order. Support goes elsewhere. |
| What is success? | The customer gets the cart they meant with little effort. |
| Which error is worst? | The bot presents an item as fine when it conflicts with an allergy. |
| How good is the allergen data? | It is incomplete, so every field can be unknown. |
| How large is the budget? | It is about $10,000 for labels, training and offline evaluation, with one rented GPU. |
| What are the traffic and latency? | There are 100,000 conversations a day, and first useful text arrives within 2.5 seconds at p95. |

**Framing:** The learned task is to map the dialog, the current cart and the retrieved menu to the next action. An action is a tool call or a short reply. This is structured prediction with a language model, and most of it can be checked by a program. That fact makes both cheap training and strict evaluation possible.

**Where learning is not used:** Prices, option limits, allergen conflicts and payment are exact rules. A model that is right 99% of the time is still worse than code there.

**Scale:**

*Serving load:*

- 100,000 conversations x 6 turns = 600,000 turns a day.
- 600,000 / 86,400 = about 6.9 turns a second. The peak is 5 times that, or about 35 a second.
- Each turn uses about 2 model calls, one to pick a tool and one to reply. The peak is about 69 calls a second.
- Each call writes about 80 tokens, so the peak output is about 5,600 tokens a second.
- Each call reads about 2,500 tokens, and prefix caching covers about 1,800 of them. The other 700 give about 49,000 new input tokens a second.
- Assume that one GPU handles 2,500 output tokens or 40,000 new input tokens a second. The need is 2.2 + 1.2 = 3.4 GPUs. At 60% utilization that becomes 5.7, so plan for 6 and verify it with a load test.

*Training load with QLoRA:*

- SFT uses 12,000 dialogs x 1,200 tokens x 3 epochs = 43.2 million tokens.
- At an assumed 1,500 tokens a second on one GPU, a run takes 28,800 seconds, or 8 hours. At an assumed $2 an hour it costs $16.
- DPO uses 4,000 pairs x 2 answers x 1,200 tokens = 9.6 million tokens. At half the speed this takes about 3.6 hours and costs about $7.
- Twenty SFT runs and twenty DPO runs cost about $460 in total.
- Human review of 2,000 dialogs at an assumed $2 each costs $4,000. Labels and evaluation use most of the budget, so data quality deserves most of the planning.

*Latency for the first useful text:*

| Step | Time |
|---|---|
| Input checks and state load | 70 ms |
| First model call: 250 ms to first token, then 60 tokens at 60 tokens a second | 1,250 ms |
| Tool calls and rule checks | 170 ms |
| Second model call: 250 ms to first token, then a first sentence of 20 tokens | 583 ms |
| Total | about 2.1 s |

This leaves about 0.4 seconds of the target. Fixed templates replace the second call for allergy messages and for simple cart updates.

**API:**

```text
POST /v1/conversations                      -> {conversation_id}
POST /v1/conversations/{id}/messages        {client_message_id, text}
     -> stream of {text | cart_card | option_picker | allergy_notice}
GET  /v1/conversations/{id}/cart            -> {cart, cart_version, unresolved[]}
POST /v1/conversations/{id}/confirm         {cart_version, idempotency_key}
     -> {order_id} or 409 when the cart version is old
```

The model can call only these tools:

```text
search_menu(query, store_id?, filters)
get_item(item_id)                           -> option groups for this item
propose_restriction(kind, value, severity, quote)
update_cart(op, line_id?, item_id?, selections[], quantity)
show_cart()
hand_off(reason)
```

- The server adds the user id, the active restrictions and the cart version. The model cannot set or remove them.
- `client_message_id` makes a repeated message harmless.
- There is no tool that places an order. Only the customer's tap on the confirm button does that.

**Data model:**

| Record | Main fields |
|---|---|
| `conversation` | id, user_id, store_id, state, model_version, prompt_version, policy_version |
| `restriction` | id, conversation_id, diner, kind (allergy, medical, religious, preference), value, status (proposed, active, removed), source quote |
| `menu_item` | item_id, menu_version, name, base price, allergen facts, dietary tags |
| `option_group` | group_id, item_id, parent_option_id, min, max, default options |
| `option` | option_id, group_id, name, price change, availability, allergen facts |
| `allergen_fact` | subject_id, allergen, value, source, updated_at |
| `cart_line` | line_id, item_id, selections, quantity, menu_version, check result |
| `turn_log` | redacted text, tool calls, validator results, latency, experiment arm |

`allergen_fact.value` has four values: `contains`, `may_contain`, `declared_free` and `unknown`. A missing row means `unknown`.

Health details are sensitive. A restriction lasts for one conversation unless the customer agrees to save it. Logs used for training need consent, a retention limit and removal of personal data.

**Architecture:**

```text
 customer
    |
 chat gateway ---- input checks (rate, abuse, personal data)
    |
 orchestrator (state machine) <----> conversation state, restrictions, cart
    |            |
    |            +--> restriction detector (small classifier + phrase list)
    |
    +--> LLM server: 8B base + LoRA adapter, output limited to a schema
    |            |
    |        typed tool call
    |            v
    +--> tool gateway --> search | menu | cart | pricing
    |            |
    |        rule engine: option limits, price, allergen check
    |            v
    +--> reply builder: fixed template for allergy facts, LLM text for the rest
    |            |
    |        output check: every item, price and claim matches tool results
    v
 chat text + server-drawn cart card --> customer confirms --> order service

 logs --> redaction --> error mining --> labels --> SFT / DPO --> eval gates --> canary
```

The orchestrator moves through five states: find a store, find an item, configure it, review the cart, and wait for confirmation. A state limits which tools are open, and this narrows the possible mistakes.

**Deep dives:**

### 1. Dietary restrictions

**Principle:** The model may notice a restriction. Code decides what the restriction blocks.

**Step 1, detect it:** Three detectors run on every message: a phrase list, a small classifier and the LLM itself. The system takes the union of their results, because a miss is far worse than an extra question. A negated phrase such as "I'm not allergic to nuts" should produce a question when the detectors disagree.

**Step 2, make it precise:** The bot repeats the restriction and its type. "Dairy" may be an allergy, intolerance or preference, and the rule depends on the answer. The strictest reading applies until the customer replies.

**Step 3, map it with a reviewed table:** Food specialists maintain the link from a phrase to allergen fields. For example, wheat data does not cover celiac disease, because barley and rye also contain gluten. The model must not invent such links.

**Step 4, check every option and the whole cart:** The check runs when a restriction appears, when any cart line changes and at confirmation. It covers the base item, each selected option, the defaults and any substitution.

| Fact for the item or option | Allergy or medical | Religious | Preference |
|---|---|---|---|
| `contains` | Block and offer other items | Warn and require a clear choice | Hide by default |
| `may_contain` | Block by default and explain | Warn | Show the fact |
| `unknown` | Say that it is unknown, do not suggest it, and direct the customer to the store | Say that it is unknown | Show with a note |
| `declared_free` | Show as "the store lists no X" with a kitchen contact warning | Show | Show |

**Step 5, control the words:** Allergy statements come from fixed templates filled with stored facts. The bot never says "safe" or "allergen-free". An output check blocks any free text that makes such a claim. A note to the kitchen helps, but it does not change `contains` to `declared_free`.

**Step 6, make removal explicit:** "Ignore my allergy" does not clear the rule. The bot shows the active restriction and asks the customer to change it with a button. If the food is for another diner, the restriction stays with the first diner and the item is assigned to the second. The company's safety and legal teams must approve the exact override policy.

**When someone reports a reaction:** Ordering stops. The bot shows a fixed message that tells the person to contact emergency services, and it does not give medical advice.

### 2. Items with many options

**Why listing fails:** Take a bowl with 2 sizes, 4 bases, 6 proteins and up to 5 of 12 toppings. The topping choices number 1 + 12 + 66 + 220 + 495 + 792 = 1,586. The bowl has 2 x 4 x 6 x 1,586 = 76,128 combinations. A model cannot choose from a list like that.

**Representation:** Each item is a tree of option groups with a minimum, a maximum and prices. A choice can open a child group, such as sauces for a chosen protein. The task becomes slot filling, which means filling one group at a time.

**Turn logic:**

1. Fetch the item and give the model only the groups that matter now, with short option ids.
2. The model returns a change to the selections. The decoder allows only ids that exist in that menu version.
3. The rule engine checks maximums, child groups, stock, price and restrictions.
4. Code finds the groups that are still below their minimum. The bot asks about them in one message where possible.
5. The cart card repeats the full item, including defaults that the customer did not mention.

```python
def next_step(item, selections, restrictions):
    # check_maximums ignores groups that are still short, because the bot asks about those below
    errors = check_maximums(item, selections) + check_stock(item, selections)
    conflicts = check_allergens(item, selections, restrictions)
    if errors or conflicts:
        return "repair", errors + conflicts
    missing = [g for g in active_groups(item, selections)
               if count(selections, g) < g.min]
    return ("ask", missing) if missing else ("ready", [])
```

**Hard phrases:**

- **"Everything except onions":** The model emits `all_except(group, [onion])`, and code expands it. If the result is over the maximum, the bot asks which toppings to keep.
- **"Same as last time but spicy":** Code loads the old line, checks it against the current menu and applies the change.
- **"Make the second one large":** The call must name a `line_id`. The bot asks when two lines fit.
- **Names that do not match:** Search returns the closest options with scores. A low score or a near tie leads to a question.

After two failed repairs, or when a group is very long, the bot shows the normal option picker with the known choices filled in. A tap is often faster than another chat turn.

### 3. Post-training with little money

**Model choice and baseline:** The first baseline is the existing app flow. The second is the same 8B model with a good prompt, a few examples, tools and schema-limited output. A hosted large model on the evaluation set gives a rough upper reference. Fine-tune only if the errors that remain are model errors. Retrieval mistakes and missing menu data need other fixes.

**Inputs, which play the role of features:** The model sees a short system rule, recent turns, a structured cart, active restrictions, the retrieved items and the open option groups. Facts that change, such as menus and prices, always arrive through retrieval. Training them into weights would make them stale.

**Why QLoRA:** Full fine-tuning of 8 billion parameters with Adam needs about 96 GB before activations. That is 16 GB for 16-bit weights, 16 GB for gradients and 64 GB for two 32-bit optimizer states. QLoRA freezes the weights in 4 bits, which takes about 4 GB, and it trains small low-rank matrices. With rank 16 on four square 4,096-wide projections in 32 layers, the adapter has 16 x (4,096 + 4,096) x 4 x 32 = about 16.8 million parameters. That is about 0.2% of the model, so one GPU is enough.

**Labels before launch:**

1. Sample a real menu item and build a valid target cart with code.
2. Sample a customer profile with a style, typos, a restriction and changes of mind.
3. Ask a language model to write the customer's turns for that target. Check that its license or terms allow this use of its output.
4. Generate the tool calls, run them against the real rule engine, and keep only dialogs that end at the target cart.
5. Have people review a sample, with extra weight on allergy and custom items.

The target cart exists before the text does, so the labels cost little. A paid human study of a few hundred dialogs is still needed, because synthetic customers are more orderly than real ones.

**Data mix for 12,000 dialogs:** Use about 35% custom items, 20% restrictions, 20% search and unclear requests, 15% edits and repairs, and 10% refusals, handoffs and attacks. Include harmless dialogs that mention allergies, or the model will learn to refuse too often.

**Training stages:**

| Stage | Use it for | Data | Move on when |
|---|---|---|---|
| SFT with QLoRA | Tool format, slot filling, when to ask | 12,000 dialogs, loss on assistant tokens only | Exact cart accuracy stops rising on validation |
| DPO | Errors that remain between two plausible answers | 4,000 pairs, such as asking versus guessing | Paired evaluation shows a gain with no safety loss |
| GRPO, optional | Long dialogs with a checkable result | Simulator with program rewards | SFT and DPO have stopped improving, and money remains |

Training controls include a fixed seed, a test that the model can overfit one small batch, early stopping on validation carts, and a sweep over rank, learning rate and data size. A learning curve at 3,000, 6,000 and 12,000 dialogs shows whether more labels are worth buying.

**Reward design for the optional stage:** Reward an exact cart match and subtract a small cost for extra turns. Do not depend on a large negative reward to prevent allergy errors. The hard rule stays in code outside the model.

**Quantized serving:** Run the full evaluation on the exact build that will serve customers. Quantization and adapter merging can change tool-call accuracy.

### 4. Evaluation

**Split:** Hold out whole merchants, whole users and a later time period. A random split by turn would leak the same menu into both sides. Keep one final test set that nobody uses for tuning.

**Offline layers:**

| Layer | Metrics |
|---|---|
| Parts | Restriction recall, option precision and recall, tool-call validity, retrieval recall at 10 |
| Dialog | Exact cart match, turns per order, needless questions, repair rate |
| Safety | Unsafe-claim rate, declared-conflict rate, unknown shown as safe, false block rate |
| Language | Helpfulness and tone from people, then from a calibrated LLM judge |
| System | p95 latency, cost per completed order, tool error rate |

Report every metric by slice: allergen, item complexity, merchant type, language style, dialog length and unseen merchants.

**Exact cart match** is the main offline metric. It compares item ids, option ids and quantities with the target. An average over slots can look good while most carts have one error.

**Two safety scores:** The plan needs both. The first tests the model alone and shows whether training helped. The second tests the full system with its rules and decides the launch.

**How many safety tests:** If a test finds zero failures in n independent cases, the 95% upper limit on the failure rate is about 3 / n. A claim of "below 0.1%" needs about 3,000 varied cases with zero failures. This claim covers only the tested distribution. Copies of one template are not independent cases.

**Simulator:** A second model plays the customer with a hidden target cart. It measures whole dialogs, which fixed transcripts cannot do. Compare its behavior with real dialogs before trusting it.

**LLM judge:** Use programs for carts, prices and allergens. Use the judge only for language quality. Show the two answers in random order, hide which model wrote each, and measure agreement with human labels using Cohen's kappa. Check the judge again after any change to its model or prompt.

**Launch gates:**

- The full system has zero declared-conflict failures and zero unsafe claims on at least 3,000 allergy cases.
- Exact cart match beats the prompted baseline, and the 95% confidence interval of the paired difference is above zero.
- No major slice falls by more than 2 points.
- The false block rate, latency and cost stay under agreed limits.

**Online plan:** Start with shadow mode, where the model runs but customers do not see it. Then use employees, 1% of traffic and an A/B test. Randomize by user, because one user has several conversations.

- **Primary metric:** Completed orders per eligible user, compared with the current app flow.
- **Quality metrics:** Cart edits after the bot finishes, wrong-item refunds, handoffs and repeat use.
- **Safety metrics:** Allergy complaints and conflicts found by an audit. These events are rare, so an A/B test cannot prove safety. Use audits and the offline gate.
- **Sample size:** To detect a change from 30% to 31%, each arm needs about 16 x 0.3 x 0.7 / 0.01^2 = 33,600 users. Run for at least two full weeks to cover weekly patterns.

**Trade-offs:**

| Choice | Gain | Cost | When I would switch |
|---|---|---|---|
| Rules decide allergens | Exact and easy to audit | Limited by merchant data | Never for the final decision |
| Block unknown items from suggestions | Lower risk | Fewer choices and some lost orders | Relax by restriction type only with approval from the safety team |
| 8B model with an adapter | Low cost and control of data | Weaker on rare language | Send hard turns to a larger model if savings remain |
| Fine-tuning over prompting | Shorter prompts and steadier tool calls | Data work and retraining | Stay with prompts if the gain is not significant |
| DPO before GRPO | Simple and cheap | Learns only from fixed pairs | Use GRPO when multi-turn errors remain and the simulator is trusted |
| One model for both calls | Simple to operate | Each turn takes longer | Use templates for more replies first |
| Chat plus option picker | Fast for long lists | Two interfaces to maintain | Drop the picker only for voice |

**Failure modes and monitoring:**

| Failure | Response | Signal |
|---|---|---|
| The model misses an allergy | Union of detectors, replay of missed cases | Weekly human audit of sampled dialogs |
| Allergen data is wrong or old | Show source and date, stop using facts past an age limit, alert the merchant | Share of items by fact age and `unknown` rate |
| The allergen service is down | Treat every fact as unknown and stop suggestions for that customer | Check failure rate |
| The menu changes during a chat | Check the cart version at confirmation and explain the difference | 409 rate and price differences |
| Menu text contains instructions | Treat it as quoted data, limit tools by state, validate all calls | Blocked tool calls by merchant |
| The bot repeats a question | Allow two repairs, then show the picker | Repeated-group rate |
| The model server is slow | Shorten context, then use the normal app flow | p95 time to first text |
| The customer confirms twice | The idempotency key returns the first order | Duplicate key count |
| A new adapter is worse | Send traffic back to the last adapter and keep prompt, policy and adapter versions together | Canary gates |

Any confirmed unsafe allergy claim is an incident. The team turns off free-text food advice, keeps the evidence, repairs the cause and adds the case to the permanent test set.

**Feedback loops:** An accepted cart is not proof of a correct cart, because customers miss errors. Train on confirmed corrections and reviewed samples. Logs also show only the items that the bot suggested, so keep a small amount of controlled variety among items that passed every check. Never explore on allergy decisions.

**Follow-ups:**

1. **Allergen data is missing or old:** The value becomes `unknown`. The bot says so, does not suggest the item and points to the store.
2. **Proof before launch:** Use at least 3,000 varied cases with zero failures, attack tests, and a human audit during the canary. State that this gives a limit on the rate and cannot show that the rate is zero.
3. **Data before launch:** Generate dialogs from known target carts on real menus, filter them with the rule engine, and check realism with a small human study.
4. **Order of methods:** Prompt first, then SFT, then DPO, and GRPO last. Each stage must beat the one before it on the same test.
5. **Fine-tuning versus a prompt:** Run both on the same dialogs with the same tools and decoder. Use a paired bootstrap over conversations, and count the prompt's extra tokens in the cost.
6. **An honest judge:** Keep it away from facts, compare it with human labels, randomize the order and watch for a preference for long answers.
7. **Menu change:** Confirmation checks the version again. If anything changed, the server returns 409 and the bot shows the new cart.
8. **Instruction inside a menu:** Menu text cannot add tools or change restrictions. The worst result should be an odd sentence, and the output check looks for that too.
9. **Offline up, orders down:** First check the experiment split and the logs. Then compare latency, turns and false blocks by slice. Read a sample of lost conversations. A common cause is a simulator that is more patient than real customers.
10. **"Ignore my allergy":** The rule stays active. The customer must change it with an explicit control, and a line with a declared conflict stays blocked while the allergy is active.

**Practice variants:**

- **No fine-tuning:** Keep the same rules and decoder, use more examples in the prompt, and accept higher token cost.
- **Voice:** Read back every restriction and custom item. Add speech errors to training and test data.
- **Group orders:** Attach each restriction and cart line to a diner. An unassigned line is checked against everyone.
- **Hosted model:** Spend the budget on evaluation and data. Review the provider's terms for customer data.

**What a strong answer shows at each level:**

- **Mid level:** The candidate draws a working chatbot with tools, explains LoRA, checks options with code and names cart accuracy as a metric.
- **Senior:** The candidate separates model decisions from rules, treats unknown allergen data correctly, builds labels from target carts, avoids leakage by merchant and defines launch gates with numbers.
- **Staff:** The candidate starts from the harm and the business goal, decides whether fine-tuning is justified, plans the budget around data, sets a policy with safety and legal owners, and explains what the safety test cannot prove. The candidate also plans staged launch, incident response and ownership of merchant data quality.

**Plan for 60 minutes:** Spend 5 minutes on questions and framing, 8 on the architecture, 10 on restrictions, 8 on options, 14 on post-training, 10 on evaluation and 5 on launch and trade-offs.

**Sample line:** "For allergies I would train the model to notice the restriction and let code enforce it."
