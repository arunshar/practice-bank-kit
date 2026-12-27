# s022: AI agent round: find planted bugs in a small project, then persist its data to disk

**Kind:** coding | **Topic:** AI-usage and collaboration probes | **Roles:** Software Engineer | **Level:** untagged | **Round:** coding round with AI allowed. The June report is filed as a phone screen with four voice rounds, and the trend guide places the round in onsites. | **Reported month:** May and Jun 2026 | **Difficulty:** untagged | **Mentions:** 2

**Source:** reported Microsoft interviews (May 2026 and Jun 2026). Only a short summary was available. It names the tasks and says nothing about the project. The trend guide adds that some Copilot and MAI (Microsoft AI) onsites require you to bring your own agent. The ticket tracker, its rules, its planted bugs and all examples below were written for this bank as a stand-in.

## Problem

You receive an archive that holds a small project you have never seen. You open it in your own editor with your own coding agent. The round has two tasks and one rule.

1. **Find the bugs:** Find the planted bugs and fix them.
2. **Add persistence:** The project keeps all its data in memory. Add a feature that saves the data to disk and loads it back.
3. **Explain as you go:** Say what the agent produced, why you trust it or not, and how you checked it.

**The stand-in project** is a ticket tracker for a support desk. Copy the folder `starter/` to a scratch place and work there. `python3 demo.py` prints a session that looks healthy. The two files that matter are below.

`starter/ticket_store.py`:

```python
"""A small in-memory ticket tracker for a support desk."""
import queries

class TicketStore:
    def __init__(self):
        self._tickets = {}      # id -> ticket dict
        self._by_tag = {}       # tag -> set of ids
        self._open = 0          # number of tickets that are not resolved

    def add(self, title, priority=3, tags=[], due=None):
        if not isinstance(title, str) or not title:
            raise ValueError("title must be a non-empty string")
        if type(priority) is not int or not 1 <= priority <= 5:
            raise ValueError("priority must be an integer from 1 to 5")
        ticket_id = len(self._tickets) + 1
        self._tickets[ticket_id] = {
            "id": ticket_id, "title": title, "priority": priority,
            "tags": tags, "due": due, "resolved": False,
        }
        self._index(ticket_id, tags)
        self._open += 1
        return ticket_id

    def get(self, ticket_id):
        return self._tickets[ticket_id]

    def add_tag(self, ticket_id, tag):
        ticket = self._tickets[ticket_id]
        if tag not in ticket["tags"]:
            ticket["tags"].append(tag)
            self._index(ticket_id, [tag])

    def set_tags(self, ticket_id, tags):
        ticket = self._tickets[ticket_id]
        ticket["tags"] = list(tags)
        self._index(ticket_id, tags)

    def resolve(self, ticket_id):
        ticket = self._tickets[ticket_id]
        ticket["resolved"] = True
        self._open -= 1
        return True

    def remove(self, ticket_id):
        ticket = self._tickets.pop(ticket_id)
        for tag in ticket["tags"]:
            self._by_tag[tag].discard(ticket_id)
        if not ticket["resolved"]:
            self._open -= 1

    def purge_resolved(self):
        removed = 0
        for ticket_id, ticket in self._tickets.items():
            if ticket["resolved"]:
                self.remove(ticket_id)
                removed += 1
        return removed

    def find_by_tag(self, tag):
        return sorted(self._by_tag.get(tag, ()))

    def ranked(self):
        return queries.ranked(self._tickets.values())

    def page(self, number, size):
        return queries.page(self.ranked(), number, size)

    def due_before(self, time):
        return queries.due_before(self._tickets.values(), time)

    def counts(self):
        return {"open": self._open, "resolved": len(self._tickets) - self._open}

    def _index(self, ticket_id, tags):
        for tag in tags:
            self._by_tag.setdefault(tag, set()).add(ticket_id)
```

`starter/queries.py`:

```python
"""Read-only questions about a set of tickets."""

def ranked(tickets):
    """Ids of all tickets, most urgent first. Older tickets win ties."""
    ordered = sorted(tickets, key=lambda t: (t["priority"], t["id"]), reverse=True)
    return [t["id"] for t in ordered]

def page(ids, number, size):
    """One page of ids. The first page is number 1."""
    if number < 1 or size < 1:
        raise ValueError("number and size must be at least 1")
    start = number * size
    return ids[start:start + size]

def due_before(tickets, time):
    """Ids of open tickets that are due strictly before `time`."""
    return sorted(
        t["id"] for t in tickets
        if t["due"] and t["due"] <= time and not t["resolved"]
    )
```

**The rules that the tracker should follow:**

- `add(title, priority=3, tags=(), due=None)` creates an open ticket and returns its id. The ids are 1, 2, 3 and so on. An id is never used twice, even after its ticket is removed.
- `get(ticket_id)` returns a dict with the keys `id`, `title`, `priority`, `tags`, `due` and `resolved`. `tags` is a list.
- The store owns its data. Changing a list that you passed in, or a dict that you got back, never changes the store.
- `add_tag(ticket_id, tag)` adds one tag at the end, and it does nothing when the ticket already has it. `set_tags(ticket_id, tags)` replaces all tags.
- `resolve(ticket_id)` returns `True` when the ticket was open. It returns `False` and changes nothing when the ticket was already resolved.
- `remove(ticket_id)` deletes a ticket. `purge_resolved()` deletes all resolved tickets and returns how many there were.
- `find_by_tag(tag)` returns the ids that carry the tag now, in increasing order.
- `ranked()` returns all ids. Priority 5 is the most urgent and comes first. Among equal priorities, the smaller id comes first.
- `page(number, size)` cuts `ranked()` into pages. The first page has number 1.
- `due_before(time)` returns the ids of open tickets whose due time is strictly less than `time`, in increasing order.
- `counts()` returns `{"open": a, "resolved": b}`.
- A bad argument raises `ValueError`, and an unknown id raises `KeyError`. Neither changes the store.

**The feature:**

- `store.save(path)` writes the whole store to one file.
- `load_store(path)` returns a new `TicketStore` that behaves exactly like the saved one, now and after later calls.
- If a save fails or the machine stops halfway, `path` still holds a complete file that loads. It is the earlier save, or the new one when the stop came after the switch.
- `load_store` raises `CorruptDataError`, a kind of `ValueError`, for a file that was cut short or altered by accident.

Put your final code in one module with the names `TicketStore`, `load_store` and `CorruptDataError`. The tests import those, together with the names in the Variants section.

## Examples

The source shows no example. All of these were written for this bank.

**Example 1:** A normal session.

| Step | Call | Returns |
|---|---|---|
| 1 | `add("Printer is on fire", 5, ["hardware"], 20)` | 1 |
| 2 | `add("Reset my password", 2, ["account"], 50)` | 2 |
| 3 | `add("Laptop will not start", 4, ["hardware"])` | 3 |
| 4 | `resolve(2)` | `True` |
| 5 | `ranked()` | `[1, 3, 2]` |
| 6 | `find_by_tag("hardware")` | `[1, 3]` |
| 7 | `due_before(30)` | `[1]` |
| 8 | `counts()` | `{"open": 2, "resolved": 1}` |

**Example 2:** Save and load. After Example 1, run `remove(3)`, `save("tickets.dat")` and `load_store("tickets.dat")`. The loaded store has tickets 1 and 2 with the same fields. Its next `add` returns 4.

**Example 3 (for the variant):** Open `DurableTicketStore("db")`, run Example 1, and kill the process without any save. Open `DurableTicketStore("db")` again. All three tickets are there, and ticket 2 is resolved.

## Constraints

- The source gives no sizes, no language and no time limit for this part. The round guide gives 45 to 60 minutes for a phone screen and about an hour for an onsite round.
- An AI agent is allowed in this round, and explaining its output is required. Another round in the same loop forbids AI.
- The stand-in uses the Python 3 standard library only.
- One process and one thread use the store at a time.
- A finished save or change must survive a sudden stop of the machine, so the bytes must be flushed with `os.fsync`.

## Variants

The source shows no variant. This one was added for the bank, because an interviewer can easily ask what happens to the changes made after the last save.

1. **No change is ever lost:** `DurableTicketStore(folder)` has the same methods, and each change is on disk before its call returns.
   - The folder holds two files, named by the constants `SNAPSHOT_NAME` and `LOG_NAME`. The first holds a full copy of the store. The second holds the changes made since that copy, one line per change, and it only grows at its end.
   - `checkpoint()` writes a new full copy and empties the second file.
   - Opening the same folder again gives the state after the last finished change. A half-written change at the end of the file is dropped.
   - Other damage that the files can show raises `CorruptDataError`.
   - When a disk write fails, the call raises `OSError` and memory stays as it was. The object then refuses further changes with `RuntimeError` until the folder is opened again.
   - `close()` ends the use of the folder, and a `with` block calls it. After that, reads still work and changes raise `RuntimeError`.

## Follow-ups

The source shows no follow-up. These were written for this bank.

1. How do you know that you found all the bugs?
2. The agent proposes a fix. What do you check before you accept it?
3. Why JSON? When would you choose SQLite or another format?
4. What must change when several threads or several processes use the store?
5. One flush per change is slow. How do you make it faster, and what do you give up?
6. The next release adds a field to each ticket. How do old files keep working?
7. The data no longer fits in memory. What do you do?

## Assumptions

**About the round:**

- The reports say "bugs" in one place and "a planted bug" in another. The stand-in holds several, and `solution.md` lists them.
- The language is not stated, so this entry uses Python.

**About the tracker:**

- A title is a non-empty string. A priority is an integer from 1 to 5. A due time is any integer or `None`, so 0 and negative times are real due times. `True` and `False` do not count as integers.
- Each tag is a non-empty string. Repeated tags in one call are kept once, at the first position. One plain string in place of a list raises `ValueError`.
- A ticket with `due == time` is not returned by `due_before(time)`.
- A page past the end is an empty list. `number` and `size` must be integers of at least 1.
- Resolved tickets stay in `ranked()` and `find_by_tag()`.
- Any id that is not in use raises `KeyError`, whatever its type is. `True` equals 1 in Python, so it finds ticket 1.

**About the files:**

- The format is free, and only this program reads the file. `load_store` on a missing file raises `FileNotFoundError`.
- The check for damage covers accidents. It does not stop a person who edits the file on purpose.
- A failed save leaves no extra file behind. A killed process may leave one temporary file, which does no harm.
- In the variant, a change counts as finished when its line has its newline. Bytes after the last newline are a half-written change. If an accident removes the end of the file later, the lost changes look the same, so no error is raised.
- `purge_resolved()` is one change, so a crash keeps all of it or none of it.
- When one of the two files is missing although the other shows that it held data, opening raises `CorruptDataError`.
