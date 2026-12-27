"""Loan handlers. Each one returns (status, body)."""


def create_loan(store, borrower, amount):
    loan = {
        "id": store.next_loan_id(),
        "borrower": borrower,
        "lender": None,
        "amount": amount,
        "status": "open",
    }
    return 201, {"loan": loan}


def list_loans(store, user):
    loans = [
        loan for loan in store.all_loans()
        if loan["borrower"] != user and loan["lender"] != user
    ]
    return 200, {"loans": loans}


def fund_loan(store, lender, loan_id):
    loan = store.get_loan(loan_id)
    if loan is None:
        return 404, {"error": "Loan not found"}
    if store.balances[lender] < 0:
        return 400, {"error": "Insufficient balance"}
    store.balances[lender] -= loan["amount"]
    store.balances[loan["borrower"]] += loan["amount"]
    loan["lender"] = lender
    loan["status"] = "funded"
    store.save_loan(loan)
    return 200, {"loan": loan}


def repay_loan(store, borrower, loan_id):
    loan = store.get_loan(loan_id)
    if loan is None:
        return 404, {"error": "Loan not found"}
    store.balances[borrower] -= loan["amount"]
    store.balances[loan["lender"]] += loan["amount"]
    loan["status"] = "repaid"
    store.save_loan(loan)
    return 200, {"loan": loan}
