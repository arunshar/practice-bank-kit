# a049 solution: Print comments as a nested thread

The source describes two accepted representations and gives no solution code. The code, examples and answers here are original.

**Clarifying questions:**

1. How is a top-level comment marked? I use `None` or an absent key.
2. In what order do siblings appear? I keep input order.
3. What is the line format? I use two spaces per level and then the text.
4. What happens when the parent is missing? I print the comment at the top level by default, because the task says to print every comment.
5. Can ids repeat, and can replies form a loop? I raise an error for both.
6. How deep can a thread get? The statement allows any depth, so I avoid recursion.

**Brute force:** Start with the roots. For each printed comment, scan the whole array to find its replies, and handle each reply the same way. Every one of the $n$ comments causes a scan of $n$ entries, so the time is $O(n^2)$ before output.

**Optimal approach:** The slow part of the brute force is the repeated search for the replies to one comment. One pass can answer all of those searches. It groups the comments in a hash map from a parent id to the list of its replies.

1. Check the entries and store them in a map by id. This map also finds duplicates and missing parents.
2. Append each comment to its parent's list, or to the list of top-level comments. Appending in input order gives the sibling order for free.
3. Walk depth first in preorder, which means that a comment is printed before its replies. Keep an explicit stack of `(depth, comment)`, and push siblings in reverse so that the first one comes off first.
4. Compare the number of visited comments with $n$. Each comment has at most one parent. If I follow parents upward from any comment, I reach a root, an orphan or a loop. The walk starts from every root and every orphan, and it counts skipped orphans too. So the comments that were not visited are exactly those in a loop or below one.

The print function computes the whole order before it prints the first line. A bad input therefore prints nothing.

**Why it is optimal:** Let $S$ be the number of characters in the output. Any program must write $S$ characters. When every comment is shown, it must also read every entry, because changing an unread text would change the correct output. This gives a lower bound of $\Omega(n + S)$, and the method matches it in expectation, with ids of bounded length and hash operations of expected constant time.

**Complexity:** The order takes $O(n)$ expected time and $O(n)$ space. The lines take $O(S)$ more time. $S$ can be much larger than $n$, because a chain of $n$ comments with indent width $w$ has $w \cdot n(n-1)/2$ indentation characters. With $n = 100{,}000$ and two spaces, that is about 10 billion characters. `thread_lines` holds all of them in memory. `print_thread` holds the $O(n)$ order and one line at a time.

**Variants:**

- **Explicit objects:** `nested_comments` creates all the nodes in one pass and links them in a second pass. The two passes matter, because a reply can come before its parent in the array. The cost is the same $O(n)$. `nested_lines` then prints from the nodes.
- **No intermediate objects:** `thread_lines` uses the map of reply lists. It has less code, and it leaves the original maps untouched.
- **Structure only:** `thread_order` returns `(depth, id)` pairs. It avoids the indentation cost, so the deep-chain tests use it.
- **Another sibling order:** `sibling_key` sorts each group. The groups together hold $n$ comments, so the total is $O(n \log n)$. A comparison sort cannot beat that in the worst case, because $n - 1$ replies under one root form a full sorting problem.

**Follow-ups:** The source lists none. These answers cover the likely questions in `question.md`.

1. **Which representation?** I choose the map of reply lists when I only need to print once. I choose node objects when other code needs to work with the thread afterward, for example to collapse a branch, count replies or return nested JSON. Both use linear time and space.
2. **A chain of 100,000 replies:** A recursive walk fails near Python's default limit of 1000 calls. The explicit stack has no such limit, and the tests run this depth. I would also cap the visual indentation, because the output grows with the square of the depth.
3. **Duplicates and loops:** A repeated id makes the parent link ambiguous, so I raise an error. If the feed can deliver the same comment twice, I would drop an exact repeat and still reject two different comments with one id. A loop has no root, so a walk from the roots never reaches it. Without the count check, those comments would vanish silently.
4. **Newest or most voted first:** I sort each reply list by the chosen key and leave the walk as it is. Python's sort is stable, so ties keep input order. For the newest first with numeric times, the key is the negated time.
5. **Millions of comments in a database:** I would not load the whole thread. I would index the table by parent id and sort key, and fetch one page of top-level comments. Then I would fetch the first few replies for each one, and load deeper levels when the reader asks. Page boundaries should use the last seen sort key and id, because numeric offsets shift when new comments arrive.
6. **Deleted parent:** I would keep the row as a placeholder with its text removed, so the replies keep their place. A hard delete turns the replies into orphans, and then the orphan rule decides what the reader sees.
7. **Live updates:** With node objects and a map from id to node, adding a reply under a known parent takes expected $O(1)$ time in arrival order. If the reply arrives before its parent, I would hold it in a waiting list under the parent id and attach it when the parent arrives.

**Pitfalls:**

- Testing `if not parent_id` treats the id `0` as a root marker. The code must compare with `None`.
- Linking in one pass fails when a reply comes before its parent.
- A queue gives level order, which separates replies from their parent.
- Pushing siblings on the stack without reversing them prints them backward.
- Recursion fails on a deep chain.
- Dropping an orphan without a word breaks the promise to print every comment. The policy has to be a stated choice.
- In Python, `True == 1` and `1.0 == 1`, so those ids would collide in a map. The code rejects booleans and floats.

**How to say it in the interview:**

1. "I would like to settle the root marker, the sibling order, the indentation and the missing-parent rule first."
2. "The simple way scans the array for the replies to each comment, and that is quadratic."
3. "I can group comments by parent id in one pass, and appending keeps the input order."
4. "Then I walk depth first and print each comment before its replies. I use my own stack, because the nesting can be very deep."
5. "If I visit fewer comments than I was given, the rest are in a loop or below one, so I report an error."
6. "Finding the order takes linear time. The printed text can be larger, because deep comments carry long indentation. I will now trace two roots, an orphan and an empty array."
