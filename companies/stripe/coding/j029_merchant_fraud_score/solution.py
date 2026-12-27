"""j029: Merchant fraud score."""

import heapq
from bisect import bisect_left
from collections import defaultdict
from typing import NamedTuple

REPEAT_COUNT = 3  # Transactions needed before a repeat rule applies.


class _Transaction(NamedTuple):
    merchant: str
    amount: int
    customer: str
    hour: int


class _Rule(NamedTuple):
    min_amount: int
    factor: int
    addition: int
    penalty: int


# ---------------------------------------------------------------- parsing

def _cells(row: str, count: int) -> list[str]:
    cells = [cell.strip() for cell in row.split(",")]
    if len(cells) != count:
        raise ValueError(f"expected {count} cells: {row!r}")
    return cells


def _name(text: str) -> str:
    if not text:
        raise ValueError("an id must not be empty")
    return text


def _whole(text: str) -> int:
    # str.isdigit alone also accepts digits from other scripts.
    if not (text.isascii() and text.isdigit()):
        raise ValueError(f"expected a whole number: {text!r}")
    return int(text)


def _parse_transaction(row: str) -> _Transaction:
    merchant, amount, customer, hour_text = _cells(row, 4)
    hour = _whole(hour_text)
    if hour > 23:
        raise ValueError(f"the hour must be 0 to 23: {hour}")
    return _Transaction(_name(merchant), _whole(amount), _name(customer), hour)


def _parse_rule(row: str) -> _Rule:
    return _Rule(*(_whole(cell) for cell in _cells(row, 4)))


def _parse_merchants(rows: list[str]) -> dict[str, int]:
    scores: dict[str, int] = {}
    for row in rows:
        merchant, base = _cells(row, 2)
        if _name(merchant) in scores:
            raise ValueError(f"repeated merchant: {merchant!r}")
        scores[merchant] = _whole(base)
    return scores


def _parse_pairs(
    transactions: list[str], rules: list[str], scores: dict[str, int]
) -> list[tuple[_Transaction, _Rule]]:
    """Join transaction i with rule i, and check that each merchant is known."""
    if len(transactions) != len(rules):
        raise ValueError("there must be one rule per transaction")
    pairs = []
    for transaction_row, rule_row in zip(transactions, rules):
        transaction = _parse_transaction(transaction_row)
        if transaction.merchant not in scores:
            raise ValueError(f"unknown merchant: {transaction.merchant!r}")
        pairs.append((transaction, _parse_rule(rule_row)))
    return pairs


def _format(scores: dict[str, int]) -> list[str]:
    return [f"{merchant},{scores[merchant]}" for merchant in sorted(scores)]


# ------------------------------------------------- one function per rule

def penalty_direction(hour: int) -> int:
    """Return 1 if the penalty is added in this hour, -1 if it is subtracted, else 0.

    Raise ValueError when the hour is outside 0 to 23.
    """
    if not 0 <= hour <= 23:
        raise ValueError(f"the hour must be 0 to 23: {hour}")
    if 12 <= hour <= 17:
        return 1
    if 9 <= hour <= 11 or 18 <= hour <= 21:
        return -1
    return 0


def _apply_factors(scores, pairs) -> None:
    for transaction, rule in pairs:
        if transaction.amount > rule.min_amount:
            scores[transaction.merchant] *= rule.factor


def _apply_additions(scores, pairs) -> None:
    # Keep the count and the sum of each (merchant, customer) group, because
    # the first two transactions also count once the third one exists.
    counts: dict[tuple[str, str], int] = defaultdict(int)
    sums: dict[tuple[str, str], int] = defaultdict(int)
    for transaction, rule in pairs:
        group = (transaction.merchant, transaction.customer)
        counts[group] += 1
        sums[group] += rule.addition
    for group, count in counts.items():
        if count >= REPEAT_COUNT:
            scores[group[0]] += sums[group]


def _apply_penalties(scores, pairs) -> None:
    seen: dict[tuple[str, str, int], int] = defaultdict(int)
    for transaction, rule in pairs:
        group = (transaction.merchant, transaction.customer, transaction.hour)
        seen[group] += 1
        if seen[group] >= REPEAT_COUNT:
            direction = penalty_direction(transaction.hour)
            scores[transaction.merchant] += direction * rule.penalty


def _run(steps, transactions, rules, merchants) -> list[str]:
    scores = _parse_merchants(merchants)
    pairs = _parse_pairs(transactions, rules, scores)
    for step in steps:
        step(scores, pairs)
    return _format(scores)


# ------------------------------------------------------------- the parts

def score_by_amount(
    transactions: list[str], rules: list[str], merchants: list[str]
) -> list[str]:
    """Return the Part 1 rows "merchant_id,score", sorted by merchant id."""
    return _run([_apply_factors], transactions, rules, merchants)


def score_with_repeat_customers(
    transactions: list[str], rules: list[str], merchants: list[str]
) -> list[str]:
    """Return the Part 2 rows "merchant_id,score", sorted by merchant id."""
    steps = [_apply_factors, _apply_additions]
    return _run(steps, transactions, rules, merchants)


def score_with_hourly_penalty(
    transactions: list[str], rules: list[str], merchants: list[str]
) -> list[str]:
    """Return the Part 3 rows "merchant_id,score", sorted by merchant id."""
    steps = [_apply_factors, _apply_additions, _apply_penalties]
    return _run(steps, transactions, rules, merchants)


# -------------------------------------------------------------- variants

def score_with_shared_rules(
    transactions: list[str], shared_rules: list[str], merchants: list[str]
) -> list[str]:
    """Return the rows "merchant_id,score" when every rule checks every transaction.

    Each shared rule is "min_amount,factor".
    """
    scores = _parse_merchants(merchants)
    table = sorted(
        (_whole(minimum), _whole(factor))
        for minimum, factor in (_cells(row, 2) for row in shared_rules)
    )
    minimums = [minimum for minimum, _ in table]
    # products[j] is the product of the j factors with the smallest minimums.
    products = [1]
    for _, factor in table:
        products.append(products[-1] * factor)
    for row in transactions:
        transaction = _parse_transaction(row)
        if transaction.merchant not in scores:
            raise ValueError(f"unknown merchant: {transaction.merchant!r}")
        # bisect_left counts the minimums that are strictly below the amount.
        matched = bisect_left(minimums, transaction.amount)
        scores[transaction.merchant] *= products[matched]
    return _format(scores)


def score_in_arrival_order(
    transactions: list[str], rules: list[str], merchants: list[str]
) -> list[str]:
    """Return the rows "merchant_id,score" when each transaction acts at once.

    A transaction applies its factor, then its addition, then its penalty.
    """
    scores = _parse_merchants(merchants)
    by_customer: dict[tuple[str, str], int] = defaultdict(int)
    by_hour: dict[tuple[str, str, int], int] = defaultdict(int)
    for transaction, rule in _parse_pairs(transactions, rules, scores):
        merchant, amount, customer, hour = transaction
        by_customer[merchant, customer] += 1
        by_hour[merchant, customer, hour] += 1
        score = scores[merchant]
        if amount > rule.min_amount:
            score *= rule.factor
        if by_customer[merchant, customer] >= REPEAT_COUNT:
            score += rule.addition
        if by_hour[merchant, customer, hour] >= REPEAT_COUNT:
            score += penalty_direction(hour) * rule.penalty
        scores[merchant] = score
    return _format(scores)


class RunningFraudScores:
    """Accept transactions one at a time and report the Part 3 scores so far."""

    def __init__(self, merchants: list[str]) -> None:
        """Start every merchant at its base score."""
        # score = product + extra, because all factors apply before the rest.
        self._product = _parse_merchants(merchants)
        self._extra = {merchant: 0 for merchant in self._product}
        self._by_customer: dict[tuple[str, str], int] = defaultdict(int)
        self._waiting: dict[tuple[str, str], int] = defaultdict(int)
        self._by_hour: dict[tuple[str, str, int], int] = defaultdict(int)

    def record(self, transaction: str, rule: str) -> None:
        """Add one transaction and its rule. A rejected row changes nothing."""
        # Parse and check everything before the first change.
        merchant, amount, customer, hour = _parse_transaction(transaction)
        parsed_rule = _parse_rule(rule)
        if merchant not in self._product:
            raise ValueError(f"unknown merchant: {merchant!r}")

        if amount > parsed_rule.min_amount:
            self._product[merchant] *= parsed_rule.factor

        pair = (merchant, customer)
        self._by_customer[pair] += 1
        self._waiting[pair] += parsed_rule.addition
        if self._by_customer[pair] >= REPEAT_COUNT:
            # The third transaction releases the first two additions as well.
            self._extra[merchant] += self._waiting.pop(pair)

        group = (merchant, customer, hour)
        self._by_hour[group] += 1
        if self._by_hour[group] >= REPEAT_COUNT:
            self._extra[merchant] += penalty_direction(hour) * parsed_rule.penalty

    def score(self, merchant_id: str) -> int:
        """Return the current score. Raise ValueError for an unknown merchant."""
        if merchant_id not in self._product:
            raise ValueError(f"unknown merchant: {merchant_id!r}")
        return self._product[merchant_id] + self._extra[merchant_id]

    def report(self) -> list[str]:
        """Return the rows "merchant_id,score", sorted by merchant id."""
        return _format({name: self.score(name) for name in self._product})


# ------------------------------------------------------------ follow-up 1

def riskiest_merchants(report: list[str], k: int) -> list[str]:
    """Return the k rows with the highest scores, highest first.

    Equal scores are ordered by merchant id. Raise ValueError for a negative k.
    """
    if k < 0:
        raise ValueError("k must not be negative")
    entries = []
    for row in report:
        merchant, text = _cells(row, 2)
        value = -_whole(text[1:]) if text.startswith("-") else _whole(text)
        entries.append((-value, _name(merchant)))
    return [f"{merchant},{-negated}" for negated, merchant in heapq.nsmallest(k, entries)]
