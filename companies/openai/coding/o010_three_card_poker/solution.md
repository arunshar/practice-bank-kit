# o010: Three-card poker simulation in three parts

**Clarifying questions:**

1. Is there an Ace, and does it rank above the King or below the 2?
2. When two pairs have the same rank, does the third card decide? Do two flushes compare card by card?
3. What should I return when two hands are fully equal? Can suits break a tie?
4. Which hands does the discard rule remove? Does "non-pair" also remove three of a kind and a flush?
5. What happens when every hand is discarded?
6. Do I receive a prepared deck, or do I shuffle one? A prepared deck makes the output easy to test.
7. Does the log need an exact format, or may I choose one?

**Brute force:** Write a comparison function with one branch for each pair of categories, and compare every hand with every other hand. A player wins when no other hand beats theirs. This takes $O(n^2)$ comparisons for $n$ players. It is correct, but every new category adds branches, and one report says that comparison bugs left no time to test Part 2. For the two-player ML screen, this approach is good enough.

**Optimal approach:** Turn each hand into a tuple that Python can compare by itself.

- The first number is the strength of the category under the current order.
- The next three numbers are the card ranks. They are sorted by how often each rank appears, and then by rank, both from high to low. A flush and a high card use only the rank.

A pair of fives with a nine becomes `(2, 5, 5, 9)` in Part 1. A pair of fives with a king becomes `(2, 5, 5, 13)`, so it wins on the third card. The key insight is that sorting by count first puts the pair ahead of the third card, so the comparison itself needs no branch for each category.

The rest of the design follows from the parts that arrive later:

- The category order is a tuple that the caller passes in. Part 2 changes the data and leaves the comparison code alone.
- Each category has one small test function in a table. `classify` walks the order from the strongest and returns the first match.
- The discard rule is a function parameter. The engine never needs to know which version the interviewer wants.
- The game stores structured events, and `format_log` turns them into text. Tests check the events, so a wording change breaks nothing important.

**Why it is optimal:** Suppose that no hand seen so far is the best possible one. A method that skips a hand then cannot know whether the skipped hand wins, so in the worst case it must look at every hand that is still in the round. The work is therefore $\Omega(n)$. The dealing also creates $3n$ events, so writing the log takes $\Omega(n)$ time by itself. The solution takes $O(n)$ time, so it matches the bound.

The tuple order is also correct. Two pairs have the same count pattern after sorting, and so do two threes of a kind. The tuple comparison then looks at the most repeated rank first and the remaining rank after it, which is the stated rule. A flush and a high card compare from the highest card down, so they skip the count step. This matters only with several decks, where 5H 5H 9H is a flush with a repeated rank and becomes `(3, 9, 5, 5)`.

**Complexity:** A hand has three cards, so one key costs $O(1)$. The deal and the result take $O(n)$ time and $O(n)$ space for the hands and the log. Creating the game also copies the deck, which adds $O(D)$ time and space when the deck is a list of $D$ cards. The game needs $D \ge 3n$.

**Variants:**

- **Two players (ML screen):** `compare_hands` returns 1, 0 or -1 and needs no game object. Say that you are keeping it small on purpose.
- **2 to n players (SWE screen):** `find_winners` computes each key once, takes the maximum, and returns every name with that key. Returning a list handles ties without a special case.
- **Object-oriented framing:** `Card` is immutable and checks its own rank and suit. `Player` holds a name and cards. `Game` owns the turn order, the rules and the log.
- **Interface version:** `deal_card()` deals exactly one card, and `check_result()` finishes the round. `play()` only calls these two methods, so both versions share one code path.

**Follow-ups:**

1. **Add a straight:** Add one test function to the category table and put its name in the order tuple. Ask first whether A-2-3 counts. If it does, that hand should compare as three high, so its Ace needs the value 1 in the key.
2. **Swap cards instead of leaving:** The rule would return the cards to replace. The engine would remove them, draw from the rest of the deck, and log both actions. The deck then needs more than $3n$ cards, so the size check must include the largest possible swap.
3. **Five-card hands:** Sorting by count and then rank still works for four of a kind, a full house, two pairs and a pair. The category tests need the count pattern, such as `(3, 2)` for a full house, because the number of distinct ranks no longer identifies the category. The hand size becomes a setting.
4. **Test a shuffled game:** Pass the deck in. The rules are tested with fixed decks, and the shuffle takes a seed. A few checks hold for any shuffle: no card appears twice, and every player gets three cards.
5. **Rank a very large number of hands:** One deck has only 22,100 different three-card hands, so the keys can be computed once and stored in a table. For a stream of hands, keep the best key and its owners and drop everything else.

**Pitfalls:**

- Sorting the ranks only from high to low makes the pair 2-2-A beat the pair 3-3-2. The count must come first.
- With one deck, a flush cannot contain a pair, because a suit holds each rank once. With several decks it can, and the order of the tests then matters. The flush must also compare its highest card first, and not its repeated rank.
- "Discard any non-pair hand" sounds like it removes weak hands, but it also removes three of a kind. Repeat the rule back to the interviewer with an example.
- `max` returns one player and hides a tie. Collect every player who has the best key.
- Dealing three cards to one player and then three to the next gives different hands from dealing around the table.
- The log should record a discard before the result. If the result is computed first and logged first, the order is wrong even though the winner is right.
- In C++, a comparator for a priority queue costs time and is easy to reverse. A `std::tuple` with `std::max_element` avoids it. One report says that only Part 1 was finished for this reason.
- The round holds a lot of code. A senior candidate who used Java finished just as time ran out. Use the language that you write fastest.

**Practice plan from the source:**

- **20 minutes:** Write the dealing and the hand key with the category order as a setting. Check the card counts, the deal order, and that every order of the same three cards gives the same key.
- **15 minutes:** Test each category, equal categories and ties under a written tie rule. Then switch to the Part 2 order, and check that only comparisons with a flush change.
- **15 minutes:** Add the discard step as a parameter. Run the same deal with and without it, and check the log order.

**How to say it in the interview:**

1. "I will confirm the Ace, the tie rules and what equal hands should return, and then write those choices as comments."
2. "The rules will probably change, so the category order and the discard rule will be inputs to the game."
3. "I will turn a hand into a tuple: category strength first, then the ranks with repeated ranks in front. Python then compares hands for me."
4. "I will test the comparison alone, with one case for each category, one case for each tie break and one full tie, before I write the dealing."
5. "The game deals one card per turn, logs each event as data, and formats the text at the end."
6. "For Part 2 I add one test and one entry in the order. For Part 3 I pass a function, and I check that the same deal gives the same log up to the first discard."
