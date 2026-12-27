# f058: solution

**Clarifying questions:**

- May two neighboring pieces both be replaced? Yes, because digits can be split in any way.
- Can a `0` appear? We assume that it cannot.
- How many digits can stand next to each other? We assume at most 3, and this limit drives the cost.
- Do you want only yes or no, or an original string too? The base problem wants yes or no.

**Brute force:** List every reading of each string. A reading is a list of letters and free positions, and a free position can hold any character. Two readings agree when they have equal lengths and no position holds two different letters. A block of $r$ digits has $2^{r-1}$ readings, so a string with $D$ digits has up to $2^D$ readings. Comparing all pairs takes exponential time in the total number of digits. The tests use this method on short strings.

**Optimal approach:** Read both strings from left to right at the same time, and always move the string that is behind.

The key insight is that the past can be summed up in three numbers. They are the index $i$ in `s1`, the index $j$ in `s2`, and the lead $d$. The lead is the length decoded from `s1` minus the length decoded from `s2`. The string in front got there by reading a number, so every position in its lead is free. We never need to remember a letter that is waiting for a match.

The moves from state $(i, j, d)$ are these:

1. If $d > 0$, then `s2` is behind and it moves. A number $v$ gives $d - v$. A letter lands on a free position and gives $d - 1$.
2. If $d < 0$, then `s1` moves in the same way, and $d$ goes up.
3. If $d = 0$ and either string has a digit next, read a number from that string. Try `s1` first.
4. If $d = 0$ and both have a letter next, the letters must be equal. Both indices move by one.

At a digit, try every number that starts there, which gives at most 3 choices. The answer is `True` when the search reaches the end of both strings with $d = 0$. The code keeps a set of visited states and an explicit stack, so it does not use recursion.

For `l123e` and `44`, one successful path is $(0,0,0) \to (0,1,-4) \to (1,1,-3) \to (2,1,-2) \to (3,1,0) \to (4,1,3) \to (4,2,-1) \to (5,2,0)$.

**Why it is correct:** Fix one reading of each string. The move rules then give exactly one order in which the two readings are merged. The merge fails only if two letters differ at the same position or if the lengths differ. The search tries every number at every digit, so it covers every pair of readings. In the other direction, a path to the goal gives one reading of each string that agree, so an original exists.

**Why it is optimal:** Any correct method must read every character in the worst case. If both strings hold only letters, then changing one unread letter changes the answer. That gives a lower bound of $\Omega(n + m)$. I do not have a proof that the state count below is the best possible. The search is far better than the brute force because two histories that reach the same state have the same future, so the state is expanded only once.

**Complexity:** Let $n$ and $m$ be the lengths, and let $R$ be the longest digit block. Let $M = 10^R - 1$ be the largest number.

- A string reads a number only when it is behind or level, so $|d| \le M$ at every step.
- There are at most $(n+1)(m+1)(2M+1)$ states, and each has at most $R$ moves.
- Time is $O(n \cdot m \cdot M \cdot R)$ and space is $O(n \cdot m \cdot M)$.
- For $n = m = 40$ and $R = 3$, the bound is $41 \cdot 41 \cdot 1999 = 3{,}360{,}319$ states. I also counted states on 300 random pairs of length 40 with the answer `False`. Each string held blocks of 3 digits with one letter between them. The largest count was 60,868 states, and no pair took longer than 0.1 seconds on a laptop.

**Variants:**

1. **Return an original:** Store the parent of each state. Walk back from the goal and write each letter at its decoded position. Fill the other positions with `filler`. The time does not change beyond the length of the output.
2. **Check one original:** For each index in `encoded`, keep the set of lengths of `original` that the prefix can cover. A letter must match the next character, and a number skips ahead. With $e$ encoded characters and $L$ original characters, this takes $O(e \cdot L \cdot R)$ time.
3. **No splitting:** Each block has one reading, so each state has at most one next state. The same loop becomes a two-pointer merge that takes $O(n + m)$ time.

**Follow-ups:**

1. **The digit 0:** A piece length is positive and has no leading zero. A number may therefore contain `0` after its first digit, but it may not start with `0`. In `_numbers_from`, return no numbers when the first digit is `0`, and treat that state as a dead end. The code must not fall through and treat `0` as a letter. For example, `10` has only the reading 10, and `105` can be 105 or 10 and 5.
2. **Long digit blocks:** $M$ grows as $10^R$, so the bound stops being useful. Prune with the longest length that a suffix can cover, which comes from reading each block as one number. If `s2` is behind by more than its suffix can cover, drop the state. This helps when one string has only small numbers. When both strings have long blocks, the number of reachable leads can still grow exponentially with the block length, so I would ask for a limit.
3. **Many strings:** Checking every pair is not enough. `12` covers 3 or 12 characters, `21` covers 3 or 21, and `129` covers 12, 21, 30 or 129. Every pair shares a length, but no length fits all three. A joint search needs $k$ indices and $k - 1$ leads. When two or more strings have letters at the same position, those letters must agree. The state count grows exponentially with $k$.
4. **Less memory:** Every move raises $i + j$ by at least 1 and by at most $\max(2, R)$. Process the states in order of $i + j$, and drop each layer after it is expanded. Only the current layer and the next $\max(2, R)$ layers stay in memory. Returning an original needs the parents, so this saving fits only the yes or no version.
5. **Testing:** I use the brute force on short random strings, and I check that both answers occur often. I also encode one random string twice and expect `True`. Swapping the inputs must not change the answer. For the variant, I check that the returned original really encodes to both inputs.

**Pitfalls:**

- Reading a block greedily as one number is wrong. `l123e` and `44` agree only when the blocks are split.
- Trying only single digits and the whole block is also wrong. `123` can be 12 and 3.
- Reaching the end of both strings is not enough. The lead must also be 0.
- Letters are compared only when the lead is 0. Otherwise the letter sits on a free position.
- Visited states need all three numbers. Two states with the same indices and different leads have different futures.
- `str.isdigit` accepts digits of other scripts and superscripts, so the code compares with the ten ASCII digits.
- A recursive version goes one level deeper per move. It is safe at length 40, but it can exceed Python's default limit of 1000 on long inputs.

**How to say it in the interview:**

1. "I will confirm that digit blocks can be split freely, that there is no zero, and that a block has at most 3 digits."
2. "Listing every reading is exponential in the number of digits, so I want a small state that sums up the past."
3. "The state is the two indices and the difference in decoded length. The string in front holds only free positions, so I do not store letters."
4. "The string that is behind moves. When they are level, I read a number first, and I compare letters only when both have one."
5. "There are about $n \cdot m \cdot 2000$ states at most, with 3 moves each. Reachable states are far fewer in practice."
6. "I will trace `l123e` and `44` by hand, then test a letter mismatch, a length that is off by one, and a split such as 12 and 3."
