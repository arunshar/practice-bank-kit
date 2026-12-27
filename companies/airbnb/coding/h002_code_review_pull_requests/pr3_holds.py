"""Holds the nights of a listing for ten minutes while a guest pays.

The booking API calls this from its request threads. Each web server creates
one HoldService at startup, and a background thread calls sweep() every minute.
"""
import asyncio
import threading
import time
from datetime import timedelta


class HoldService:
    holds = {}  # (listing_id, night) -> (guest_id, expires_at)

    def __init__(self, repo, ttl_seconds=600):
        self.repo = repo  # writes bookings to the main database
        self.ttl_seconds = ttl_seconds
        self.lock = threading.Lock()

    def is_free(self, listing_id, night):
        hold = self.holds.get((listing_id, night))
        return hold is None or hold[1] < time.time()

    def place_hold(self, listing_id, guest_id, check_in, check_out):
        """Hold every night of the stay. Return False when a night is taken."""
        for offset in range((check_out - check_in).days + 1):
            night = check_in + timedelta(days=offset)
            if not self.is_free(listing_id, night):
                return False
            self.holds[(listing_id, night)] = (guest_id, time.time() + self.ttl_seconds)
        return True

    def confirm(self, listing_id, guest_id, check_in, check_out):
        """Turn the hold into a booking after the payment succeeds."""
        self.lock.acquire()
        self.repo.save_booking(listing_id, guest_id, check_in, check_out)
        self.lock.release()

    def sweep(self):
        for key, (_, expires_at) in self.holds.items():
            if expires_at < time.time():
                del self.holds[key]


async def notify_guest(mailer, guest_id):
    mailer.send(guest_id)  # send is a coroutine function


async def notify_guests(mailer, guest_ids):
    """Tell every waiting guest that the nights are free again."""
    for guest_id in guest_ids:
        asyncio.create_task(notify_guest(mailer, guest_id))
