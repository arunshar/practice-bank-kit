# g132: Restaurant waitlist that finds the earliest party that fits a table

**Metadata:** kind coding, topic stacks, queues and monotonic structures, roles SWE (one linked discussion is about a data engineer interview), level not stated on the page, round onsite coding (45 minutes), last asked Nov 2026, mentions 2, difficulty medium.

**Source:** a reported Google interview (Nov 2026). The mention count is the number of related discussions listed on the page, dated February and November 2026. The page rates the frequency as low. Its tags are data structure and object-oriented design.

## Problem

Design and implement the waitlist of a restaurant as a class. Each party has an id and a number of people.

- **Join:** A party goes to the end of the list. An id that is already on the list must not be added a second time. The number of people must be positive.
- **Leave:** A party can give up and leave from any place in the list.
- **Find a party for a table:** Given the number of seats of a free table, return the party that joined first among all parties with at most that many people. Return nothing when no party fits.

The reports differ on one point, so ask about it before you code. In one version, the last call only looks up the party, and the party stays on the list. In the other version, the party sits down and leaves the list. Support both.

Write the class `RestaurantWaitlist()` with these methods. The source uses several names for the same calls, and I picked one for each.

| Method | Result |
|---|---|
| `join(group_id, group_size)` | `True` if the party was added, `False` if the id is already waiting |
| `leave(group_id)` | `True` if the party was removed, `False` if it was not waiting |
| `find_first_match(table_size)` | the id of the party, or `None`, and the list does not change |
| `serve(table_size)` | the same party, which is now removed, or `None` |
| `waiting()` | the ids of all waiting parties in the order of joining (this method is mine) |

## Examples

Examples 1 and 2 come from the source. Example 3 is mine.

**Example 1, look up only:** Alice joins with 2 people, then Bob with 4, then Carol with 6.

| Call | Result | Reason |
|---|---|---|
| `find_first_match(3)` | `Alice` | Bob and Carol need more seats |
| `find_first_match(5)` | `Alice` | Alice and Bob fit, and Alice joined first |
| `leave(Alice)` | `True` | |
| `find_first_match(5)` | `Bob` | |
| `find_first_match(2)` | `None` | Bob and Carol are too large |

**Example 2, serve and remove:** A joins with 2 people, B with 4, C with 3 and D with 2. Then B leaves.

| Call | Result | Reason |
|---|---|---|
| `serve(4)` | `A` | A, C and D fit, and A joined first |
| `serve(3)` | `C` | A sits already, and C came earlier than D |
| `serve(1)` | `None` | D has 2 people |

**Example 3, a large party at the front:** A joins with 6 people, B with 1 and C with 4. Then `serve(4)` gives B, because A does not fit and B joined before C. After that, `serve(6)` gives A.

## Constraints

- Among the parties that fit, the order of joining decides.
- Parties leave from any place, and both leaving and matching should be fast. The source says that a plain queue cannot give both.
- The source gives no sizes. For practice, assume up to $10^5$ waiting parties and tables with at most a few dozen seats.

## Variants

1. **Look up or remove (source):** `find_first_match` and `serve` cover the two versions.

## Follow-ups

The first four come from the source. The last one is mine.

1. `find_first_match` is called again and again. How do you make it faster? Write the class `FastWaitlist(largest_table)` with the same methods. It knows the number of seats of the largest table in the restaurant.
2. What happens when the table is much larger than any waiting party?
3. Several hosts call `join`, `leave` and `serve` at the same time. What can go wrong?
4. How would you extend the design to tables of different shapes, to one party that is split across tables, and to an estimate of the waiting time?
5. Can a large party wait forever? What would you do about it?

## Assumptions

- **Fit:** A party fits when its number of people is at most the number of seats. An exact fit counts.
- **Repeated id:** `join` returns `False` and keeps the first entry with its old size and place.
- **Joining again:** After a party has left or sat down, its id may join again. It then goes to the end.
- **Equal times:** Two parties never tie. The order of the `join` calls is the order of the list. With several threads, it is the order in which the calls take effect.
- **Ids:** They are nonempty strings. Other ids raise `ValueError`.
- **Sizes:** Party sizes and table sizes are positive integers. Other values raise `ValueError`, and the list does not change.
- **Too large for the restaurant:** `RestaurantWaitlist` does not know the tables, so it accepts every size. `FastWaitlist.join` raises `ValueError` for a party that is larger than the largest table, because it could never sit down.
- **Tables:** The class does not store tables. The caller says when a table is free and how many seats it has.
