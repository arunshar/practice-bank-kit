# Solution n016: Design prompts for a task and write the evaluation code around them

The source describes the round and does not name the task. This solution answers the practice version in question.md, and the same harness fits most tasks with a checkable answer. Every test uses a stub in place of a model, so no number here measures a real model.

**Clarifying questions:**

- Do I build the cells from nothing, or does the notebook hold a cell that I must debug?
- What is the exact output, and may a message have two labels?
- Is there labeled data, and who wrote the labels?
- Does one kind of error cost more than another? A missed bug report may cost more than a misrouted thank-you note.
- Which model and client does the notebook supply, and what are the rate limit and the budget?
- Should an unreadable output count as wrong, or go to a person?
- May a model grade outputs, or is exact match enough?

**Brute force:** Write one prompt, loop over the examples one at a time, and check whether the gold label appears somewhere in the output. The loop makes $n$ calls for $n$ examples, and it takes $n$ times the latency of one call. The method has three faults. "This is not a bug" counts as "bug", one exception loses the whole run, and a single accuracy number hides how uncertain it is.

**Optimal approach:** The key insight is that a prompt is a guess and the harness is the measurement. Build the measurement first, and then change one thing in the prompt at a time.

1. **Prompt designs:** The `plain` prompt is the baseline. The `defined` prompt adds the meaning of each label, a rule for messages that fit two labels, and a statement that the message is data. The `defined_with_shots` prompt adds four shots on the borders between labels. For example, an invoice page that shows an error is a bug. The `defined` step adds several things at once, so if it changes the score, add them one at a time to find the cause. The last step changes only the shots.
2. **Output contract:** The model may write its reasoning first, and it puts the final answer in one tag. The parser reads only the last complete tag pair and accepts only a listed label. It never guesses from loose text.
3. **Escaped input:** The message text is escaped, so it cannot close its own tag or add a fake answer tag to the prompt.
4. **Failure handling:** Each example ends as `ok`, `unparsed` or `error`. The run always finishes, and the raw output is kept for reading later.
5. **Clean data split:** Prompts are chosen on the dev set. The winner runs on the test set after the choice, and shots may not appear in either set.
6. **Paired comparison:** Both prompts see the same examples, so examples where they agree say nothing about which one is better. The sign test looks only at the examples where exactly one prompt is right. If the prompts were equally good, each such example would be a fair coin flip.

After the first run, read the wrong records before you edit the prompt. Group them by gold label and prediction, find the largest group, and write one rule or one shot for it.

**Why it is optimal:** Treat the model as a black box. If the harness skips one example, the accuracy depends on whether that unseen answer is right, and it can differ by $1/n$. An exact accuracy on $n$ examples therefore needs at least $n$ calls for each prompt. `evaluate` makes exactly $n$ calls when no call fails. The selection step makes $tn_d + n_t$ calls for $t$ templates, $n_d$ dev examples and $n_t$ test examples. Methods that stop weak prompts early can use fewer calls, but they give up the exact dev score of every prompt.

**Complexity:** Let $n$ be the number of examples, $L$ the number of labels, $a$ the attempt limit and $w$ the number of workers.

- `evaluate` makes at most $an$ calls. With enough rate limit, the waiting time falls by a factor of about $w$.
- `render_prompt` is linear in the length of the full prompt, which holds the instructions, the labels, the shots and the message.
- `parse_label` is linear in the output length plus the total length of the labels.
- `label_metrics` takes $O(n + L)$ time. `compare_records` takes $O(n)$ time, plus the sum of up to $n/2$ binomial terms on large integers.
- Records take $O(n)$ space, plus the raw outputs.
- `run_cell` sends each distinct prompt once, so it makes at most $tn$ calls. Its own work is linear in the total length of the prompts and the replies, plus the total label length for each of the $tn$ predictions.
- `parse_ticket` is linear in the output length plus the total length of the labels. `handle_message` makes at most three calls.
- `disagreements` takes the time of `compare_records`, because it calls that function for the input checks, plus $O(n)$.

**Variants:**

1. **The cell that gives wrong outputs:** I print the first two prompts and the raw replies before I read the code. Each symptom points to one line.

   | Symptom | Cause | Fix |
   |---|---|---|
   | All predictions of one template are the same. | The loop overwrites `prompt`, so the placeholder is gone after the first message. Every later call sends the first message again. | `prompt = template.replace(...)` |
   | Two different templates have exactly the same predictions. | The saved replies are stored under the example id only, so the second template reads the replies of the first. | Use the prompt text as the key. |
   | The careful prompt is wrong when the model reasons before it answers. | The pattern finds the first tag, and the model names an option before its final answer. | Read the last complete tag. |

   One bug hides another here. After the first fix, the two templates still have equal scores. After the second fix, the careful prompt still gives "bug" each time in the demo. So I fix one line, rerun the cell and look at the raw replies again.
2. **Structured output and chained calls:** `parse_ticket` accepts only the exact set of keys and types, so later code never sees a half-valid ticket. `handle_message` gives the model one repair call that shows the rejected output. After that a person takes over, because a loop of repairs has no upper limit on cost. Code decides the route from the label. The model never chooses a function or a policy by itself. The second prompt receives the checked fields and the original message, because a wrong first step could otherwise hide the facts from the second step.
3. **Show where two prompts differ:** `disagreements` lists only the examples where the predictions changed. The counts of "fixed" and "broken" are `only_b` and `only_a` of `compare_records`. Read the "broken" rows first, because they show what the new prompt made worse. In the 20-message test with a stub, the second prompt fixes t10, t11, t12, t19 and t20. The sign test gives 0.0625 for five wins and no loss, so 20 inputs are enough for reading errors and too few for a firm claim.
4. **Slow model:** A thread pool fits because the time is spent waiting on the network. `pool.map` returns results in input order. A real client also needs a wait between attempts that grows and has some randomness, plus a cap on requests in flight.
5. **Several samples for each message:** `majority_vote` ignores `None`, and the first label to appear wins a tie. It costs $k$ times as much for $k$ samples, and it helps only when the errors differ between samples. Compare it with one longer reasoning prompt at the same cost.
6. **A model as the judge:** `judge_pair` asks twice with the order swapped. A judge that always prefers the first position gives a tie, so position bias cannot create a winner.
7. **Trust in the judge:** `cohen_kappa` is $(p_o - p_e)/(1 - p_e)$, where $p_o$ is the observed agreement and $p_e$ is the agreement expected by chance. Have people label a sample, and compare the judge with them. Compare two people as well, because their agreement shows how clear the task is.

A real client is one small adapter. I did not run this code, and the notebook in the round supplies its own client and model name.

```python
# Not run. MODEL and the client come from the notebook.
def call_model(prompt: str) -> str:
    reply = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )
    if reply.stop_reason == "max_tokens":
        raise RuntimeError("the reply was cut off")
    return "".join(block.text for block in reply.content if block.type == "text")
```

A cut-off reply will often be cut off again, so raise the token limit when this error appears. The source recommends being able to write this call directly in a cell, and it says that nobody expects exact syntax from memory. Look the names up in the documentation, which is allowed.

**Follow-ups:**

1. **Three points on 100 examples:** I would not ship on that evidence alone. Suppose B wins 9 examples and A wins 6. The sign test gives a p-value of about 0.61, so chance explains the gap easily. The interval for 80 right out of 100 runs from about 0.71 to 0.87. I would collect more examples, mainly of the kinds where the prompts disagree, and look at cost and at the error types.
2. **Thirty prompts on dev:** The best of 30 noisy scores is too high on average, because the choice favors lucky prompts. I report the test score of the winner. If I look at the test set and then edit the prompt again, that set has become a dev set and I need a new one.
3. **Unparsed outputs:** I read ten of them first. If the answer is clear and the format is loose, I fix the format instruction or use structured output when the client offers it. If the tag is missing because the reply was cut off, I raise the token limit. If the model invents a label, the label list may lack a needed class. I never loosen the parser so far that it has to guess, and I report the unparsed rate beside the accuracy.
4. **Instructions inside the message:** Escaping stops a message from breaking the tag structure. It does not stop the model from obeying the words. The `defined` prompt says that the message is data, which lowers the risk without removing it. I add attack messages with known gold labels as their own test group and report that score alone. The parser also limits the damage, because it can return only a listed label.
5. **Wrong gold labels:** I read the examples that every prompt gets wrong, because they hold many labeling errors. Two people relabel a random sample without seeing the old label, and kappa measures their agreement. I also relabel some examples that the model got right, since checking only the misses pushes the score up. After a fix, I run all prompts again on the corrected set.
6. **Model as a judge:** I use it when no exact check exists, such as for the quality of a summary. Known risks are a preference for position, for length and for answers in the judge's own style. I give it a narrow question, swap the order, and check it against human labels before I trust it. When code can check a property, I use code.
7. **Cheap and repeatable runs:** I cache outputs under a key made of the model name, the settings, the full prompt and the sample number. I store the raw outputs, the prompt text and the data version, so I can score old outputs again without new calls. A low temperature reduces variation, but it does not promise identical outputs. I start with 20 examples to catch simple errors and then run the full set.
8. **Skewed labels:** A prompt that answers "other" every time already scores 90 percent. I show that baseline, the recall and precision of each label, and macro F1. For rare labels I collect extra examples, and I say clearly that the set no longer matches live traffic.
9. **Wrong outputs without an error:** I take one input and follow it by hand: the final prompt text, the raw reply, the parsed answer and the gold label. Most silent errors show in the prompt text or in the raw reply. Then I run two inputs and two templates, because shared state needs at least two of each to appear. I check that the number of model calls equals the number of distinct prompts. At the end I keep the failing input as a test.
10. **Chained calls:** An error in the first call spreads to the later ones, and each call adds cost and waiting time. If each of two steps is right 90 percent of the time and the errors are independent, both are right 81 percent of the time. So I check the output of each step with code before the next call, and I keep the original text available. I score each step alone with gold inputs, and I also score the whole chain. I log the input and the output of every step under one id. When one prompt does the job as well, I use one prompt.
11. **Prompt versions:** I keep each template as data with a name, and I never edit an old version in place. The record of a run stores the template name, a hash of its full text, the model name, the settings and the version of the data set. Code review covers prompt changes as well. A new version must pass the same dev set, and I show its list of differences from the current one in the review.

**Pitfalls:**

- Searching for the label name in free text accepts "this is not a bug".
- Reading the first tag fails when the model names an option and then changes its mind.
- Escaping `&` after `<` turns `&lt;` into `&amp;lt;`.
- Dropping failed or unparsed records from the denominator makes a fragile prompt look strong.
- A shot that is also an evaluation example leaks its answer.
- A saved reply that is stored without the full prompt in its key makes two prompts look equal.
- JSON that parses can still be wrong. Check the keys, the types and the allowed values.
- Two overlapping intervals do not show that two prompts are equal. The paired test is the right tool, because both prompts saw the same examples.
- A catch-all `except` around the model hides programming errors as well. A real harness catches only the client's own temporary errors and prints the error rate.

**How to say it in the interview:**

1. "First I will fix the output format and the metric with you, and I will read ten examples before I write a prompt."
2. "I will build a small harness with a stub model, so I can test the parser and the scores without paid calls."
3. "My baseline is a one-line prompt. Then I add label definitions, and then a few border cases as shots, one change at a time."
4. "Every example ends as ok, unparsed or error, and all three stay in the denominator."
5. "I read the errors by group on the dev set, edit the prompt, and compare with the old one on the same examples."
6. "At the end I run the winner on the held-out set, and I report the score with its interval, the unparsed rate and the main remaining error."

**How to practice:**

- Build the loop once in a real notebook: 20 inputs, two prompt versions, an automatic score and the list of differences.
- Write one prompt that returns XML tags and one that returns JSON. Parse both, and pass the result to a second function.
- Plant one of the three cell bugs in your own code a day before, and find it from the outputs alone.
