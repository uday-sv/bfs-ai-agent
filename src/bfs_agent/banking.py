from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Literal

CENT = Decimal("0.01")
CURRENCY_CODE = "INR"
CURRENCY_SYMBOL = "₹"
CUSTOMER_NAME = "Uday"
MAX_TRANSFER_AMOUNT = Decimal("200000.00")
Direction = Literal["debit", "credit"]
DestinationType = Literal["account", "payee"]


class BankingError(ValueError):
    """A user-readable banking validation error."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True)
class Account:
    id: str
    name: str


@dataclass(frozen=True)
class Payee:
    id: str
    name: str
    category: str


@dataclass(frozen=True)
class Transaction:
    id: str
    account_id: str
    occurred_on: date
    description: str
    amount: Decimal
    direction: Direction
    sort_index: int

    @property
    def signed_amount(self) -> Decimal:
        return self.amount if self.direction == "credit" else -self.amount


@dataclass(frozen=True)
class TransferQuote:
    source_id: str
    source_name: str
    destination_id: str
    destination_name: str
    destination_type: DestinationType
    amount: Decimal

    def to_dict(self) -> dict[str, str]:
        return {
            "source_id": self.source_id,
            "source_name": self.source_name,
            "destination_id": self.destination_id,
            "destination_name": self.destination_name,
            "destination_type": self.destination_type,
            "amount": str(self.amount),
            "currency": CURRENCY_CODE,
        }

    @classmethod
    def from_dict(cls, value: dict[str, str]) -> "TransferQuote":
        return cls(
            source_id=value["source_id"],
            source_name=value["source_name"],
            destination_id=value["destination_id"],
            destination_name=value["destination_name"],
            destination_type=value["destination_type"],  # type: ignore[arg-type]
            amount=parse_money(value["amount"]),
        )


def _indian_grouping(amount: Decimal) -> str:
    integer, fraction = f"{abs(amount):.2f}".split(".")
    if len(integer) <= 3:
        grouped = integer
    else:
        last_three = integer[-3:]
        remaining = integer[:-3]
        groups = []
        while remaining:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]
        grouped = ",".join(groups + [last_three])
    return f"{grouped}.{fraction}"


def format_money(amount: Decimal) -> str:
    sign = "-" if amount < 0 else ""
    return f"{sign}{CURRENCY_SYMBOL}{_indian_grouping(amount)}"


def parse_money(
    value: object,
    *,
    field: str = "amount",
    allow_zero: bool = False,
) -> Decimal:
    if value is None:
        raise BankingError("missing_amount", "How much money should be used?")
    if isinstance(value, bool):
        raise BankingError("invalid_amount", "Please enter a valid rupee amount.")
    if isinstance(value, Decimal):
        amount = value
    elif isinstance(value, int):
        amount = Decimal(value)
    elif isinstance(value, float):
        amount = Decimal(str(value))
    elif isinstance(value, str):
        cleaned = re.sub(
            rf"\b{CURRENCY_CODE}\b",
            "",
            value.strip(),
            flags=re.IGNORECASE,
        )
        cleaned = cleaned.replace(CURRENCY_SYMBOL, "").replace(",", "").strip()
        if not cleaned:
            raise BankingError("missing_amount", "How much money should be used?")
        try:
            amount = Decimal(cleaned)
        except InvalidOperation as exc:
            raise BankingError(
                "invalid_amount",
                "Please enter a valid rupee amount.",
            ) from exc
    else:
        raise BankingError("invalid_amount", "Please enter a valid rupee amount.")

    if not amount.is_finite():
        raise BankingError("invalid_amount", "Please enter a finite rupee amount.")
    amount = amount.quantize(CENT, rounding=ROUND_HALF_UP)
    if allow_zero:
        if amount < 0:
            raise BankingError("invalid_amount", f"The {field} cannot be negative.")
    elif amount <= 0:
        raise BankingError("invalid_amount", f"The {field} must be greater than zero.")
    return amount


def parse_iso_date(value: date | str | None, *, field: str) -> date | None:
    if value is None or value == "":
        return None
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise BankingError("invalid_date", f"Use YYYY-MM-DD for the {field}.") from exc


def resolve_date_range(
    expression: str | None,
    today: date,
) -> tuple[date | None, date | None]:
    if not expression:
        return None, None
    text = re.sub(r"\s+", " ", expression.strip().lower().rstrip("?."))
    if text == "today":
        return today, today
    if text == "yesterday":
        day = today - timedelta(days=1)
        return day, day
    if text == "this week":
        return today - timedelta(days=today.weekday()), today
    if text == "last week":
        end = today - timedelta(days=today.weekday() + 1)
        return end - timedelta(days=6), end
    if text == "this month":
        return today.replace(day=1), today
    if text == "last month":
        first_this_month = today.replace(day=1)
        end = first_this_month - timedelta(days=1)
        return end.replace(day=1), end
    match = re.fullmatch(r"(?:last|past) (\d+) days", text)
    if match:
        days = int(match.group(1))
        if days <= 0:
            raise BankingError("invalid_date", "Use a positive number of days.")
        return today - timedelta(days=days - 1), today
    raise BankingError(
        "invalid_date",
        "I can use today, yesterday, this week, last week, this month, "
        "last month, or a phrase like 'last 30 days'.",
    )


class Bank:
    """Deterministic in-memory demo bank. All values are mock data."""

    def __init__(self, today: date | None = None) -> None:
        self.today = today or date.today()
        self.accounts = {
            "checking": Account("checking", "Everyday Checking"),
            "savings": Account("savings", "High-Yield Savings"),
        }
        self.payees = {
            "aarav": Payee("aarav", "Aarav Sharma", "Person"),
            "maharashtra-power": Payee(
                "maharashtra-power",
                "Maharashtra Power",
                "Utility",
            ),
            "lakeview": Payee("lakeview", "Lakeview Apartments", "Landlord"),
        }
        self._transactions = self._seed_transactions()

    def balances(self) -> dict[str, Decimal]:
        balances = {account_id: Decimal("0.00") for account_id in self.accounts}
        for transaction in self._transactions:
            balances[transaction.account_id] += transaction.signed_amount
        return balances

    def transactions(self) -> list[Transaction]:
        return sorted(
            self._transactions,
            key=lambda item: (item.occurred_on, item.sort_index),
            reverse=True,
        )

    def recent_transactions(
        self,
        limit: int = 8,
        account_id: str | None = None,
    ) -> list[Transaction]:
        if limit <= 0:
            return []
        account = self._resolve_optional_account(account_id)
        rows = [
            item
            for item in self.transactions()
            if account is None or item.account_id == account.id
        ]
        return rows[:limit]

    def search_transactions(
        self,
        *,
        keyword: str | None = None,
        min_amount: object = None,
        max_amount: object = None,
        start_date: date | str | None = None,
        end_date: date | str | None = None,
        direction: str | None = None,
        date_range: str | None = None,
        account_id: str | None = None,
    ) -> list[Transaction]:
        minimum = (
            parse_money(min_amount, field="minimum amount", allow_zero=True)
            if min_amount is not None
            else None
        )
        maximum = (
            parse_money(max_amount, field="maximum amount", allow_zero=True)
            if max_amount is not None
            else None
        )
        if minimum is not None and maximum is not None and minimum > maximum:
            raise BankingError(
                "invalid_amount_range",
                "The minimum amount cannot exceed the maximum.",
            )

        start = parse_iso_date(start_date, field="start date")
        end = parse_iso_date(end_date, field="end date")
        if date_range is not None and not isinstance(date_range, str):
            raise BankingError("invalid_date", "Use a supported date range phrase.")
        range_start, range_end = resolve_date_range(date_range, self.today)
        start = start or range_start
        end = end or range_end
        if start is not None and end is not None and start > end:
            raise BankingError(
                "invalid_date_range",
                "The start date cannot be after the end date.",
            )

        if direction is not None and not isinstance(direction, str):
            raise BankingError(
                "invalid_direction",
                "Direction must be debit or credit.",
            )
        normalized_direction = direction.strip().lower() if direction else None
        if normalized_direction not in {None, "debit", "credit"}:
            raise BankingError(
                "invalid_direction",
                "Direction must be debit or credit.",
            )

        account = self._resolve_optional_account(account_id)
        if keyword is not None and not isinstance(keyword, str):
            raise BankingError(
                "invalid_keyword",
                "Use text for the transaction keyword.",
            )
        needle = keyword.strip().lower() if keyword else None
        results = []
        for transaction in self.transactions():
            if account is not None and transaction.account_id != account.id:
                continue
            if (
                normalized_direction is not None
                and transaction.direction != normalized_direction
            ):
                continue
            if minimum is not None and transaction.amount < minimum:
                continue
            if maximum is not None and transaction.amount > maximum:
                continue
            if start is not None and transaction.occurred_on < start:
                continue
            if end is not None and transaction.occurred_on > end:
                continue
            haystack = " ".join(
                [
                    transaction.description,
                    self.accounts[transaction.account_id].name,
                    transaction.occurred_on.isoformat(),
                ]
            ).lower()
            if needle is not None and needle not in haystack:
                continue
            results.append(transaction)
        return results

    def prepare_transfer(
        self,
        source: str | None,
        destination: str | None,
        amount: object,
    ) -> TransferQuote:
        if not isinstance(source, str) or not source.strip():
            raise BankingError(
                "missing_source",
                "Which account should the money come from?",
            )
        if not isinstance(destination, str) or not destination.strip():
            raise BankingError(
                "missing_destination",
                "Where should the money go?",
            )

        source_account = self._resolve_account(source)
        destination_id, destination_name, destination_type = self._resolve_destination(
            destination
        )
        transfer_amount = parse_money(amount)
        if transfer_amount > MAX_TRANSFER_AMOUNT:
            raise BankingError(
                "over_limit",
                f"Transfers are limited to {format_money(MAX_TRANSFER_AMOUNT)} each.",
            )
        if destination_type == "account" and destination_id == source_account.id:
            raise BankingError(
                "same_account",
                "Choose a different destination account.",
            )
        if self.balances()[source_account.id] < transfer_amount:
            raise BankingError(
                "insufficient_funds",
                f"{source_account.name} does not have enough available funds.",
            )
        return TransferQuote(
            source_id=source_account.id,
            source_name=source_account.name,
            destination_id=destination_id,
            destination_name=destination_name,
            destination_type=destination_type,
            amount=transfer_amount,
        )

    def execute_transfer(self, quote: TransferQuote) -> list[Transaction]:
        fresh_quote = self.prepare_transfer(
            quote.source_id,
            quote.destination_id,
            quote.amount,
        )
        next_index = max(
            (item.sort_index for item in self._transactions),
            default=0,
        ) + 1
        created = [
            Transaction(
                id=f"txn-{next_index:03d}",
                account_id=fresh_quote.source_id,
                occurred_on=self.today,
                description=f"Transfer to {fresh_quote.destination_name}",
                amount=fresh_quote.amount,
                direction="debit",
                sort_index=next_index,
            )
        ]
        if fresh_quote.destination_type == "account":
            created.append(
                Transaction(
                    id=f"txn-{next_index + 1:03d}",
                    account_id=fresh_quote.destination_id,
                    occurred_on=self.today,
                    description=f"Transfer from {fresh_quote.source_name}",
                    amount=fresh_quote.amount,
                    direction="credit",
                    sort_index=next_index + 1,
                )
            )
        self._transactions.extend(created)
        return created

    def account_label(self, account_id: str) -> str:
        return self.accounts[account_id].name

    def _resolve_optional_account(self, value: str | None) -> Account | None:
        if value is None:
            return None
        if not isinstance(value, str) or not value.strip():
            return None
        return self._resolve_account(value)

    def _resolve_account(self, value: str) -> Account:
        normalized = self._normalize(value)
        aliases = {
            "checking": "checking",
            "everydaychecking": "checking",
            "everyday checking": "checking",
            "savings": "savings",
            "highyieldsavings": "savings",
            "high-yieldsavings": "savings",
            "high yield savings": "savings",
        }
        account_id = aliases.get(normalized) or aliases.get(normalized.replace(" ", ""))
        if account_id is None:
            for candidate in self.accounts.values():
                if normalized in {candidate.id, self._normalize(candidate.name)}:
                    account_id = candidate.id
                    break
        if account_id is None:
            raise BankingError("invalid_account", "Choose checking or savings.")
        return self.accounts[account_id]

    def _resolve_destination(self, value: str) -> tuple[str, str, DestinationType]:
        try:
            account = self._resolve_account(value)
            return account.id, account.name, "account"
        except BankingError:
            pass

        normalized = self._normalize(value)
        for payee in self.payees.values():
            names = {payee.id, self._normalize(payee.name)}
            if normalized in names:
                return payee.id, payee.name, "payee"
        raise BankingError(
            "invalid_destination",
            "Choose checking, savings, or one of the saved payees.",
        )

    @staticmethod
    def _normalize(value: str) -> str:
        return re.sub(r"[^a-z0-9]+", " ", value.strip().lower()).strip()

    def _seed_transactions(self) -> list[Transaction]:
        rows: list[Transaction] = []

        def add(
            account_id: str,
            days_ago: int,
            description: str,
            amount: str,
            direction: Direction,
        ) -> None:
            sort_index = len(rows) + 1
            rows.append(
                Transaction(
                    id=f"seed-{sort_index:03d}",
                    account_id=account_id,
                    occurred_on=self.today - timedelta(days=days_ago),
                    description=description,
                    amount=Decimal(amount),
                    direction=direction,
                    sort_index=sort_index,
                )
            )

        add("checking", 68, "Opening balance", "50000.00", "credit")
        add("checking", 67, "Payroll deposit - TechNova India", "115000.00", "credit")
        add("checking", 65, "Rent payment - Lakeview Apartments", "35000.00", "debit")
        add("checking", 64, "UPI - Fresh Mart groceries", "4850.75", "debit")
        add("checking", 60, "Transfer to High-Yield Savings", "75000.00", "debit")
        add("checking", 45, "Maharashtra Power bill", "3240.50", "debit")
        add("checking", 42, "UPI - Chaayos Coffee", "420.00", "debit")
        add("checking", 38, "UPI - Noodle House", "1850.00", "debit")
        add("checking", 35, "Payroll deposit - TechNova India", "115000.00", "credit")
        add("checking", 30, "UPI - Fresh Mart groceries", "3965.25", "debit")
        add("checking", 28, "Bharat Broadband", "1499.00", "debit")
        add("checking", 25, "UPI - Metro Fuel", "2350.00", "debit")
        add("checking", 22, "UPI - Chaayos Coffee", "380.00", "debit")
        add("checking", 20, "Transfer to High-Yield Savings", "25000.00", "debit")
        add("checking", 15, "ATM withdrawal", "10000.00", "debit")
        add("checking", 12, "UPI - Fresh Mart groceries", "2840.60", "debit")
        add("checking", 10, "Maharashtra Power bill", "2960.40", "debit")
        add("checking", 8, "UPI - Spicy Route dinner", "1650.00", "debit")
        add("checking", 6, "UPI - Chaayos Coffee", "365.00", "debit")
        add("checking", 4, "Ironhouse Fitness membership", "1500.00", "debit")

        add("savings", 80, "Initial savings deposit", "400000.00", "credit")
        add("savings", 60, "Transfer from Everyday Checking", "75000.00", "credit")
        add("savings", 45, "Interest payment", "10250.50", "credit")
        add("savings", 20, "Transfer from Everyday Checking", "25000.00", "credit")
        add("savings", 5, "Emergency fund withdrawal", "25000.00", "debit")
        return rows


def transaction_to_dict(bank: Bank, transaction: Transaction) -> dict[str, str]:
    signed = transaction.signed_amount
    return {
        "id": transaction.id,
        "date": transaction.occurred_on.isoformat(),
        "account": bank.account_label(transaction.account_id),
        "description": transaction.description,
        "direction": transaction.direction,
        "amount": format_money(transaction.amount),
        "signed_amount": format_money(signed),
        "currency": CURRENCY_CODE,
    }
