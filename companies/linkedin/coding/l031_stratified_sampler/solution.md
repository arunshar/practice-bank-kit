# l031: solution

The source gives only a short summary. The base task below follows it, and the variants and follow-ups are additions for this bank.

**Clarifying questions:**

- Is every example of the chosen class equally likely?
- May the same example come back, or should I draw without replacement?
- What should happen with a class that has no examples? Should I skip it or raise an error?
- Does the JSON fit in memory, and how many samples do you want from one load?
- Should I return the label together with the example?
- May I pass in the random source, so that a test can fix the seed?

**Brute force:** Build a table of equally likely tickets. Let $C$ be the number of non-empty classes, let $n_c$ be the size of class $c$, and let $L$ be the least common multiple of the sizes. Give each class $L$ tickets, and give each of its examples $L / n_c$ of them. A uniform ticket then has the right distribution. The table needs $C \cdot L$ entries, and $L$ can be huge, so this works only for tiny inputs. The tests use it to get exact probabilities.

A second simple method keeps the dictionary and calls `random.choice(list(buckets))` on each request. It is correct when no class is empty, but it copies all labels each time, so a request costs $O(C)$.

**Optimal approach:** Follow the definition with two uniform draws, and keep the data in lists. The first draw picks a position in the list of non-empty labels. The second draw picks a position in that class's list of examples. The two draws are independent, so example $j$ of class $c$ has probability

$$P(c, j) = \frac{1}{C} \cdot \frac{1}{n_c}.$$

The probabilities of one class add up to $1/C$, whatever its size. The key point is that access by position in a Python list takes constant time, and a dictionary does not offer it. The setup therefore turns the keys into a list once. It also removes empty classes, because a draw that lands on one could not return an example.

**Why it is optimal:** A request does a constant number of steps, so its growth rate cannot be improved. The setup must look at every class. If it skipped one class, it could not know whether that class is empty, and the two cases need different probabilities for all the other classes. The parser must also read the whole text, because any unread character could make the JSON invalid.

**Complexity:** Let $N$ be the number of examples. Parsing is linear in the length of the text. The setup takes $O(C + N)$ time and space, because the code copies the lists to protect itself from later changes. Without the copy the setup takes $O(C)$. One `sample()` takes $O(1)$ expected time. The word "expected" is there because `randrange` rejects a few random bit patterns to stay exactly uniform.

**Variants:**

- **Even batch:** Independent draws give uneven counts in a small batch. `balanced_batch` gives each class $\lfloor k / C \rfloor$ places for a batch of $k$, and it gives the remaining $k \bmod C$ places to distinct random classes. It then shuffles the places. By symmetry, each place still has every class with probability $1/C$. Choosing the extra classes in a fixed order would favor the first labels, above all when $k < C$. The function costs $O(N + k)$ here because it validates and copies its input, and a class would do that only once.
- **No early repeats:** Keep a list of unused examples for each class. Pick a uniform position, swap that example with the last one, and pop it. This removes a random element in $O(1)$. When the list is empty, refill it from the class. The copy costs $n_c$, and it pays for the next $n_c$ draws, so a draw takes $O(1)$ amortized time.
- **Each example once:** Use the same swap-and-pop step, and also remove a class when it runs out. The small classes run out first, so the end of the sequence comes only from large classes. The sequence as a whole is therefore not balanced. For `{"a": [1, 2], "b": [3]}`, the order 3, 1, 2 has probability $\frac{1}{2} \cdot \frac{1}{2} = \frac{1}{4}$, and the order 1, 2, 3 has probability $\frac{1}{2} \cdot \frac{1}{2} \cdot \frac{1}{2} = \frac{1}{8}$.
- **Partial balancing:** The class weight is $n_c^{\alpha}$. The value $\alpha = 0$ gives full balancing, and $\alpha = 1$ gives a uniform draw over all examples. The sampler stores prefix sums and finds the class by binary search in $O(\log C)$. The alias method would make this $O(1)$.
- **Flat rows:** Row $i$ gets the weight $1 / (C \cdot n_{y_i})$, where $y_i$ is its label. This is the form that weighted samplers in training libraries accept. The function counts the labels once and takes $O(N)$ time.
- **Stream:** Keep one held example and one counter per class. The $n$-th record of a class replaces the held one with probability $1/n$. Record $j$ of a class with $n$ records is held at the end with probability $\frac{1}{j} \cdot \frac{j}{j+1} \cdots \frac{n-1}{n} = \frac{1}{n}$. A final uniform draw picks the class. This is reservoir sampling per class, and it needs $O(C)$ memory. For $k$ independent samples, run $k$ independent copies in the same pass.

**Follow-ups:**

1. **Testing a random function:** I test three kinds of facts.
   - **Exact facts:** Every result belongs to the input, an empty class never appears, and the same seed gives the same results.
   - **Frequencies:** With a fixed seed and $n$ draws, the count of a pair with probability $p$ should be near $np$. Its standard deviation is $\sqrt{np(1-p)}$, and the tests allow six of them. The expected values come from the ticket table.
   - **Independence:** I also count pairs of neighboring draws. A sampler that takes turns between the classes has perfect frequencies and fails this check.
2. **Effect on the model:** The model trains as if every class had the prior $1/C$. With the natural share $\pi_c = n_c / N$, its scores for rare classes are too high for real traffic.
   - **During training:** Weight the loss of class $c$ by $C \pi_c$, which is what `correction_weights` returns. The expected weighted loss is $\sum_c \frac{1}{C} \cdot C \pi_c \cdot \bar{\ell}_c = \sum_c \pi_c \bar{\ell}_c$, the plain average loss. Here $\bar{\ell}_c$ is the mean loss of class $c$. This keeps the objective natural, so it also removes the extra emphasis on rare classes. Balancing then only changes the noise of the gradient.
   - **After training:** Keep the balanced loss and add $\log \pi_c$ to the logit of class $c$ before the softmax. By Bayes' rule this replaces the uniform prior with the natural one.
   - **Evaluation:** I keep the validation and test sets at the natural class mix. I report metrics per class next to the overall metric.
3. **Tiny classes:** With classes of 3 and 1000000 examples, each rare example has probability $1/6$ per draw, and each common one has probability $1/2000000$. The model can memorize the three rare examples, and it sees most common examples rarely. I would use partial balancing with $\alpha$ between 0 and 1, augment the rare class, or collect more data for it. I would choose $\alpha$ on a validation set.
4. **Large file:** One JSON object is a poor format here, because a standard parser loads all of it. I would read it once with a streaming parser and write one file per class with one example per line. I would also store the byte offset of each line. A request then picks a class, picks an offset, seeks, and reads one line. The offsets take 8 bytes per example. If random disk reads are too slow, I would shuffle each class file once and read it in order.
5. **Parallel workers:** Workers that start with the same seed return the same examples, so the data is silently repeated. I give each worker its own generator, seeded from the base seed, the epoch and the worker number. For sampling without repeats, I also split each class among the workers. Threads that share a `NoRepeatSampler` need a lock, because the swap and the pop must happen together.
6. **Changing data:** Adding is an append. For removal, I keep a map from example identifier to its position in the class list. I move the last example into the gap, update its position, and pop the end. I use the same trick on the list of labels when a class becomes empty, and I add the label again when an example arrives. Each operation takes $O(1)$ expected time.

**Pitfalls:**

- Drawing uniformly from all examples in one list is the most common mistake. It gives class $c$ the probability $n_c / N$, which is the imbalance that the task wants to remove.
- `random.choice` on a dictionary does not work, because it looks up an integer position as a key.
- An empty class makes the second draw fail, and the failure appears only on some requests. Filter it at setup and report it.
- A string is also a sequence in Python. Without a type check, `{"a": "text"}` would return single characters as examples.
- `json.loads` keeps only the last value of a repeated key and gives no warning. The code uses `object_pairs_hook` to find such keys. The parser also accepts `NaN` and `Infinity`, which are not valid JSON, so the code rejects them through `parse_constant`.
- `random.randint(0, n)` includes `n`, and it runs past the end of the list on some draws. `randrange(n)` does not.
- One uniform number must not serve both draws without care. If the same number picks the class and the example, the two choices are linked, and some examples can never appear.
- `draw_each_once` checks its input in a normal function and returns a separate generator. A single generator function would raise the error only at the first step.
- "Stratified sampling" often means keeping the natural class shares. This task asks for equal shares, so I say "class-balanced" and confirm the meaning.

**How to say it in the interview:**

1. "I want equal chances for the classes, and then equal chances inside the class. An example of class c therefore has probability one over C times n sub c."
2. "Before I write code, I want to confirm two choices. I draw with replacement, and I skip empty classes and report them."
3. "At setup I parse the JSON, check that each value is an array, and put the non-empty labels in a list. A request is then two random positions, so it takes constant time."
4. "I pass in the random generator. My test fixes the seed and compares the counts with the exact probabilities, within a few standard deviations."
5. "Let me trace one case by hand: four cats, one dog and an empty class. The dog should come up half of the time."
6. "If we have time, I can show even batches, sampling without repeats, or a single pass over a stream. I would also mention that balanced training shifts the predicted probabilities, and how to correct that."
