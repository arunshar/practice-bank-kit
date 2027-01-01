# l031: solution

The source gives the signature, the two draws, the trap and one follow-up about shards. The variants and the other follow-ups are additions for this bank.

**Clarifying questions:**

- Should the draw be uniform over the classes, or proportional to the class sizes? I ask this first. The source names it as the best opening question, because teams use the word "stratified" in different ways.
- Is every example of the chosen class equally likely? The source says yes.
- May the same example come back, or should I draw without replacement?
- What should happen with a class that has no examples? Should I skip it or raise an error?
- Does the JSON fit in memory, and how many samples do you want from one load?
- Should I return the label together with the example?
- May I pass in the random source, so that a test can fix the seed?

**Brute force:** Build a table of equally likely tickets. Let $C$ be the number of non-empty classes, let $n_c$ be the size of class $c$, and let $L$ be the least common multiple of the sizes. Give each class $L$ tickets, and give each of its examples $L / n_c$ of them. A uniform ticket then has the right distribution. The table needs $C \cdot L$ entries, and $L$ can be huge, so this works only for tiny inputs. The tests use it to get exact probabilities.

**Optimal approach:** Follow the definition with two uniform draws. The first draw picks one of the non-empty labels. The second draw picks a position in that class's list of examples. The two draws are independent, so example $j$ of class $c$ has probability

$$P(c, j) = \frac{1}{C} \cdot \frac{1}{n_c}.$$

The probabilities of one class add up to $1/C$, whatever its size. The code drops empty classes first, because a draw that lands on one could not return an example.

**The second version:** `uniform_sample` gives every example the same chance. It adds up the sizes, draws one position below the total $N$, and walks through the classes to find the class that holds this position. It never builds the flat list. A class then comes up with probability $n_c / N$.

**The difference in 30 seconds:** "Uniform over classes gives every class the same share of the draws, so a rare class is seen as often as a common one. Uniform over examples gives a class a share equal to its size, so the large classes dominate. With four cats and one dog, the dog comes up half of the time under the first rule and one time in five under the second. A random choice from the flattened data is the second rule."

**Why it is optimal:** A dictionary offers no access by position, so a single call has to walk over the labels to pick one uniformly. The code does this walk once, and it never touches the examples apart from the one that it returns. I claim this only for a dictionary as the input. If the labels were already in a list, the call could pick a random label and pick again when that class is empty. This also gives the right distribution, and it takes $O(1)$ expected time when most classes have examples. Many calls on the same data can share the walk, which is variant 7. For JSON text, the parser must read the whole text, because any unread character could make the JSON invalid.

**Complexity:** Let $N$ be the number of examples. In this table, $C$ counts all labels, including the empty ones, because the code looks at each label once.

| Function | Time | Extra space |
| --- | --- | --- |
| `stratified_sample` | $O(C)$ expected | $O(C)$ |
| `uniform_sample` | $O(C)$ expected | $O(1)$ |
| `load_buckets` | linear in the length of the text, in expectation | the parsed data |
| `ClassBalancedSampler` setup | $O(C + N)$ | $O(C + N)$, because it copies the lists |
| `ClassBalancedSampler.sample` | $O(1)$ expected | $O(1)$ |
| `summarize_shard` with $m$ records | $O(m)$ expected | $O(C)$ |
| `pick_from_shards` with $S$ shards | $O(C \cdot S)$ expected | $O(C \cdot S)$ |

The word "expected" covers hashing, and it also covers the random generator. `randrange` rejects a few random bit patterns to stay exactly uniform.

**Variants:**

- **Even batch:** Independent draws give uneven counts in a small batch. `balanced_batch` gives each class $\lfloor k / C \rfloor$ places for a batch of $k$, and it gives the remaining $k \bmod C$ places to distinct random classes. It then shuffles the places. By symmetry, each place still has every class with probability $1/C$. Choosing the extra classes in a fixed order would favor the first labels, above all when $k < C$. The function costs $O(N + k)$ here because it validates and copies its input, and a class would do that only once.
- **No early repeats:** Keep a list of unused examples for each class. Pick a uniform position, swap that example with the last one, and pop it. This removes a random element in $O(1)$. When the list is empty, refill it from the class. The copy costs $n_c$, and it pays for the next $n_c$ draws, so a draw takes $O(1)$ amortized time.
- **Each example once:** Use the same swap-and-pop step, and also remove a class when it runs out. The small classes run out first, so the end of the sequence comes only from large classes. The sequence as a whole is therefore not balanced. For `{"a": [1, 2], "b": [3]}`, the order 3, 1, 2 has probability $\frac{1}{2} \cdot \frac{1}{2} = \frac{1}{4}$, and the order 1, 2, 3 has probability $\frac{1}{2} \cdot \frac{1}{2} \cdot \frac{1}{2} = \frac{1}{8}$.
- **Partial balancing:** The class weight is $n_c^{\alpha}$. The value $\alpha = 0$ gives full balancing, and $\alpha = 1$ gives a uniform draw over all examples. The sampler stores prefix sums and finds the class by binary search in $O(\log C)$. The alias method would make this $O(1)$.
- **Flat rows:** Row $i$ gets the weight $1 / (C \cdot n_{y_i})$, where $y_i$ is its label. This is the form that weighted samplers in training libraries accept. The function counts the labels once and takes $O(N)$ time.
- **Stream:** `pick_from_stream` treats the whole stream as one shard. It keeps one held example and one counter per class. The $n$-th record of a class replaces the held one with probability $1/n$. Record $j$ of a class with $n$ records is held at the end with probability $\frac{1}{j} \cdot \frac{j}{j+1} \cdots \frac{n-1}{n} = \frac{1}{n}$. A final uniform draw picks the class. This is reservoir sampling per class, and it needs $O(C)$ memory. For $k$ independent samples, run $k$ independent copies in the same pass.
- **Reusable sampler:** `ClassBalancedSampler` does the $O(C)$ work once. The key point is that access by position in a Python list takes constant time, and a dictionary does not offer it. The setup turns the non-empty labels and their examples into a list, and a request is then two random positions. It also copies the lists, which protects the sampler from later changes and costs $O(N)$. In the 20-minute round I would offer this class only after the plain function works, because the source warns against spending time on tiny speed gains.

**Follow-ups:**

1. **Shards on disk:** Each worker reads its own shard once. For every class it keeps a counter and one held example, and the $n$-th record of the class replaces the held one with probability $1/n$. The worker then reports the count $n_{c,s}$ and the held example for class $c$ in shard $s$.
   - The final step picks a class uniformly among the classes that occur anywhere. It then picks a shard with probability $n_{c,s} / n_c$ and returns the example held there.
   - An example of class $c$ in shard $s$ gets the probability $\frac{1}{C} \cdot \frac{n_{c,s}}{n_c} \cdot \frac{1}{n_{c,s}} = \frac{1}{C \cdot n_c}$, which is the right value.
   - The source describes the last step as a uniform draw across the shards. That is right only when every shard holds the same number of examples of the class. Take 1 cat in one shard and 9 cats in another. A uniform choice of the shard gives the single cat half of all cat draws, and its fair share is one tenth. I would say this politely, because it is the most interesting point of the follow-up.
   - The network carries only $O(C)$ entries per shard. When one job needs many samples, each worker can hold $k$ independent examples per class, or the data can be written once as one file per class with an index.
2. **Testing a random function:** I test three kinds of facts.
   - **Exact facts:** Every result belongs to the input, an empty class never appears, and the same seed gives the same results.
   - **Frequencies:** With a fixed seed and $n$ draws, the count of a pair with probability $p$ should be near $np$. Its standard deviation is $\sqrt{np(1-p)}$, and the tests allow six of them. The expected values come from the ticket table.
   - **Independence:** I also count pairs of neighboring draws. A sampler that takes turns between the classes has perfect frequencies and fails this check.
3. **Effect on the model:** The model trains as if every class had the prior $1/C$. With the natural share $\pi_c = n_c / N$, its scores for rare classes are too high for real traffic.
   - **During training:** Weight the loss of class $c$ by $C \pi_c$, which is what `correction_weights` returns. The expected weighted loss is $\sum_c \frac{1}{C} \cdot C \pi_c \cdot \bar{\ell}_c = \sum_c \pi_c \bar{\ell}_c$, the plain average loss. Here $\bar{\ell}_c$ is the mean loss of class $c$. This keeps the objective natural, so it also removes the extra emphasis on rare classes. Balancing then only changes the noise of the gradient.
   - **After training:** Keep the balanced loss and add $\log \pi_c$ to the logit of class $c$ before the softmax. By Bayes' rule this replaces the uniform prior with the natural one.
   - **Evaluation:** I keep the validation and test sets at the natural class mix. I report metrics per class next to the overall metric.
4. **Tiny classes:** With classes of 3 and 1000000 examples, each rare example has probability $1/6$ per draw, and each common one has probability $1/2000000$. The model can memorize the three rare examples, and it sees most common examples rarely. I would use partial balancing with $\alpha$ between 0 and 1, augment the rare class, or collect more data for it. I would choose $\alpha$ on a validation set.
5. **Large file:** One JSON object is a poor format here, because a standard parser loads all of it. I would read it once with a streaming parser and write one file per class with one example per line. I would also store the byte offset of each line. A request then picks a class, picks an offset, seeks, and reads one line. The offsets take 8 bytes per example. If random disk reads are too slow, I would shuffle each class file once and read it in order.
6. **Parallel workers:** Workers that start with the same seed return the same examples, so the data is silently repeated. I give each worker its own generator, seeded from the base seed, the epoch and the worker number. For sampling without repeats, I also split each class among the workers. Threads that share a `NoRepeatSampler` need a lock, because the swap and the pop must happen together.
7. **Changing data:** Adding is an append. For removal, I keep a map from example identifier to its position in the class list. I move the last example into the gap, update its position, and pop the end. I use the same trick on the list of labels when a class becomes empty, and I add the label again when an example arrives. Each operation takes $O(1)$ expected time.

**Pitfalls:**

- `random.choice` on the flattened data is the trap that the source names. It gives class $c$ the probability $n_c / N$, which is the imbalance that the task wants to remove.
- `random.choice` on a dictionary does not work, because it looks up an integer position as a key.
- An empty class makes the second draw fail, and the failure appears only on some requests. Filter it at setup and report it.
- A string is also a sequence in Python. Without a type check, `{"a": "text"}` would return single characters as examples.
- `json.loads` keeps only the last value of a repeated key and gives no warning. The code uses `object_pairs_hook` to find such keys. The parser also accepts `NaN` and `Infinity`, which are not valid JSON, so the code rejects them through `parse_constant`.
- `random.randint(0, n)` includes `n`, and it runs past the end of the list on some draws. `randrange(n)` does not.
- One uniform number must not serve both draws without care. If the same number picks the class and the example, the two choices are linked, and some examples can never appear.
- `draw_each_once` checks its input in a normal function and returns a separate generator. A single generator function would raise the error only at the first step.
- "Stratified sampling" often means keeping the natural class shares. This task asks for equal shares, so I say "class-balanced" and confirm the meaning.

**How to say it in the interview:**

1. "Should the draw be uniform over the classes, or proportional to how many examples each class has? You want uniform over classes, so an example of class c has probability one over C times n sub c."
2. "Before I write code, I want to confirm two choices. Each call is independent, and I skip empty classes."
3. "I collect the non-empty labels, pick one, and then pick one example from its list. I do not flatten the data, because a draw from the flat list would favor the large classes."
4. "I pass in the random generator. My test fixes the seed and compares the counts with the exact probabilities, within a few standard deviations."
5. "Let me trace one case by hand: four cats, one dog and an empty class. The dog should come up half of the time."
6. "If the rule changes to uniform over examples, I draw one position below the total size and walk to its class."
7. "If the data sits in shards, each worker keeps one uniform example and a count per class. The final draw weights each shard by its count. I would also mention that balanced training shifts the predicted probabilities, and how to correct that."
