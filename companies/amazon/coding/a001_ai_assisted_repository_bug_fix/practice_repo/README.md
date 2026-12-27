# Loan service (practice repository)

This is a small stand-in written for this bank. It is not the real assessment repository.

## Run the checks

```bash
python3 check_loans.py
```

## Expected behavior

- `create_loan(borrower, amount)` saves an open loan and returns status 201 with the loan.
- `list_loans(user)` returns status 200 with every loan that the user borrowed or funded.
- `fund_loan(lender, loan_id)` moves the amount from the lender to the borrower and marks the loan `funded`. It returns status 200.
- `repay_loan(borrower, loan_id)` moves the amount back to the lender and marks the loan `repaid`. It returns status 200.
- No user may end up with a negative balance. A user who cannot pay gets status 400 and the message `Insufficient balance`, and nothing changes. A balance equal to the amount is enough.
- The store hands out copies of its records.

## Reported issues

1. A user cannot create a loan.
2. A user cannot view existing loans.
3. A user can fund a loan without enough balance.
