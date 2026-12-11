from __future__ import annotations

import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import streamlit as st

from bfs_agent.agent import (
    BankingAgentSession,
    create_gemini_model,
    interrupt_payload,
    last_ai_text,
)
from bfs_agent.banking import Bank, format_money
from bfs_agent.config import configure_langsmith, load_settings

EXAMPLE_PROMPTS = [
    "What are my balances?",
    "Show my last 5 transactions.",
    "Find grocery transactions over ₹4,000 from last month.",
    "Search debits between ₹1,000 and ₹5,000 from the last 30 days.",
    "Transfer ₹10,000 from checking to savings.",
]


def streamlit_secrets() -> dict[str, str]:
    try:
        return {
            key: value
            for key, value in st.secrets.items()
            if isinstance(value, str)
        }
    except Exception:
        return {}


def reset_demo() -> None:
    settings = st.session_state["settings"]
    bank = Bank()
    st.session_state["bank"] = bank
    st.session_state["messages"] = []
    st.session_state["message_count"] = 0
    st.session_state["pending_transfer"] = None
    st.session_state["agent_session"] = None
    if settings.google_api_key:
        try:
            model = create_gemini_model(settings.google_api_key, settings.gemini_model)
            st.session_state["agent_session"] = BankingAgentSession(model, bank)
        except Exception:
            st.session_state["agent_session"] = None


def append_message(role: str, content: str) -> None:
    st.session_state["messages"].append({"role": role, "content": content})


def render_balances() -> None:
    bank: Bank = st.session_state["bank"]
    balances = bank.balances()
    columns = st.columns(len(balances))
    for column, (account_id, balance) in zip(columns, balances.items()):
        column.metric(bank.accounts[account_id].name, format_money(balance))


def render_pending_transfer() -> None:
    quote = st.session_state.get("pending_transfer")
    if not quote:
        return
    session: BankingAgentSession | None = st.session_state["agent_session"]
    with st.container(border=True):
        st.subheader("Confirm transfer")
        st.write(
            f"Send **{format_money(Decimal(quote['amount']))}** "
            f"from **{quote['source_name']}** to **{quote['destination_name']}**?"
        )
        confirm, cancel = st.columns(2)
        if confirm.button("Confirm transfer", type="primary", use_container_width=True):
            resolve_transfer(session, approved=True)
        if cancel.button("Cancel transfer", use_container_width=True):
            resolve_transfer(session, approved=False)


def resolve_transfer(session: BankingAgentSession | None, approved: bool) -> None:
    if session is None:
        append_message("assistant", "The demo agent is not available right now.")
        st.session_state["pending_transfer"] = None
        st.rerun()
        return
    try:
        output = session.resolve_transfer(approved)
        append_message(
            "assistant",
            last_ai_text(output) or "Transfer decision recorded.",
        )
    except Exception:
        append_message(
            "assistant",
            "I couldn't finish that transfer decision. No money moved; "
            "please try again.",
        )
    finally:
        st.session_state["pending_transfer"] = None
    st.rerun()


def process_prompt(text: str) -> None:
    settings = st.session_state["settings"]
    session: BankingAgentSession | None = st.session_state["agent_session"]
    text = text.strip()
    if not text:
        return

    if st.session_state["pending_transfer"] is not None:
        append_message(
            "assistant",
            "Please confirm or cancel the pending transfer before asking "
            "something else.",
        )
        return
    if st.session_state["message_count"] >= settings.max_messages:
        append_message(
            "assistant",
            "This demo's message limit is reached for this session. Use Reset demo "
            "to start a fresh session.",
        )
        return
    if session is None:
        append_message("user", text)
        append_message(
            "assistant",
            "Gemini is not configured yet. Add GOOGLE_API_KEY, then reset the demo.",
        )
        return

    append_message("user", text)
    st.session_state["message_count"] += 1
    try:
        output = session.send(text)
    except Exception:
        append_message(
            "assistant",
            "I couldn't reach Gemini just now. Check GOOGLE_API_KEY and GEMINI_MODEL, "
            "then try again.",
        )
        return

    payload = interrupt_payload(output)
    if payload and payload.get("type") == "transfer_confirmation":
        st.session_state["pending_transfer"] = payload["transfer"]
        append_message(
            "assistant",
            "I prepared the transfer. Please review the confirmation card before "
            "anything moves.",
        )
        return

    append_message(
        "assistant",
        last_ai_text(output) or "I don't have a banking answer for that yet.",
    )


def main() -> None:
    st.set_page_config(page_title="BFS Banking Assistant", page_icon="🏦", layout="wide")
    settings = load_settings(streamlit_secrets())
    st.session_state["settings"] = settings
    configure_langsmith(settings)

    if "bank" not in st.session_state:
        reset_demo()

    st.title("BFS Banking Assistant")
    st.caption("Mock banking data only — no real accounts, money, or customer data.")
    render_balances()

    if not settings.google_api_key:
        st.warning(
            "Gemini is not configured. Set GOOGLE_API_KEY in .env locally or in "
            "Streamlit secrets, then reset the demo."
        )

    with st.expander("Try an example"):
        columns = st.columns(2)
        for index, prompt in enumerate(EXAMPLE_PROMPTS):
            if columns[index % 2].button(prompt, use_container_width=True):
                st.session_state["queued_prompt"] = prompt

    if st.button("Reset demo", type="secondary"):
        reset_demo()
        st.rerun()

    for message in st.session_state["messages"]:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    render_pending_transfer()

    queued_prompt = st.session_state.pop("queued_prompt", None)
    chat_disabled = (
        not settings.google_api_key
        or st.session_state["pending_transfer"] is not None
        or st.session_state["message_count"] >= settings.max_messages
    )
    prompt = st.chat_input(
        "Ask about balances, transactions, or a demo transfer",
        disabled=chat_disabled,
    )
    selected_prompt = queued_prompt or prompt
    if selected_prompt:
        process_prompt(selected_prompt)
        st.rerun()


if __name__ == "__main__":
    main()
