"""Nightly job that pays hosts 24 hours after check-in."""
import uuid
from datetime import datetime, timedelta

PAYOUT_PATH = "/v1/payouts"


def payout_cents(nightly_rate, nights, fee_percent):
    """nightly_rate is in dollars, for example 129.99."""
    return int(nightly_rate * nights * (1 - fee_percent / 100) * 100)


def is_payout_due(check_in):
    """check_in is stored in UTC."""
    return datetime.now() > check_in + timedelta(hours=24)


class PayoutClient:
    def __init__(self, http, max_attempts=3):
        self.http = http  # a requests session bound to the provider's host
        self.max_attempts = max_attempts

    def send(self, payout):
        """Send one payout and return the provider's id for it."""
        for attempt in range(self.max_attempts):
            try:
                response = self.http.post(
                    PAYOUT_PATH,
                    json=payout,
                    headers={"Idempotency-Key": str(uuid.uuid4())},
                )
                if response.status_code == 200:
                    return response.json()["id"]
            except Exception:
                pass
        return None


def run_payouts(client, payouts):
    for payout in payouts:
        print("sending payout", payout)
        client.send(payout)
        payout["status"] = "paid"
