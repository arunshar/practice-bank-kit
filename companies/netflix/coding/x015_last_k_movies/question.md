# x015: Group users by their last k movies

- **Kind:** coding
- **Topic:** arrays, hashing and prefix sums
- **Roles:** Software Engineer
- **Level:** not stated
- **Round:** one report titled as an online assessment overview
- **Reported month:** Dec 2025
- **Mentions:** 1 full report. The guide also counts 2 for a joint row on music playlist and movie history, which this entry shares with x016 (listening_history).
- **Source:** a reported Netflix interview (Dec 2025)

## Problem

You receive the viewing histories of many users. Each row of `users` starts with a user id. The rest of the row holds the ids of the movies that this user watched, from the oldest view to the newest view. You also receive an integer `k`.

Look only at the `k` most recent movies of each user. Two users belong together when those recent movies form the same set, so the order of the views inside the window does not matter.

Write `group_users_by_last_k_movies(users, k)`. It returns a list of groups, and each group is a tuple of user ids in lexicographic order. A user who matches nobody still appears, in a group of one.

## Examples

The source gives one example:

- `users = [['user1', 1, 2, 3], ['user2', 3, 1, 2], ['user3', 1, 2, 3]]`, `k = 2` returns `[('user1', 'user3'), ('user2',)]`. The windows are {2, 3}, {1, 2} and {2, 3}.

These examples are added for study and do not come from the source:

- `users = [['b', 1, 2], ['a', 9, 2, 1]]`, `k = 2` returns `[('a', 'b')]`, because the order of views is ignored.
- `users = [['a', 7], ['b', 7]]`, `k = 3` returns `[('a', 'b')]`, because both short histories are {7}.
- `users = [['a', 5, 5], ['b', 4, 5]]`, `k = 2` returns `[('a',), ('b',)]`, because the windows are {5} and {4, 5}.
- `users = [['user2', 1], ['user10', 1]]`, `k = 1` returns `[('user10', 'user2')]`, because ids are compared as text.

## Constraints

- The source gives no size limits. Plan for many users and for histories much longer than `k`.
- `k` is an integer of at least 1.
- Movie ids are integers in the source example.

## Variants

The source has no fully described variant. The guide only lists history grouping next to a music playlist question with an object design label. The three variants below are study versions.

1. **Repeats count:** Two users match only when their last `k` views hold the same movies the same number of times. Write `group_users_counting_repeats(users, k)`.
2. **Distinct movies:** The window is the `k` most recent different movies, so a rewatch does not use up a place. Write `group_users_by_last_k_distinct_movies(users, k)`.
3. **Live object:** Views arrive one at a time. Write a class `RecentMovieGroups(k)` with `record_view(user_id, movie_id)`, `group_of(user_id)` and `groups()`.

## Follow-ups

1. This follow-up comes from the source. Return all pairs of users whose last `k` movies have at least `m` movies in common. Write `pairs_with_shared_movies(users, k, m)`. For the source example, `m = 2` gives `[('user1', 'user3')]`, and `m = 1` gives all three pairs. These two outputs were worked out for this bank.
2. This follow-up is added for study. Can the pairs of follow-up 1 be merged into groups in the way that the base problem does?
3. This follow-up is added for study. How do you handle a movie that almost every user watched recently?
4. This follow-up is added for study. How do you run the base problem when the histories do not fit on one machine?

## Assumptions

- **Group order:** The source does not state it. Groups appear in the order in which their first member appears in the input, which agrees with the source example.
- **Short histories:** The source does not state this rule. A user with fewer than `k` movies is compared on the full history. The user id is never treated as a movie.
- **Empty histories:** A row that holds only a user id has an empty set. All such users form one group.
- **Repeats:** The word "set" is taken literally. A movie watched twice inside the window counts once, and both views use up places in the window.
- **Id order:** Lexicographic order is Python string order, so uppercase letters come before lowercase ones and `user10` comes before `user2`.
- **Invalid input:** `ValueError` is raised when `k` is not an integer or is below 1, when a row is empty or is not a list or tuple, when a user id is not a string, and when two rows have the same user id. Booleans do not count as integers here.
- **Movie ids:** Any hashable value works. The integer `1` and the text `'1'` are different movies.
- **Pairs:** Each pair is written with the smaller id first, and the list of pairs is sorted. A repeated movie counts once toward `m`, and an overlap of exactly `m` qualifies.
- **Limits of m:** `m = 0` returns every pair of users. A negative or non-integer `m` raises `ValueError`. An `m` above `k` returns an empty list.
- **Live object:** A user becomes known at the first recorded view. `groups()` orders the groups by their earliest known member, and `group_of` raises `ValueError` for an unknown user.
