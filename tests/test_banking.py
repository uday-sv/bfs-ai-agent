from datetime import date
from decimal import Decimal

import pytest

from bfs_agent.banking import (
    Bank,
    BankingError,
    format_money,
    parse_money,
    resolve_date_range,
)

TODAY = date(2026, 12, 11)


def test_seed_balances_and_payees() -> None:
    bank = Bank(today=TODAY)
    assert bank.balances() == {
        "checking": Decimal("107128.50"),
        "savings": Decimal("485250.50"),
    }
    assert len(bank.payees) == 3
    assert len(bank.transactions()) == 25


def test_recent_transactions_are_newest_first() -> None:
    bank = Bank(today=TODAY)
    rows = bank.recent_transactions(limit=3)
    assert [row.occurred_on for row in rows] == [
        date(2026, 12, 7),
        date(2026, 12, 6),
        date(2026, 12, 5),
    ]
    assert rows[0].description == "Ironhouse Fitness membership"


def test_search_by_keyword_amount_direction_and_date_range() -> None:
    bank = Bank(today=TODAY)
    groceries = bank.search_transactions(keyword="groceries", direction="debit")
    assert len(groceries) == 3
    assert all("Fresh Mart" in row.description for row in groceries)

    filtered = bank.search_transactions(
        min_amount="1000.00",
        max_amount="5000.00",
        direction="debit",
        date_range="last 30 days",
    )
    assert filtered
    assert all(
        Decimal("1000.00") <= row.amount <= Decimal("5000.00") for row in filtered
    )
    assert all(row.direction == "debit" for row in filtered)
    assert all(date(2026, 11, 12) <= row.occurred_on <= TODAY for row in filtered)


def test_relative_date_resolution() -> None:
    assert resolve_date_range("today", TODAY) == (TODAY, TODAY)
    assert resolve_date_range("yesterday", TODAY) == (
        date(2026, 12, 10),
        date(2026, 12, 10),
    )
    assert resolve_date_range("last 7 days", TODAY) == (
        date(2026, 12, 5),
        TODAY,
    )
    assert resolve_date_range("last week", TODAY) == (
        date(2026, 11, 30),
        date(2026, 12, 6),
    )


def test_search_rejects_invalid_ranges_and_direction() -> None:
    bank = Bank(today=TODAY)
    with pytest.raises(BankingError, match="minimum amount"):
        bank.search_transactions(min_amount="100", max_amount="50")
    with pytest.raises(BankingError, match="start date"):
        bank.search_transactions(start_date="2026-12-10", end_date="2026-12-01")
    with pytest.raises(BankingError, match="debit or credit"):
        bank.search_transactions(direction="both")
    with pytest.raises(BankingError, match="last 30 days"):
        bank.search_transactions(date_range="whenever")


def test_parse_money_rejects_malformed_values_and_rounds_cents() -> None:
    assert parse_money(" ₹1,23,456.235 ") == Decimal("123456.24")
    assert parse_money("INR 2,00,000") == Decimal("200000.00")
    for value in ["not-money", "NaN", "Infinity", "-Infinity", True, object()]:
        with pytest.raises(BankingError):
            parse_money(value)
    for value in ["0", "-0.01"]:
        with pytest.raises(BankingError):
            parse_money(value)
    assert parse_money("0", allow_zero=True) == Decimal("0.00")


@pytest.mark.parametrize(
    ("source", "destination", "amount", "code"),
    [
        (None, "savings", "10", "missing_source"),
        ("checking", None, "10", "missing_destination"),
        ("checking", "savings", None, "missing_amount"),
        ("checking", "savings", "abc", "invalid_amount"),
        ("checking", "savings", "NaN", "invalid_amount"),
        ("checking", "savings", "Infinity", "invalid_amount"),
        ("checking", "savings", "0", "invalid_amount"),
        ("checking", "savings", "200000.01", "over_limit"),
        ("unknown", "savings", "10", "invalid_account"),
        ("checking", "unknown", "10", "invalid_destination"),
        ("checking", "checking", "10", "same_account"),
    ],
)
def test_transfer_validation_failures(
    source: str | None,
    destination: str | None,
    amount: str | None,
    code: str,
) -> None:
    bank = Bank(today=TODAY)
    with pytest.raises(BankingError) as exc_info:
        bank.prepare_transfer(source, destination, amount)
    assert exc_info.value.code == code


def test_insufficient_funds_is_rechecked_at_execution() -> None:
    bank = Bank(today=TODAY)
    first = bank.prepare_transfer("checking", "savings", "100000")
    stale = bank.prepare_transfer("checking", "savings", "20000")
    bank.execute_transfer(first)
    with pytest.raises(BankingError) as exc_info:
        bank.execute_transfer(stale)
    assert exc_info.value.code == "insufficient_funds"


def test_successful_transfer_between_accounts() -> None:
    bank = Bank(today=TODAY)
    quote = bank.prepare_transfer("checking", "savings", "2500.005")
    assert quote.amount == Decimal("2500.01")
    bank.execute_transfer(quote)
    assert bank.balances()["checking"] == Decimal("104628.49")
    assert bank.balances()["savings"] == Decimal("487750.51")


def test_successful_transfer_to_saved_payee() -> None:
    bank = Bank(today=TODAY)
    quote = bank.prepare_transfer("checking", "Aarav Sharma", "7500.00")
    created = bank.execute_transfer(quote)
    assert len(created) == 1
    assert bank.balances()["checking"] == Decimal("99628.50")
    assert bank.balances()["savings"] == Decimal("485250.50")
    assert created[0].description == "Transfer to Aarav Sharma"


def test_money_formatting() -> None:
    assert format_money(Decimal("1234.5")) == "₹1,234.50"
    assert format_money(Decimal("123456.78")) == "₹1,23,456.78"
    assert format_money(Decimal("-1234567.8")) == "-₹12,34,567.80"
