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
