# i026: Pin log moderation alerts, solution

**Clarifying questions:**

- Does "contains" mean any substring, or only whole words? I assume a substring, and variant 3 covers whole words.
- Does upper and lower case matter? I assume that it does, and variant 2 changes this.
- What should an alert hold? I return the position, the user and the text, with one alert per entry.
- How many phrases are there, and how long are the texts? The answer decides whether the simple loop is enough.
- Do the two sets change while the stream runs? I assume that they do not.

**Brute force:** Keep the users in a hash set, and test each phrase on its own.

```python
def needs_alert(user, text, userset, textset):
    return user in userset and any(phrase in text for phrase in textset)
```

Let $n$ be the length of one text, $k$ the number of phrases, and $P$ the total number of phrase characters. If each phrase is compared at each start position, one text costs $O(nP)$ in the worst case. Python's `in` is much faster than this in normal cases, but the loop still searches the text $k$ times.

**Optimal approach:** The user check takes $O(1)$ expected time, so it goes first and most texts are never scanned. The text check should read the text once, however many phrases there are.

The key insight is that we never need to go back in the text. After each character we only need one fact, which is the longest end of the text so far that is also the start of some phrase. This is the Aho-Corasick algorithm.

1. **Build a trie:** Insert all phrases. Each trie node, called a state, stands for one prefix of some phrase.
2. **Add fail links:** The fail link of a state points to its longest proper suffix that is also a state. Compute the links in breadth-first order, because a fail link always points to a shorter state.
3. **Add nearest phrase links:** `nearest[s]` is the longest phrase that is a suffix of state `s`, and it is 0 when there is none. It is `s` itself if `s` is a phrase, and otherwise it is `nearest[fail[s]]`.
4. **Scan the text:** For each character, follow fail links until the character fits, and then move to the child. There is a match as soon as `nearest[state]` is not 0.

Step 3 is easy to forget. With the phrases `"abcde"` and `"cd"` and the text `"abcdx"`, the scan sits in the state `"abcd"` when `"cd"` ends. That state is not a phrase, but `nearest` points to `"cd"`.

**Why it is optimal:** Any correct method needs $\Omega(n + P)$ time in the worst case. Suppose the only phrase is `"x"` and the text has no `"x"`. A method that skips a text character cannot answer "no", because that character could be an `"x"`. Now suppose the only phrase equals the text. A method that skips a phrase character cannot answer "yes", because that character could differ. One build plus one scan takes $O(n + P)$ expected time, so it matches this bound. Some texts allow a method to skip characters, so this argument covers only the worst case.

**Complexity:**

| Step | Expected time | Space |
|---|---|---|
| Store the users | $O(U)$ for $U$ users | $O(U)$ |
| Build from the phrases | $O(P)$ | $O(P)$ |
| Entry of a user who is not watched | $O(1)$ | $O(1)$ |
| Entry of a watched user | $O(n)$ | $O(1)$ extra |

User names count as short strings. The scan is linear because each character makes the state at most one longer, and each fail link makes it at least one shorter. The scan therefore follows at most $n$ fail links. The same argument applies to each phrase during the build.

**Variants:**

- **Explain the alert:** After each character, start at `nearest[state]` and follow the links to every shorter phrase that ends at the same place. When the state of a phrase has been seen before, stop, because all of its shorter suffix phrases were recorded with it. The scan costs $O(n + d)$ for $d$ different matched phrases, plus the cost of sorting them. Listing every occurrence would cost $O(n + z)$ for $z$ occurrences, and $z$ can be much larger than $n$.
- **Ignore case:** Apply `casefold` to the phrases and to each text. Each state keeps the original phrases, so the moderator sees what the team wrote. The time bounds stay the same, because folding makes a text at most three times as long. The folded copy of the text needs $O(n)$ extra space.
- **Whole words only:** Accept a match only when both neighbors are not word characters. All phrases that end at one place share the right neighbor, but each one has its own left neighbor. The scan must therefore visit every phrase that ends there. These phrases have different lengths, so there are at most $\sqrt{2P}$ of them, and one text costs $O(n\sqrt{P})$ in the worst case.

**Follow-ups:**

1. **When is a plain loop good enough?** It is good enough for a small phrase set, because Python's `in` runs in C. I measured both on Python 3.14 with 500 random texts of 200 characters and phrases of 12 characters. The table shows one run, so treat it as a rough guide. I would write the loop first, and then offer the automaton for large sets.

   | Phrases | Loop | Automaton scan |
   |---|---|---|
   | 10 | 1.2 ms | 16.5 ms |
   | 100 | 10.0 ms | 20.2 ms |
   | 1,000 | 97.8 ms | 27.5 ms |
   | 10,000 | 958.4 ms | 34.2 ms |

2. **What if the phrases change?** Build a new automaton in the background and swap one reference when it is ready. Each entry then sees either the old set or the new set. If changes must apply at once, keep a small second automaton for recent additions and a set of removed phrases. Then merge them from time to time. With removed phrases, the scan must check each matched phrase and cannot stop at the first match. Changes to the user set are plain set updates.
3. **What if a text arrives in chunks?** Keep the current state between chunks of the same text and start each new text at state 0. The state already remembers the part of a phrase that crosses the border. The whole word option also needs one character after the match, and it needs to know which recent characters were word characters.
4. **How do you split the work?** The entries are independent, so each worker holds a copy of both sets and takes a share of the stream. Filter by user first, because that step is cheap and shrinks the traffic. Send entries of one user to one worker if alerts for that user must stay in order. Give each alert an id based on the entry, so that a retry does not notify the team twice. A bad entry should go to a side queue, because one bad record should not stop the stream.
5. **What about `"fr3e m0ney"`?** Normalize the phrases and the texts in the same way before matching. Useful steps are Unicode normalization, case folding, joining repeated spaces and mapping common look-alike characters. Each step adds false alerts, so I would measure precision on labeled samples. A text classifier can cover rewording that no phrase list catches, and the phrase list stays as the rule that is easy to explain.
6. **How would you test it?** I compare it with a brute force on short random texts over a tiny alphabet, because this gives many overlaps. I add hand cases for a phrase inside another phrase, a failed longer prefix, empty sets and the word borders. I also use an endless stream to check that each alert comes out before the next entry is read.

**Pitfalls:**

- A `children` dictionary declared as a class variable is shared by every trie node. Create it for each node.
- A scan that checks only the current state misses a shorter phrase that ends inside a longer prefix.
- A scan that returns to state 0 after a mismatch misses matches. With the phrase `"aab"` and the text `"aaab"`, it must fall back to `"aa"`.
- An empty phrase matches every text, so reject it.
- A single string passed as `textset` would become a set of characters.
- Splitting the text into words and looking them up in a set fails for phrases that contain spaces.
- Storing all alerts before returning them breaks on a stream that has no end.

**Practice timing:** The source suggests 30 minutes for the base form and 20 more minutes for a follow-up. It also suggests practicing the fail link step once.

**How to say it in the interview:**

1. "I will confirm three rules first. A match is any substring, case matters, and one entry gives at most one alert."
2. "The user check is a set lookup, so I do it first and skip most texts."
3. "The simple version tests every phrase against the text. It is right for a small phrase set, and I can write it in two lines."
4. "For many phrases, I put them in a trie and add fail links. Then I read each text once and never go back."
5. "Each state also stores the nearest phrase that is a suffix of it, so I do not miss a short phrase inside a longer one."
6. "The build is linear in the phrase characters, and each scan is linear in the text. I will trace `abcde` and `cd` on `abcdx`, and then test empty sets and word borders."
