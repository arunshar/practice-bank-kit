# s097: Whether two people are connected through friendships

**Metadata:** kind coding, topic graph traversal, topological order and union-find, roles Software Engineer or untagged, level not shown, round not shown, reported month not shown, difficulty untagged, mentions 1.

**Source:** a reported Microsoft interview (month not shown). The answer is reused from the ByteDance bank (b055) and adapted to people and names. Only a title in a list of coding problems was available. The problem below is the standard form that fits the title, so every detail beyond the title is our own.

## Problem

You are given a list of friendships. Each friendship is a pair of names, and it goes both ways. When Ana is a friend of Ben, Ben is also a friend of Ana.

Two people are connected when a chain of friendships leads from one to the other. The chain can have any length, so a friend of a friend counts. Given two people, decide whether they are connected.

Write `are_connected(friendships, person_a, person_b)`, which returns a boolean.

## Examples

The source shows no example. All of these are our own.

| Friendships | person_a | person_b | Output | Reason |
|---|---|---|---|---|
| (Ana, Ben), (Ben, Cal), (Dee, Eli) | Ana | Cal | `True` | Ben links the two people. |
| (Ana, Ben), (Ben, Cal), (Dee, Eli) | Ana | Eli | `False` | Ana can reach only Ben and Cal. |
| (Dee, Cal), (Cal, Ben), (Ben, Ana) | Ana | Dee | `True` | A friendship works in both directions, whatever its written order. |
| none | Ana | Ana | `True` | A person is connected to themselves. |
| (Ana, Ben) | Ana | Zoe | `False` | Zoe has no friendships. |
| (Ana, Ben), (Ben, Ana), (Cal, Cal) | Ana | Cal | `False` | A repeated pair and a pair with one person twice add nothing. |

## Constraints

The source shows no limits. We use these.

- There are 0 to $2 \cdot 10^5$ friendships.
- Each name is a non-empty string of at most 30 characters.
- A friendship can appear more than once, in either order.

## Variants

The source shows no variant. These five are our own practice versions.

1. **Return the chain:** Return one chain with the fewest friendships, as a list of names from `person_a` to `person_b`, or `None` when they are not connected. The function is `friend_chain(friendships, person_a, person_b)`.
   - Example: with (Ana, Ben), (Ben, Cal), (Cal, Dee), (Ana, Eli), (Eli, Dee), the chain from Ana to Dee is `["Ana", "Eli", "Dee"]`.
2. **Limited distance:** Decide whether a chain of at most `max_steps` friendships links the two people. The function is `connected_within(friendships, person_a, person_b, max_steps)`.
   - Example: with (Ana, Ben), (Ben, Cal), Ana and Cal are linked within 2 steps but not within 1 step.
3. **Friendships arrive between queries:** Each query must be answered at once. The class is `FriendNetwork()`, with `add_friendship(a, b)`, `connected(a, b)` and `group_size(person)`. The call `add_friendship` returns `True` when the two people were not connected before it, and `False` otherwise. The call `group_size` counts everyone connected to the person, including that person.
   - Example: add (Ana, Ben) and (Cal, Dee). The query (Ana, Dee) gives `False`. Add (Ben, Cal), and the same query gives `True`. The group of Ana then has 4 people.
4. **First moment of connection:** Friendships arrive in a known order. Return how many must arrive before the two people are connected, or `None` if that never happens. The function is `friendships_until_connected(friendships, person_a, person_b)`.
   - Example: with (Ana, Ben), (Cal, Dee), (Ben, Cal), (Ana, Dee), the answer for Ana and Dee is 3.
5. **One-way follows:** A pair (a, b) now means that a follows b, and a chain must respect that direction. The function is `can_reach_by_follows(follows, start, target)`.
   - Example: with (Ana, Ben), (Ben, Cal), Ana reaches Cal, but Cal does not reach Ana.

## Follow-ups

The source shows no follow-up. These are our own.

1. Which methods could you use here, and which one do you choose?
2. What changes if there are many queries on the same friendships?
3. What changes if people can also end a friendship?
4. How would you answer this for a real social network with hundreds of millions of people?
5. What do you do when the friendship list does not fit in memory?
6. Does your method for variant 3 also work for one-way follows?

## Assumptions

- **Fixed or growing data:** The title does not say whether friendships arrive between queries. The base problem uses a fixed list and one query. Variant 3 covers the other reading.
- **Input form:** People are identified by names, and the input is a list of pairs. An interviewer may give numbers or a matrix, so ask first.
- **Same person:** A person is connected to themselves, with a chain of length 0. This holds even when the person appears in no friendship.
- **Unknown people:** A name that appears in no friendship is a person with no friends. It is not an error.
- **Name comparison:** Names match only when they are exactly equal, so "Ana" and "ana" are two people. Two people never share a name.
- **Bad input:** A name that is not a string, or is empty, raises `ValueError`. A friendship that is not a list or tuple of exactly two names also raises `ValueError`. The check covers the whole list, even when the two people are the same. Variant 4 is the one exception, and it is described below.
- **Self-friendship:** A pair that names one person twice is accepted and has no effect on any answer.
- **Step limit:** `max_steps` is an integer of at least 0, and a chain of exactly `max_steps` friendships counts. A negative number, a boolean or a float raises `ValueError`.
- **Equal shortest chains:** Any chain with the fewest friendships is accepted. The chain from a person to themselves is the list with that one name.
- **Counting arrivals:** The count in variant 4 is 0 when the two people are the same. The function stops reading at the friendship that connects them, so later pairs are not checked.
- **Size limits:** The code does not enforce the upper limits.
- **Input is unchanged:** No function changes the caller's list.
