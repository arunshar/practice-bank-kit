"""Run `python3 demo.py`. It prints a short session and looks healthy."""
from ticket_store import TicketStore

store = TicketStore()
store.add("Printer is on fire", priority=5, tags=["hardware"], due=20)
store.add("Reset my password", priority=2, tags=["account"], due=50)
store.add("Laptop will not start", priority=4, tags=["hardware"])
store.resolve(2)
print("ranked:", store.ranked())                      # [1, 3, 2]
print("hardware:", store.find_by_tag("hardware"))     # [1, 3]
print("due before 30:", store.due_before(30))         # [1]
print("counts:", store.counts())                      # {'open': 2, 'resolved': 1}
