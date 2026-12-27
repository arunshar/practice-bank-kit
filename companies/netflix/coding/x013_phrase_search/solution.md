# Solution x013: Find documents that contain a word or a phrase

**Clarifying questions:**

- Must the words be side by side? The sample `the cow` returns "the slow brown cow", which breaks the written rule.
- Is a word anything between whitespace, or should I strip punctuation?
- Do I match whole words only?
- Will there be one search or many searches over the same documents?
- Do documents change after the index is built?
- What should an empty phrase do?

**Brute force:** Split every document again for each search, and compare the phrase with every window of $Q$ words. This costs $O(D \cdot L \cdot Q)$ word comparisons per search in the worst case. It reads every document even when the phrase holds a word that no document has.

**Optimal approach:** Build a positional inverted index. It maps each word to a map from document id to the increasing list of positions where the word occurs. A search then has three steps.

1. Look up every phrase word. Start from the word with the fewest documents, and keep only the documents that hold all the other words.
2. In each remaining document, pick the phrase word with the fewest occurrences as the anchor. Suppose the anchor is word $i$ of the phrase and it occurs at position $p$. Then the phrase can start only at $p - i$.
3. For that start $s$, check that word $j$ occurs at $s + j$ for every $j$. Each check is a binary search in one position list. `search` stops at the first start that works.

The key insight is that one occurrence of one word fixes the place of the whole phrase. The rarest word therefore gives the fewest places to check. For `slow brown`, the word `slow` occurs in one document at position 1. The only possible start is 1, and `brown` is at position 2, so the document matches.

**Why it is optimal:** Suppose that the phrase is one word and that no document holds it. A correct method must then read every word, because any unread word could be the one that matches. One search can therefore need time linear in the text. Building the index also takes expected time linear in the text, so the build costs no more than that bound, up to a constant factor. For the search I claim less. The index lets a search skip every document that lacks one of the words, but I do not prove a matching lower bound for the search step.

**Complexity:** Let $N$ be the total number of words, $u$ the number of distinct phrase words, and $d$ the number of documents that hold the rarest phrase word. Let $m_c$ be the number of anchor occurrences in candidate document $c$. Hashing costs are expected costs, and word length counts as a constant.

- The build takes $O(N)$ time and $O(N)$ space.
- A search takes $O(Q + d \cdot u + \sum_c Q \, (1 + m_c \log L))$ time.
- The worst inputs repeat very few words, such as a phrase `a a a b` over documents made of `a` and `b`. The Knuth-Morris-Pratt algorithm on the words of each candidate would cap that work at $O(L + Q)$ per document.
- I built the index over 1,000 documents of 1,000 words each, drawn from 20,000 different words. The build took less than one second and the process peaked near 230 MB on my machine. The full limit has ten times as many words, so expect a few gigabytes in plain Python. Compact integer arrays would reduce that.

**Variants:**

1. **Words in order with gaps:** Walk through the phrase and take the earliest position after the previous one, by binary search. The earliest choice is safe, because it leaves the most room for the later words. The cost per candidate is $O(Q \log L)$. This rule gives all four printed outputs of the source.
2. **All words in any order:** Compare the length of each position list with the number of copies that the phrase needs. The cost per candidate is $O(u)$. This rule also gives all four printed outputs, so the samples cannot tell the two looser rules apart. The search `cow the` does, because only this rule returns document 2 for it.
3. **Where the phrase starts:** Use the same check as the base search, and collect every start. Anchor positions increase, so the starts come out sorted.
4. **Changing collection:** `add` appends to the lists. `remove` splits the stored text again and deletes the document from the entry of each of its words. Both take expected time linear in that document. An id is never reused, so the entries stay in increasing id order.

**Follow-ups:**

1. **One search only:** The index is not worth it. Scan each document once with Knuth-Morris-Pratt on words. That takes $O(N + Q)$ time and needs memory for only one document at a time, plus the matches. The index pays off when many searches share the build. I would say this and still build it, because the task asks for it.
2. **Punctuation and word forms:** Put one `normalize` step in front of both the build and the search, so that both sides always agree. It can strip punctuation and apply stemming. Stemming finds more documents but also returns some wrong ones, so I would keep the exact word too when exact phrases matter.
3. **At most $k$ extra words:** The earliest choice is no longer safe. Take the phrase `a b`, the document `a a x b` and $k = 1$. The first `a` is too far from `b`, but the second one works. Keep the set of all positions reachable for the current word. A position $q$ of the next word is reachable when some reachable $p$ satisfies $p < q \le p + k + 1$. Two pointers do this in time linear in the two lists.
4. **Very common words:** The rarest-word start already avoids scanning the long lists. Removing common words from the index would break phrases such as `to be or not to be`. A better choice is to index pairs that contain a common word, for example `of the`, as extra entries. This costs space and shortens the lists that a phrase search reads.
5. **Ranking:** Score each match with BM25, which rewards frequent phrase words, rare words and short documents. The lengths of the position lists already give the word counts. I would also store the length of each document. A heap of size $k$ keeps the top $k$ results.
6. **Many machines:** Split the documents across machines by id, so that each machine holds a complete index for its own documents. A phrase check then never crosses the network. A coordinator sends the phrase to every machine and merges the answers. Splitting by word would send long position lists between machines. On each machine I would keep sorted lists on disk, with delta encoding and skip pointers.
7. **Threads:** Build immutable index segments, and publish a new list of segments with one atomic reference swap. A search reads the list once and works on that snapshot. A background job merges small segments. Deletes go into a set of removed ids until the next merge. For a small service, one read-write lock is simpler.

**Pitfalls:**

- Checking only that all the words are present passes the odd samples but breaks the written rule.
- The set of words is not enough for `bar bar`. Position lists handle repeated words.
- A plain substring test finds `bar` inside `barfoo`.
- `split(" ")` creates empty words when there are two spaces. `split()` does not. In Java, trim the text and split on `\\s+`, and handle blank text.
- The start `p - i` can be negative. A slice comparison would then read from the end of a Python list. The binary search finds no negative position, so it rejects that start.
- Reading a missing word from a `defaultdict` during a search adds an empty entry. The code uses `get`.
- Lowercase the index but return the original text.

**Source examples:** The source prints document 2 for `the cow` and document 4 for `bar bar`. Neither pair of words is side by side, so both results should be empty under the written rule. The code follows the written rule, and the tests show that both looser variants reproduce the printed outputs.

**Java version:** The reported round used Java. I have not compiled or run this code, because this machine has no Java runtime. The tests cover only the Python version.

```java
import java.util.*;

class PhraseSearch {
    private final List<String> documents;
    private final Map<String, Map<Integer, List<Integer>>> index = new HashMap<>();

    PhraseSearch(List<String> documents) {
        this.documents = new ArrayList<>(documents);
        for (int id = 0; id < this.documents.size(); id++) {
            String[] words = split(this.documents.get(id));
            for (int pos = 0; pos < words.length; pos++) {
                index.computeIfAbsent(words[pos], w -> new HashMap<>())
                     .computeIfAbsent(id, d -> new ArrayList<>())
                     .add(pos);
            }
        }
    }

    List<String> search(String phrase) {
        String[] words = split(phrase);
        if (words.length == 0) throw new IllegalArgumentException("empty phrase");
        Map<Integer, List<Integer>> rarest = null;
        for (String word : words) {
            Map<Integer, List<Integer>> postings = index.getOrDefault(word, Map.of());
            if (rarest == null || postings.size() < rarest.size()) rarest = postings;
        }
        List<String> result = new ArrayList<>();
        for (int id : rarest.keySet()) {
            if (matches(id, words)) result.add(documents.get(id));
        }
        return result;
    }

    private boolean matches(int id, String[] words) {
        List<List<Integer>> rows = new ArrayList<>();
        int anchor = 0;
        for (int i = 0; i < words.length; i++) {
            List<Integer> row = index.get(words[i]).get(id);
            if (row == null) return false;
            rows.add(row);
            if (row.size() < rows.get(anchor).size()) anchor = i;
        }
        for (int pos : rows.get(anchor)) {
            int start = pos - anchor;
            boolean ok = true;
            for (int j = 0; ok && j < words.length; j++) {
                ok = Collections.binarySearch(rows.get(j), start + j) >= 0;
            }
            if (ok) return true;
        }
        return false;
    }

    private static String[] split(String text) {
        String clean = text.trim().toLowerCase(Locale.ROOT);
        return clean.isEmpty() ? new String[0] : clean.split("\\s+");
    }
}
```

When a word is missing everywhere, `rarest` is the empty map, so `matches` never runs and `index.get` never returns null there.

**How to say it in the interview:**

1. "The rule says side by side, but the sample `the cow` skips two words. Which one do you want? I will start with side by side."
2. "The simple way compares the phrase with every window of every document. That rereads all the text on each search."
3. "I will map each word to its documents and positions. One pass over the text builds that."
4. "For a phrase, I start from the rarest word and keep only the documents that have every word. Then one occurrence of the rarest word fixes where the phrase must start, and I check the other positions by binary search."
5. "I will trace `slow brown`, then test a repeated word, a phrase at the end of a document, a missing word and mixed case."
6. "The build is linear in the text. If gaps are allowed, I only replace the position check with a walk that takes the earliest next position."
