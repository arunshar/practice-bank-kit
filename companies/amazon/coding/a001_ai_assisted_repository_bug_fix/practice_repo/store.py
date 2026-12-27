"""In-memory stand-in for the database. Reads return copies, as a real database would."""
import copy


class Store:
    def __init__(self, balances):
        self.balances = dict(balances)
        self._loans = {}

    def next_loan_id(self):
        return len(self._loans) + 1

    def save_loan(self, loan):
        self._loans[loan["id"]] = copy.deepcopy(loan)

    def get_loan(self, loan_id):
        return copy.deepcopy(self._loans.get(loan_id))

    def all_loans(self):
        return [copy.deepcopy(loan) for loan in self._loans.values()]
