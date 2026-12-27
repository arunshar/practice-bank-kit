# r007: Article voting tracker with vote flips and top-K

**Kind:** coding. **Topic:** heaps, top-k, intervals and sweep line. **Difficulty:** medium. **Roles:** SWE. **Level:** not stated. **Round:** onsite coding and phone screen, 60 minutes. **Reported month:** May 2026 (last asked 25 May 2026). **Mentions:** 4 linked discussions. A trend guide counts 1 report from May to November 2026 and 3 in the six months before.

**Source:** a reported Rippling interview (May 2026). The full question page was available, with one example.

## Problem

Build an in-memory class `ArticleVotingSystem`. Users vote articles up or down, and they can change their mind.

- `add_article(article_name: str) -> int` creates an article and returns its unique id.
- `up_vote_article(article_id: int, user_id: int) -> None` sets the user's vote on that article to up.
- `down_vote_article(article_id: int, user_id: int) -> None` sets the user's vote on that article to down.
- `get_most_recent_k_flips(user_id: int, k: int) -> list[int]` returns the articles on which this user most recently changed direction, newest first.
- `get_top_k(k: int) -> list[int]` returns the ids of the `k` articles with the highest current score, highest first.

**Voting rules:**
- A first up vote adds 1 to the score of the article, and a first down vote subtracts 1.
- Voting the same way again changes nothing.
- Voting the other way replaces the old vote. This is called a flip.
- Only a change from up to down or from down to up is a flip. A first vote and a repeated vote are not flips.
- The flip history of a user only grows. An article that the user flipped twice appears twice.

Be ready to discuss how `get_top_k` should work when reads are much more common than votes, and when votes are much more common than reads.

## Examples

**Example 1 (from the source):**

```text
a1 = add_article("Article 1")
a2 = add_article("Article 2")
up_vote_article(a1, 100)
down_vote_article(a1, 100)              flip on a1
up_vote_article(a2, 100)
down_vote_article(a2, 100)              flip on a2
up_vote_article(a2, 100)                flip on a2 again
get_most_recent_k_flips(100, 3)         -> [a2, a2, a1]
get_top_k(2)                            -> [a2, a1]     the scores are a1 = -1 and a2 = +1
```

**Example 2 (written for this bank, on a new instance):**

```text
a = add_article("A"), b = add_article("B"), c = add_article("C")
up_vote_article(c, 1)
up_vote_article(c, 1)                   repeated vote, so c stays at +1
down_vote_article(a, 1)
get_top_k(5)                            -> [c, b, a]    the scores are +1, 0 and -1
get_most_recent_k_flips(1, 2)           -> []
up_vote_article(a, 1)                   a goes from -1 to +1
get_top_k(2)                            -> [a, c]       equal scores, smaller id first
get_most_recent_k_flips(1, 2)           -> [a]
```

## Constraints

- `get_most_recent_k_flips` must run in $O(k)$. Its cost must not depend on the total number of flips.
- Equal scores need a fixed order. The source leaves the choice open, and this bank puts the smaller id first.
- The source gives no limits for the number of articles, users or votes.

## Variants

1. **Last three flips:** An older onsite version asks for `get_most_recent_3_flip_article(user_id)`. It was also seen under the name `print_last_three_flips(user_id)`. The interviewer may require $O(1)$ time. The bank class is `LastThreeFlipsVotingSystem`.
2. **Many reads:** `get_top_k` runs far more often than votes arrive. Make the read take $O(k)$. The bank class is `ReadHeavyVotingSystem`.
3. **Votes and reads that alternate:** Neither a full scan per read nor slow votes are acceptable. The bank class is `StreamingVotingSystem`.
4. **Recency in the ranking:** The source says that some onsite versions care about recency, and it gives no rules or examples for them.

The class names for variants 1 to 3 belong to this bank. Each class has the full base API.

## Follow-ups

Follow-ups 1 to 3 come from the source. The others were written for this bank.

1. Add `remove_vote(article_id, user_id)`. What happens to the score and to the flip history?
2. Many users vote at the same moment. How do you keep the scores correct? The bank class is `ThreadSafeVotingSystem`.
3. Compare the ways to build `get_top_k` for read-heavy and write-heavy use.
4. The data must survive a restart. What tables and indexes do you need?
5. One article goes viral and gets most of the votes. What becomes slow?
6. The flip histories grow without end. What do you do?

## Assumptions

1. **Ties:** The higher score comes first. Equal scores put the smaller article id first.
2. **Ids:** Article ids are integers that start at 1 and grow with each new article. Two articles may share a name.
3. **Unknown article:** A vote or a removal for an id that was never returned raises `ValueError` and changes nothing. This includes 0 and negative ids.
4. **Users:** Any integer is a valid user id. A user without flips gets `[]`.
5. **Size of `k`:** A `k` of 0 gives `[]`. A `k` above the available number returns everything. A negative `k` raises `ValueError`.
6. **Articles without votes:** They have score 0 and take part in the ranking, so they come before articles with a negative score.
7. **Removed vote:** The removal is not a flip, and old flips stay in the history. The next vote counts as a first vote, so it is not a flip in either direction. The source confirms only that a removal is normally not a flip.
8. **Removal without a vote:** The call does nothing.
9. **Variant 1:** The result is a list with the newest flip first, and it is shorter when the user has fewer than three flips. The bank does not add the printing version. `get_most_recent_k_flips` raises `ValueError` for a `k` above 3, because older flips are gone.
10. **Threads:** Each call takes effect as one step. The order of two calls that overlap is not fixed.
