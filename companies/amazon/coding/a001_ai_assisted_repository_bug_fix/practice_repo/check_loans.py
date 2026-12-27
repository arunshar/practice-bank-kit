"""The bundled checks. The file name keeps the bank's own test runner from collecting it."""
import unittest

from loans import create_loan, fund_loan, list_loans, repay_loan
from store import Store


class LoanChecks(unittest.TestCase):
    def setUp(self):
        self.store = Store({"ana": 100, "bo": 100, "cy": 10})

    def test_create_loan(self):
        status, body = create_loan(self.store, "ana", 60)
        self.assertEqual(status, 201)
        self.assertEqual(self.store.get_loan(body["loan"]["id"]), body["loan"])

    def test_view_existing_loans(self):
        create_loan(self.store, "ana", 60)
        create_loan(self.store, "bo", 5)
        status, body = list_loans(self.store, "ana")
        self.assertEqual((status, [loan["id"] for loan in body["loans"]]), (200, [1]))

    def test_fund_loan(self):
        create_loan(self.store, "ana", 100)
        status, body = fund_loan(self.store, "bo", 1)
        self.assertEqual((status, body.get("loan", {}).get("status")), (200, "funded"))
        self.assertEqual(self.store.balances, {"ana": 200, "bo": 0, "cy": 10})

    def test_fund_loan_with_insufficient_balance(self):
        create_loan(self.store, "ana", 60)
        self.assertEqual(fund_loan(self.store, "cy", 1), (400, {"error": "Insufficient balance"}))
        self.assertEqual(self.store.balances, {"ana": 100, "bo": 100, "cy": 10})

    def test_repay_loan(self):
        create_loan(self.store, "ana", 60)
        fund_loan(self.store, "bo", 1)
        status, body = repay_loan(self.store, "ana", 1)
        self.assertEqual((status, body.get("loan", {}).get("status")), (200, "repaid"))
        self.assertEqual(self.store.balances, {"ana": 100, "bo": 100, "cy": 10})

    def test_repay_loan_with_insufficient_balance(self):
        create_loan(self.store, "ana", 60)
        fund_loan(self.store, "bo", 1)
        self.store.balances["ana"] = 59
        self.assertEqual(repay_loan(self.store, "ana", 1), (400, {"error": "Insufficient balance"}))
        self.assertEqual(self.store.balances, {"ana": 59, "bo": 40, "cy": 10})


if __name__ == "__main__":
    unittest.main()
