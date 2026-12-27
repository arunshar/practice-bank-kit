# g116: Largest group of two-digit numbers that share a digit

**Clarifying questions:**

- Must one digit be in every number, or is it enough that each pair shares some digit? The rule says one digit in every number.
- Do repeated numbers count separately? I assume yes.
- Can the array be empty? I return 0.
- Can I rely on every value being from 10 to 99? The statement says so, and I still reject other values.

**Brute force:** Try every subset and check whether its numbers have a common digit. This takes $O(2^n \cdot n)$ time for $n$ numbers, so it works only as a test for small inputs.

**Optimal approach:** There are only ten possible shared digits. For each number, take its set of distinct digits and add 1 to the count of each. The answer is the largest of the ten counts.

**Why it is correct:** Let $S_d$ be all the numbers that contain digit $d$.

1. Any non-empty $S_d$ is a valid group, because $d$ is in every member. The answer is therefore at least $\max_d |S_d|$.
2. Any valid group has some digit $d$ in all its members, so the group lies inside $S_d$. Its size is at most $|S_d|$, so the answer is at most $\max_d |S_d|$.

The two bounds are equal, and the ten counts are exactly the sizes $|S_d|$.

**Why it is optimal:** Suppose a method skips one number, and all the others are 11. If the skipped number is 11, the answer is $n$. If it is 22, the answer is $n - 1$ for $n \ge 2$. The method must therefore read every number, which takes $\Omega(n)$ time.

**Complexity:** Time is $O(n)$, because each number adds to at most two counts. Extra space is $O(1)$ for ten counters. Checking each of the ten digits against each number is also linear, at about $10n$ steps.

**Variants:**

1. **Every pair shares a digit:** Treat each digit as a point and each number as an edge between its two digits. A number such as 55 is a loop on one point.
   - *Loop in the group:* Every other member must contain that digit, so this is a base-problem group.
   - *No loop and no common digit:* Take members $ab$ and $ac$ that differ. Some member avoids $a$, and it must meet both, so it is $bc$. Any further member must meet $ab$, $ac$ and $bc$, so it also uses two of these three digits. The group is a triangle on $a$, $b$ and $c$.
   - *Algorithm:* The answer is the larger of the base answer and the best sum over the 120 triples of digits. Time is still $O(n)$.
2. **A chain of shared digits:** Union-find is right for this version. Join the two digits of each number, then count the numbers in each component. `largest_linked_group` does this.

**Follow-ups:**

1. **Return the group:** Keep a list for each digit in place of a count. The longest list is the answer.
2. **Numbers of any length:** Use the set of characters in the decimal text. The time becomes linear in the total number of digits. The proof does not depend on the length.
3. **Changing numbers:** Keep the ten counts. Each change updates at most two of them, and the answer is the largest of ten values, so every step takes $O(1)$. Also keep a count of each number, so that a removal of an absent number is caught.

**Pitfalls:**

- **Using union-find for the base problem:** On `[12, 23, 34]` it gives 3, and the right answer is 2. On example 2 it also pulls in 34 through 31 and 57 through 17, so it gives 9 and the right answer is 7.
- **Counting 55 twice:** Adding 1 for the tens digit and 1 for the ones digit makes `[55]` give 2. The set prevents this.
- **Skipping digit 0:** Zero cannot be the tens digit, but it can be the ones digit, as in 10 and 20.
- **Calling `max` on an empty dictionary:** This raises an error in Python for an empty array. A fixed list of ten zeros gives 0.

**How to say it in the interview:**

1. "One digit must be in every chosen number, and there are only ten digits."
2. "For a fixed digit, the best group is simply every number that contains it."
3. "I will count, for each digit, how many numbers contain it. A set makes sure that 55 counts once."
4. "The answer is the largest count. This takes linear time and constant space."
5. "I will check `[12, 23, 34]`, which must give 2, and the empty array."

**Time plan:** The source advises writing this in about 5 minutes and saving the rest for the coin board problem. The assessment gives 2 sample tests and no hidden tests, so passing the samples proves little. Add a single number, an array where every number shares a digit, a repeated digit and the `[12, 23, 34]` case.
