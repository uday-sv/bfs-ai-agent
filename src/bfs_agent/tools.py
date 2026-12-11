from __future__ import annotations

import json
from typing import Annotated

from langchain_core.messages import ToolMessage
from langchain_core.tools import InjectedToolCallId, tool
from langgraph.types import Command

from .banking import (
    CURRENCY_CODE,
    Bank,
    BankingError,
    format_money,
    transaction_to_dict,
)


def create_banking_tools(bank: Bank) -> list:
    """Create tools bound to one visitor's in-memory bank."""

    @tool
    def get_account_balances() -> str:
        """Get the current mock balances for checking and savings."""
        rows = [
            {
                "account": account.name,
                "balance": format_money(bank.balances()[account.id]),
                "currency": CURRENCY_CODE,
            }
            for account in bank.accounts.values()
        ]
        return json.dumps(rows)

    @tool
    def get_recent_transactions(limit: int = 8, account: str | None = None) -> str:
        """Get recent mock transactions, optionally for checking or savings."""
        try:
            rows = [
                transaction_to_dict(bank, item)
                for item in bank.recent_transactions(limit=limit, account_id=account)
            ]
        except BankingError as exc:
            return exc.message
        return json.dumps(rows)

    @tool
    def search_transactions(
        keyword: str | None = None,
        min_amount: str | None = None,
        max_amount: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        direction: str | None = None,
        date_range: str | None = None,
        account: str | None = None,
    ) -> str:
        """Search transactions by keyword, amount, date, direction, and account.

        `date_range` accepts phrases such as today, yesterday, this week,
        last week, this month, last month, last 7 days, or last 30 days.
        """
        try:
            rows = [
                transaction_to_dict(bank, item)
                for item in bank.search_transactions(
                    keyword=keyword,
                    min_amount=min_amount,
                    max_amount=max_amount,
                    start_date=start_date,
                    end_date=end_date,
                    direction=direction,
                    date_range=date_range,
                    account_id=account,
                )
            ]
        except BankingError as exc:
            return exc.message
        if not rows:
            return "No matching transactions found."
        return json.dumps(rows)

    @tool
    def list_transfer_destinations() -> str:
        """List the user's own accounts and saved payees that can receive transfers."""
        destinations = [
            {"id": account.id, "name": account.name, "type": "account"}
            for account in bank.accounts.values()
        ]
        destinations.extend(
            {
                "id": payee.id,
                "name": payee.name,
                "type": "payee",
                "category": payee.category,
            }
            for payee in bank.payees.values()
        )
        return json.dumps(destinations)

    @tool
    def request_transfer(
        source: str | None = None,
        destination: str | None = None,
        amount: str | None = None,
        tool_call_id: Annotated[str, InjectedToolCallId] = "",
    ) -> Command | str:
        """Prepare a transfer for explicit user confirmation.

        This never moves money. It validates the request and stores a pending
        transfer quote that the human must approve in the interface.
        """
        try:
            quote = bank.prepare_transfer(source, destination, amount)
        except BankingError as exc:
            return exc.message
        payload = {
            "status": "awaiting_confirmation",
            "source": quote.source_name,
            "destination": quote.destination_name,
            "destination_type": quote.destination_type,
            "amount": format_money(quote.amount),
            "currency": CURRENCY_CODE,
        }
        return Command(
            update={
                "pending_transfer": quote.to_dict(),
                "messages": [
                    ToolMessage(
                        content=json.dumps(payload),
                        tool_call_id=tool_call_id,
                    )
                ],
            }
        )

    return [
        get_account_balances,
        get_recent_transactions,
        search_transactions,
        list_transfer_destinations,
        request_transfer,
    ]
