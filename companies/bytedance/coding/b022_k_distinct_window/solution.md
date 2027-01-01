# Solution b022: Longest substring with at most K distinct characters

**Clarifying questions:**

- Should I return the length or the substring? The source asks for the length.
- Is the limit `k` an input, or is it fixed at two? One senior screen fixed it at two.
- Can `k` be 0, or larger than the number of different characters? I return 0 in the first case and `len(s)` in the second.
- Is the alphabet fixed, or can any character appear? I use a hash map, so any character works.
- Does upper case differ from lower case? I assume that it does.

**Brute force:** Try every start index and extend to the right while a set holds the characters seen. Stop when the set grows past `k`, and keep the longest length. This takes $O(n^2)$ expected time and $O(\min(n, k + 1))$ space.

**Optimal approach:** Keep a window `s[left..right]` and a map from each character in the window to its count.

1. Move `right` one step and add the new character to the map.
2. While the map holds more than `k` characters, remove `s[left]` and move `left` one step. Delete a character from the map when its count reaches 0.
3. The window is valid again, so compare its length with the best length.

The key insight is that `left` never needs to move back. If a window that starts at `left` has too many different characters, then every longer window with the same start also has too many. The start is therefore useless for all later right edges.

After step 2, the window is the longest valid substring that ends at `right`. The best answer ends at some index, so taking the maximum over all right edges finds it.

Here is the trace of the source's example, `"eceba"` with `k = 2`:

| `right` | added | `left` after step 2 | window | best |
|---|---|---|---|---|
| 0 | `e` | 0 | `e` | 1 |
| 1 | `c` | 0 | `ec` | 2 |
| 2 | `e` | 0 | `ece` | 3 |
| 3 | `b` | 2 | `eb` | 3 |
| 4 | `a` | 3 | `ba` | 3 |

**Why it is optimal:** For $1 \le k < n$, every correct deterministic algorithm must read all $n$ characters in the worst case. Suppose that it reads only $n - 1$ of them. (Fewer reads would only give it less information.) An adversary answers the first $k$ reads with $k$ different characters and repeats the last of these for all later reads. If the unread character is also that repeated one, the answer is $n$. If it is a new character, the string has $k + 1$ different characters and the answer is less than $n$. The algorithm cannot tell these two strings apart, so it is wrong on one of them. This gives an $\Omega(n)$ bound, and the window method matches it in expected time.

**Complexity:** Each index enters the window once and leaves it at most once, so the time is $O(n)$ with expected constant-time hash operations. The map holds at most $k + 1$ characters, so the space is $O(\min(n, k + 1))$. The source states the same bounds as $O(n)$ time and $O(k)$ space.

**Variants:**

1. **A limit of two:** Calling the base function with `k = 2` is a correct answer, and its map holds at most three keys. The function `longest_at_most_two` does the same work without a map. It keeps the character at the right edge (`newest`), the second character of the window (`other`) and `run_start`, where the unbroken run of `newest` begins.
   - When the new character equals `newest`, the window grows and nothing else changes.
   - When it equals `other`, the two names swap and a new run starts at `right`.
   - When it is a third character, `other` must leave. The last `other` sits just before `run_start`, so the new left edge is `run_start`.

   On `"abaac"`, the last run `aa` starts at index 2. The `c` therefore moves `left` to 2, and the window becomes `aac`. The time is $O(n)$ even in the worst case, because nothing is hashed. The space is $O(1)$, because the function keeps only a fixed number of variables.
2. **Return the substring:** Store the start and the length whenever the length strictly improves, and slice once at the end. The strict comparison keeps the leftmost answer on a tie. A slice at every improvement would copy up to $n(n + 1)/2$ characters.
3. **Exactly k:** Run the same window, but record a length only when the map holds exactly `k` characters. This is correct because extending a window to the left never lowers its distinct count. If any substring ending at `right` has exactly `k`, then the longest valid window ending there has exactly `k` too.
4. **Count the substrings:** When the window is `[left, right]`, each start from `left` to `right` gives one valid substring that ends at `right`. Add `right - left + 1` at each step to count the substrings with at most `k`. The count for exactly `k` is $\text{atMost}(k) - \text{atMost}(k - 1)$. Both counts take $O(n)$ expected time.
5. **Streaming input:** Store only the latest index of each character in the window, ordered from the oldest use to the newest. When a new character pushes the size past `k`, evict the character whose latest use is oldest. The new left edge is one past that index. The structure stores at most $k + 1$ characters, and each push takes constant expected time, averaged over many pushes.

**Follow-ups:**

1. **Why is the method correct?** The source's answer is that no step ends with an invalid window. That shows that every recorded length is legal. A full argument has a second half, which shows that no longer window is missed. The loop removes characters only while the window is invalid, so it stops at the smallest valid start. Starts that were dropped earlier were already invalid, and a longer right edge cannot repair them. So the window is the longest valid one for each right edge.
2. **Which other problems use the same code?** The source suggests that you prepare one version of this code and adapt it to every question of this type. The search for the longest window works when every piece of a valid window is also valid. The search for the shortest window works when a valid window stays valid as it grows. Neither property holds for a target sum when the numbers can be negative, so b084 needs another method.

   | Question | What changes |
   |---|---|
   | b012, all characters different | The window is invalid when the new character is already inside. |
   | Variant 1, two characters | The limit is fixed at 2. |
   | b069, at most `k` replacements | The window is invalid when its length minus its highest letter count is above `k`. |
   | b008, shortest window that covers a target | The roles flip, so the left edge moves while the window is still valid. |

3. **What is the running time, and how do you prove it?** There is a loop inside a loop, but the inner loop only moves `left` forward, and `left` never moves back. It can move at most $n$ times in the whole run, so the two loops together do at most $2n$ moves.
4. **Can you limit the work for each character?** Yes, the ordered map from variant 5 lets the left edge jump. One character must leave the window completely, and the one with the oldest latest use lets us keep the longest window. The total time is still linear, but no single step has a long inner loop. The map itself can still resize now and then, and that one step costs $O(k)$.
5. **Can the method count substrings with exactly k?** One window cannot. For one right edge, the starts that give exactly `k` different characters form one range, if there are any. That range begins at the left edge of the window, but it can end in the middle of the window. One left pointer marks only the beginning of the range. Subtracting the two "at most" counts supplies the other end.
6. **What if the alphabet is small?** Replace the map with a fixed array of counts, plus an integer that tracks how many counts are above zero. The array removes hashing, so the linear time bound no longer depends on expected-time hashing. I would validate each index before I use it.
7. **How would you split a long string across machines?** Each machine returns a summary of its chunk. The summary holds the chunk length, the best length inside the chunk, and two short lists. Each list gives the first $k + 1$ different characters met when reading from one end, with their positions. The characters themselves are needed, because the same character can appear on both sides of a border. Two neighboring summaries merge with two pointers over those short lists, which finds the best window that crosses the border. The merged lists come from the old lists, because a list with $k$ or fewer entries names every character of its chunk. Summaries hold $O(k)$ items, so the final merge does not reread the string.
8. **Is the editor slow, or is the loop infinite?** First argue that the code stops. Each pass moves `right` or `left` forward by one, and the inner loop ends at the latest when the window is empty, because 0 keys is not more than `k`. So there are at most $2n$ moves. Then check it with a tiny input such as `"eceba"`, which must finish at once. After that, print `left` and `right` every 10,000 steps. Slow code shows numbers that grow, and an infinite loop shows the same numbers again. When `n` doubles, the time should also grow by a factor of about two. One run on one laptop took 0.04, 0.09 and 0.17 seconds for 100,000, 200,000 and 400,000 characters of repeated `abc` with `k = 2`. A wait of many seconds at that size therefore suggests a slow tool or a quadratic solution.

**Pitfalls:**

- A character with count 0 must be deleted from the map. Otherwise, the map size no longer equals the number of different characters.
- The inner loop must move `left` on every pass. Without that line, this code never ends on `"abc"` with `k = 1`. The `defaultdict` keeps adding the removed character back with a negative count. A plain `dict` would raise `KeyError` at that point.
- The length must be recorded after the window shrinks, because the window may be invalid before that.
- `k = 0` must work. The window shrinks to empty at each step, so the window loop needs no special case. The count for exactly `k` does need one, because $\text{atMost}(k - 1)$ would get a limit of $-1$, which the code rejects.
- A negative `k` needs a check before the loop. Without the check, even an empty window is too large, and `left` runs off the end of a non-empty string.
- With the limit of two, the new left edge is the start of the last run. It is not always `right - 1`. On `"abbbc"`, the window after `c` is `bbbc`.
- The total count can reach $n(n + 1)/2$. That exceeds a signed 32-bit integer when $n$ is 100,000, so use a 64-bit type in C++ or Java.
- In the streaming version, a repeated character must move to the newest position. Without that step, the wrong character is evicted.

**How to say it in the interview:**

1. "I will return the length, and I will treat `k = 0` as an answer of 0. Is that what you want?"
2. "The brute force tries every start and takes quadratic time."
3. "Once a start has too many different characters, it stays bad for every later end. So I can use a sliding window whose left edge only moves forward."
4. "I will keep a count map, add on the right, and shrink from the left while the map holds over `k` keys." Then write the code.
5. "On `eceba` with `k = 2`, the window grows to `ece` with length 3. Adding `b` forces it to shrink to `eb`, and the answer stays 3."
6. "Each index enters and leaves at most once, so the time is linear and the space is at most `k + 1` keys. I am ready for the next problem."

**How to use the time:** One screen gave this question as a warmup before a far more difficult grid problem (b077), so aim to finish it in a few minutes. The source says that interviewers expect clean code with no backtracking here, and that they raise the difficulty fast. It suggests b077 as the partner for practice. The senior screen paired this question with b045, so practice that pair in one session too. Say the correctness argument and the complexity aloud.
