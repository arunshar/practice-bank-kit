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
