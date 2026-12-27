# x027: Collect negative reviews from a chain of pages (solution)

The source gives only a title and three short topics. The clarifying questions therefore matter more here than in most entries, and each answer below is this bank's choice.

**Clarifying questions:**

- What does a page look like, and who parses it? I take a function from URL to `Page`, so the network and the parser stay outside my classes.
- Does a keyword match a whole word or any part of a word? I match whole words, so `bad` does not match "badly" or "forbade".
- Does case matter? I ignore it.
- Can the chain loop? I stop at a URL that I have already read.
- What happens when a page fails? The simple call raises the error. A second call reports partial progress and can resume.
- Should the same review on two pages count twice? I keep both copies by default and offer a unique version.

**Brute force:** Store the visited URLs in a list. For each review, compare every word with every keyword. Let $P$ be the number of pages, $W$ the total number of words and $K$ the number of keywords. The work is $O(P^2 + WK)$ string comparisons, plus $P$ page reads.

**Optimal approach:** The design has three parts with one job each.

1. **Page reader:** `fetch(url)` returns a `Page`. Tests pass a fake reader that serves pages from a dictionary.
2. **Matcher:** `KeywordMatcher` stores the keywords in a hash set. It splits a text into words and looks each one up, so the number of keywords does not affect the lookup cost. It stops at the first match.
3. **Collector:** `NegativeReviewCollector` follows `next_url` in a loop. It keeps a set of visited URLs, and it stops at `None` or at a visited URL.

The key insight is that matching whole words is an equality test. Both sides go through the same steps: compose the Unicode text, split it into words, fold the case and compose again. The last step matters for letters such as `ẗ`, whose capital form needs a separate accent mark. After that, one set lookup per word is enough. The collector only needs an object with `matches(text)`, so a phrase matcher or a trained model can replace the word matcher without any change to the collector.

**Why it is optimal:** The cost has two parts.

- **Page reads:** The URL of page $i+1$ is known only from page $i$. A collector that has only `fetch` and one start URL must therefore read the $P$ pages one after another. It cannot skip a page either, because an unread page may hold a negative review.
- **Text:** Let the shortest keyword have $k$ characters. Take a text with no match, and suppose an algorithm leaves $k+2$ neighboring characters unread. Those characters could be a space, the keyword and a space, so the algorithm cannot rule out a match. It must read at least one character in every block of $k+2$. For a fixed $k$, this is linear in the text length, and the solution is also linear.

**Complexity:** Let $C$ be the total number of characters in the reviews. The expected time is $O(P + C)$ plus $P$ sequential page reads. Building the keyword set is linear in its total length. The extra space is $O(P)$ URLs, the keyword set and one page of reviews, besides the output.

**Variants:**

1. **Stream:** A generator yields each negative review and reads the next page only when the caller asks for more. `iter_negative` checks the URL first and then returns the generator. A generator body does not run until the first `next()`, so a check inside it would come too late. `collect` is `list(iter_negative(...))`.
2. **Unique reviews:** A dictionary from `review_id` to the first negative copy keeps the insertion order. It costs one entry per negative review.
3. **Phrases:** The phrases go into a trie whose edges are words. While reading a text, I keep the list of trie nodes that the latest words have reached. Each new word extends those nodes or starts a phrase at the root. With $L$ words in the longest phrase, the cost is $O(WL)$ expected lookups. Aho-Corasick over words removes the factor $L$, and I would add it only for long phrases.
4. **Limits, retries and resume:** `RunResult` holds the reviews, the pages read, the stop reason and the next URL. That is all the state needed to continue. The visited pages must be part of it, because a loop can close in a later run. Each `resume` copies this state, so it costs time in the pages read so far. Very many tiny runs would therefore be slow, and a long crawl should append to storage. Only `FetchError` is retried, so a programming error is still visible. The code has no waiting time between attempts. A real client waits longer after each failure and adds a random part.
5. **Many chains:** Threads help because most of the time goes to waiting for pages. A dictionary maps each URL to a `Future`. Under a lock, the first thread that asks for a URL creates its entry and becomes its owner. The owner reads the page outside the lock, and other threads wait for the result.
   - There is no deadlock. An owner never waits for another entry before it fills its own, so each wait is for a thread that is busy with one page read.
   - Each chain keeps its own visited set, so two chains that enter the same loop both finish.
   - The total work is one read per distinct URL. The elapsed time is still at least the time of the longest chain.

**Follow-ups:**

1. **Scale:** I start with the bottleneck, which is the chain. As an illustration, one million pages at 100 ms each take $10^5$ seconds, or about 28 hours, and more machines do not shorten one chain.
   - **Create parallel work:** I ask for more entry points, such as one chain per movie, page numbers or time ranges. A bulk export from the review service is better than crawling, if one exists.
   - **Split the stages:** Readers write raw pages to storage and put a message on a queue. Matching workers read the queue. The two groups then grow separately.
   - **Share the state:** A shared store holds one record per URL. A worker claims a URL with an atomic "insert if absent" and a lease that expires, so a crashed worker does not block a chain.
   - **Recover from crashes:** The worker first writes the page's negative reviews, keyed by `review_id`, and then moves the checkpoint. A crash between the two steps repeats one page, and the repeated writes change nothing.
   - **Protect the site:** I limit the request rate per host, wait longer after each failure, and send a page that keeps failing to a separate list for inspection.
   - **Watch it:** I track pages per minute, error rate, queue length, and the share of negative reviews. A sudden drop in that share often means that the page format changed.
2. **Reviews arrive during the read:** With numbered pages and the newest review first, a new review pushes older ones to the next page. The reader then sees one review twice. A deletion pulls reviews forward, and the reader can miss one. Unique ids fix the repeats but not the misses. A next URL that holds a cursor, such as "older than this review id", avoids both shifts. For a daily job, I read from the newest review and stop at the first one that the last run saw. That needs a fixed order by creation time, and edited reviews need a separate feed.
3. **Keywords change:** I store every review and not only the negative ones, so a new list needs no new crawl. Each result carries the version of the keyword list. For fast changes, an inverted index maps each word to its review ids, and a new keyword needs one lookup.
4. **Quality of a keyword list:** The list marks "not bad at all" as negative, and it misses "I want my two hours back". I would label a random sample of reviews by hand and measure precision and recall. Phrases and simple negation rules are the next step. After that, a small text classifier can sit behind the same `matches` method. The star rating is a strong extra signal, if the page has one.
5. **Checks in a real page reader:** The next URL is outside input. The reader should accept only `https` and an allowed host list, and it should check redirects by the same rule. Without this, a page could send the crawler to an internal address. It also needs a timeout, a limit on the response size, and a strict parser that raises `FetchError` for a broken page. It can bring URLs to one standard form, because the loop check compares strings exactly. A page limit still matters, since a site can produce new URLs without end.

**Pitfalls:**

- The test `keyword in text` matches parts of words, so `bad` would match "badly".
- `text.split()` keeps punctuation, so "awful," would not equal `awful`.
- A plain string passed as the keyword list would be read letter by letter. The code rejects it.
- An empty page is not the end of the chain. Only a missing next URL is.
- A recursive walk over the chain fails near Python's default recursion limit of 1000. The loop here has no such limit.
- A resume that forgets the visited pages can miss a loop that closes across two runs.
- The word rule needs separators between words. Languages written without spaces, such as Japanese, need a real word splitter. Some scripts also use combining vowel signs, and the simple rule splits words at them.

**How to say it in the interview:**

1. "I will confirm the rules first: whole words, any case, one result per matching review, and reading order. Here is one text that matches and one that does not."
2. "I will split this into a page reader, a matcher and a collector. The reader is passed in, so I can test with a small fake site."
3. "The matcher is a set of keywords, and it checks each word once. The collector is a loop with a set of visited URLs, so a circular chain ends."
4. I write the code and then test the normal chain, an empty page, a loop and a near match such as "boringly".
5. "The time is linear in the text, plus one read per page. The reads are sequential because each URL comes from the page before it."
6. "At scale the chain is the bottleneck. I would ask for more entry points, separate reading from matching, and save a checkpoint so that a crash repeats at most one page per chain."
