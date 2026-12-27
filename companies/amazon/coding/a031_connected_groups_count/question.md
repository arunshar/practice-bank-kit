# a031: Count connected groups

**Metadata:** kind: coding | topic: graph traversal, topological order and union-find | roles: SWE | level: not reported | round: not reported | reported month: not reported | difficulty: medium | mentions: 2 (low frequency)

**Source:** a reported Amazon interview (month not given). Only a two-line summary was available, plus two related titles. The function interface, the examples and the limits below are mine.

## Problem

You have `n` items, labeled `0` to `n - 1`, and a list of links. A link `(a, b)` says that items `a` and `b` belong to the same group. The items could be products that share a category, or they could be nodes of a graph.

The relation is transitive. If `a` is grouped with `b`, and `b` is grouped with `c`, then all three are in one group. An item with no links forms a group by itself.

Write `count_groups(n, links)`, which returns the number of distinct groups.

## Examples

The source shows no examples. All of these are mine.

| n | links | groups | answer |
|---|---|---|---|
| 6 | `[(0, 1), (1, 2), (3, 4)]` | {0, 1, 2}, {3, 4}, {5} | 3 |
| 4 | `[]` | {0}, {1}, {2}, {3} | 4 |
| 4 | `[(0, 1), (2, 3), (1, 2)]` | {0, 1, 2, 3} | 1 |
| 3 | `[(0, 1), (1, 0), (2, 2)]` | {0, 1}, {2} | 2 |
| 0 | `[]` | none | 0 |

## Constraints

The source gives no limits. These are my working limits.

- `0 <= n <= 200,000`
- `0 <= len(links) <= 200,000`
- Each link holds two integer labels from `0` to `n - 1`.
- A single group may contain every item, and its links may form one long chain.

## Variants

The first two variants come from the source summary. The next two are known only from related titles, so their details are mine.

1. **Group sizes:** `group_sizes(n, links)` returns the size of every group, from largest to smallest. The first example gives `[3, 2, 1]`.
2. **Links that close a cycle:** `closes_cycle(n, links)` processes the links in order. It returns one boolean per link, which is `True` when that link closes a cycle with the links before it. For `n = 4` and links `[(0, 1), (1, 2), (0, 2), (2, 3)]`, it returns `[False, False, True, False]`.
3. **A second method:** One related title asks for the same count with a named graph method. `count_groups_second_way(n, links)` returns the same answer as `count_groups`, but you must compute it with a different method.
4. **Linked accounts:** `link_accounts(accounts)` receives a mapping from account name to a list of attributes, such as an email or a phone number. Two accounts are linked when they share an attribute, and links are transitive. It returns the groups of account names. For `{"ann": ["e:1", "p:7"], "bob": ["p:7", "e:2"], "cat": ["e:2"], "dan": ["e:9"]}`, it returns `[["ann", "bob", "cat"], ["dan"]]`.

## Follow-ups

The source shows no follow-ups. These are likely ones that I added.

1. Links arrive one at a time, and queries for the count, a group's size, or whether two items share a group are mixed in. Build `GroupTracker(n)` with `add_link`, `group_count`, `group_size` and `same_group`.
2. What changes when links can also be removed?
3. The links do not fit on one machine. How do you count the groups?
4. What changes when the links are directed?
5. What changes when the items have string names, or when `n` is huge and only a few items have links?

## Assumptions

- **Input format:** The source does not give one, so the input is `n` and a list of label pairs.
- **Direction:** Links have no direction, so `(a, b)` and `(b, a)` mean the same thing.
- **Isolated items:** An item with no links counts as one group of size 1.
- **Empty input:** `n = 0` gives 0 groups, an empty size list and an empty account list.
- **Self link:** `(a, a)` never changes the groups. It closes a cycle of length one, so its flag is `True`.
- **Repeated link:** A second copy of a link, in either direction, does not change the groups. It counts as a second parallel edge, so its flag is `True`.
- **Invalid input:** A negative `n`, a label outside `0` to `n - 1`, or a label that is not a plain integer raises `ValueError`. Booleans are rejected too.
- **Size ties:** Equal sizes all appear, so two groups of size 2 give `[2, 2]`.
- **Account attributes:** Attributes are strings that match only when they are exactly equal, including case. A repeated attribute inside one account has no effect.
- **Account names and attributes:** They are separate name spaces. An attribute that equals some account's name does not link to that account.
- **Account output:** Names are sorted inside each group, and groups are ordered by their first name. An account with no attributes is alone.
- **Account input error:** One bare string in place of a list of attributes raises `ValueError`, because Python would silently read it as single characters.
