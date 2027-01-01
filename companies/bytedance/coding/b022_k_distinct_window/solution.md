# Solution b022: Longest substring with at most K distinct characters

**Clarifying questions:**

- Should I return the length or the substring? I assume the length.
- Can `K` be 0, or larger than the number of different characters? I return 0 in the first case and `len(s)` in the second.
- Is the alphabet fixed, or can any character appear? I use a hash map, so any character works.
- Does upper case differ from lower case? I assume that it does.

**Brute force:** Try every start index and extend to the right while a set holds the characters seen. Stop when the set grows past `K`, and keep the longest length. This takes $O(n^2)$ expected time and $O(\min(n, K + 1))$ space.

**Optimal approach:** Keep a window `s[left..right]` and a map from each character in the window to its count.

1. Move `right` one step and add the new character to the map.
2. While the map holds more than `K` characters, remove `s[left]` and move `left` one step. Delete a character from the map when its count reaches 0.
3. The window is valid again, so compare its length with the best length.

The key insight is that `left` never needs to move back. If a window that starts at `left` has too many different characters, then every longer window with the same start also has too many. The start is therefore useless for all later right edges.

After step 2, the window is the longest valid substring that ends at `right`. The best answer ends at some index, so taking the maximum over all right edges finds it.

**Why it is optimal:** For $1 \le K < n$, every correct deterministic algorithm must read all $n$ characters in the worst case. Suppose that it reads only $n - 1$ of them. An adversary answers the first $K$ reads with $K$ different characters and repeats the last of these for all later reads. If the unread character is also that repeated one, the answer is $n$. If it is a new character, the string has $K + 1$ different characters and the answer is less than $n$. The algorithm cannot tell these two strings apart, so it is wrong on one of them. This gives an $\Omega(n)$ bound, and the window method matches it in expected time.

**Complexity:** Each index enters the window once and leaves it at most once, so the time is $O(n)$ with expected constant-time hash operations. The map holds at most $K + 1$ characters, so the space is $O(\min(n, K + 1))$.

**Variants:**

1. **Return the substring:** Store the start and the length whenever the length strictly improves. The strict comparison keeps the leftmost answer on a tie.
2. **Exactly K:** Run the same window, but record a length only when the map holds exactly `K` characters. This is correct because extending a window to the left never lowers its distinct count. If any substring ending at `right` has exactly `K`, then the longest valid window ending there has exactly `K` too.
3. **Count the substrings:** When the window is `[left, right]`, each start from `left` to `right` gives one valid substring that ends at `right`. Add `right - left + 1` at each step to count the substrings with at most `K`. The count for exactly `K` is $\text{atMost}(K) - \text{atMost}(K - 1)$. Both counts take $O(n)$ expected time.
4. **Streaming input:** Store only the latest index of each character in the window, ordered from the oldest use to the newest. When a new character pushes the size past `K`, evict the character whose latest use is oldest. The new left edge is one past that index. The structure stores at most $K + 1$ characters, and each push takes expected constant time.

**Follow-ups:**

1. **Why is it linear with a nested loop?** The inner loop moves `left` forward, and `left` never moves back. It can move at most $n$ times in the whole run, so the two loops together do at most $2n$ moves.
2. **Can the left edge jump?** Yes, the ordered map from variant 4 does this. One character must leave the window completely, and the one with the oldest latest use lets us keep the longest window. The total time is still linear, but no single step has a long inner loop.
3. **Why does the plain window fail for counting exactly K?** For one right edge, the starts that give exactly `K` different characters form one range, if there are any. That range begins at the left edge of the window, but it can end in the middle of the window. One left pointer marks only the beginning of the range. Subtracting the two "at most" counts supplies the other end.
4. **What if the alphabet is small?** Replace the map with a fixed array of counts, plus an integer that tracks how many counts are above zero. The array removes hashing, so the linear time bound no longer depends on expected-time hashing. I would validate each index before I use it.
5. **How would you split a long string across machines?** Each machine returns a summary of its chunk. The summary holds the chunk length, the best length inside the chunk, and two short lists. Each list gives the first $K + 1$ different characters met when reading from one end, with their positions. The characters themselves are needed, because the same character can appear on both sides of a border. Two neighboring summaries merge with two pointers over those short lists, which finds the best window that crosses the border. Summaries hold $O(K)$ items, so the final merge does not reread the string.

**Pitfalls:**

- A character with count 0 must be deleted from the map. Otherwise, the map size no longer equals the number of different characters.
- The length must be recorded after the window shrinks, because the window may be invalid before that.
- `K = 0` must work. The window shrinks to empty at each step, so the window loop needs no special case. The count for exactly `K` does need one, because $\text{atMost}(K - 1)$ would get a limit of $-1$, which the code rejects.
- The total count can reach $n(n + 1)/2$. That exceeds a signed 32-bit integer when $n$ is 100,000, so use a 64-bit type in C++ or Java.
- In the streaming version, a repeated character must move to the newest position. Without that step, the wrong character is evicted.

**How to say it in the interview:**

1. "I will return the length, and I will treat `K = 0` as an answer of 0. Is that what you want?"
2. "The brute force tries every start and takes quadratic time."
3. "Once a start has too many different characters, it stays bad for every later end. So I can use a sliding window whose left edge only moves forward."
4. "I will keep a count map, add on the right, and shrink from the left while the map has more than `K` keys." Then write the code.
5. "On `eceba` with `K = 2`, the window grows to `ece` with length 3. Adding `b` forces it to shrink to `eb`, and the answer stays 3."
6. "Each index enters and leaves at most once, so the time is linear and the space is at most `K + 1` keys. I am ready for the next problem." This one was a warmup before a much harder grid problem (see b077), so aim to finish it quickly.
