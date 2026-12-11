from __future__ import annotations

import sys
from decimal import Decimal
from html import escape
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
from bfs_agent.banking import (
    CUSTOMER_NAME,
    CURRENCY_CODE,
    Bank,
    format_money,
)
from bfs_agent.config import configure_langsmith, load_settings
from bfs_agent.ui_theme import inject_styles, theme_names

ACCOUNT_MASKS = {
    "checking": "•••• 2048",
    "savings": "•••• 7312",
}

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


def current_theme() -> str:
    if "ui_theme" not in st.session_state:
        requested = st.query_params.get("theme")
        theme = requested if requested in theme_names() else "light"
        st.session_state["ui_theme"] = theme
    theme = st.session_state["ui_theme"]
    return theme if theme in theme_names() else "light"


def render_header(theme: str) -> None:
    title_column, toggle_column = st.columns([11, 1])
    with title_column:
        st.markdown(
            f"""
            <header class="app-header">
                <div class="app-eyebrow">Private mock banking</div>
                <h1>BFS Banking Assistant</h1>
                <p>
                    <span class="personal-greeting">Hi {escape(CUSTOMER_NAME)}</span>
                    — calm, clear help with demo balances, transactions, and
                    transfers.
                </p>
            </header>
            """,
            unsafe_allow_html=True,
        )
    with toggle_column:
        st.markdown('<div class="theme-spacer"></div>', unsafe_allow_html=True)
        next_theme = "light" if theme == "dark" else "dark"
        icon = "☀" if theme == "dark" else "☾"
        if st.button(
            icon,
            key="theme-toggle",
            use_container_width=True,
        ):
            st.session_state["ui_theme"] = next_theme
            st.rerun()


def render_sidebar() -> None:
    bank: Bank = st.session_state["bank"]
    settings = st.session_state["settings"]
    balances = bank.balances()

    with st.sidebar:
        st.markdown(
            """
            <div class="sidebar-brand">
                <strong>BFS</strong>
                <span>demo banking</span>
            </div>
            <div class="sidebar-eyebrow">Your accounts</div>
            """,
            unsafe_allow_html=True,
        )
        for account_id, balance in balances.items():
            account = bank.accounts[account_id]
            mask = ACCOUNT_MASKS.get(account_id, "•••• 0000")
            st.markdown(
                f"""
                <div class="account-card">
                    <div class="account-topline">
                        <span class="account-name">{escape(account.name)}</span>
                        <span class="account-mask">{escape(mask)}</span>
                    </div>
                    <div class="account-balance">{format_money(balance)}</div>
                    <div class="account-code">{CURRENCY_CODE} · Mock balance</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.caption("Every visitor receives an isolated demo bank and chat history.")
        st.divider()
        st.markdown(
            '<div class="sidebar-eyebrow">Session</div>',
            unsafe_allow_html=True,
        )
        used = st.session_state["message_count"]
        limit = settings.max_messages
        st.progress(min(used / limit, 1.0), text=f"{used} of {limit} messages used")
        if st.button("Reset demo", use_container_width=True):
            reset_demo()
            st.rerun()
        st.markdown(
            """
            <p class="sidebar-note">
                Transfers always pause for your Confirm or Cancel decision.
                Mock data only; no real money moves.
            </p>
            """,
            unsafe_allow_html=True,
        )


def render_empty_state() -> None:
    st.markdown(
        f"""
        <section class="empty-state">
            <p class="card-kicker">Welcome back, {escape(CUSTOMER_NAME)}</p>
            <h2>What would you like to check?</h2>
            <p>
                Ask about balances, recent activity, searches by amount or date,
                or prepare a safe demo transfer.
            </p>
        </section>
        """,
        unsafe_allow_html=True,
    )
    columns = st.columns(2)
    for index, prompt in enumerate(EXAMPLE_PROMPTS):
        if columns[index % 2].button(
            prompt,
            key=f"example-{index}",
            use_container_width=True,
        ):
            st.session_state["queued_prompt"] = prompt


def render_pending_transfer() -> None:
    quote = st.session_state.get("pending_transfer")
    if not quote:
        return
    session: BankingAgentSession | None = st.session_state["agent_session"]
    amount = format_money(Decimal(quote["amount"]))
    source = escape(quote["source_name"])
    destination = escape(quote["destination_name"])
    with st.container(border=True):
        st.markdown(
            f"""
            <div class="transfer-card">
                <p class="card-kicker">Review before moving</p>
                <h3>Confirm transfer</h3>
                <div class="transfer-amount">{amount}</div>
                <div class="transfer-route">
                    <span>{source}</span>
                    <span class="route-arrow">→</span>
                    <span>{destination}</span>
                </div>
                <p>
                    This is a mock transfer. Nothing moves until you choose
                    Confirm, and the bank checks the rules again first.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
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
        amount = format_money(Decimal(payload["transfer"]["amount"]))
        append_message(
            "assistant",
            f"I prepared a transfer of {amount}. Please review the confirmation "
            "card before anything moves.",
        )
        return

    append_message(
        "assistant",
        last_ai_text(output) or "I don't have a banking answer for that yet.",
    )


def main() -> None:
    st.set_page_config(
        page_title="BFS Banking Assistant",
        page_icon="₹",
        layout="wide",
        initial_sidebar_state="auto",
    )
    settings = load_settings(streamlit_secrets())
    st.session_state["settings"] = settings
    configure_langsmith(settings)

    if "bank" not in st.session_state:
        reset_demo()

    theme = current_theme()
    inject_styles(theme)
    render_header(theme)
    render_sidebar()

    if not settings.google_api_key:
        st.warning(
            "Gemini is not configured. Set GOOGLE_API_KEY in .env locally or in "
            "Streamlit secrets, then reset the demo."
        )

    if not st.session_state["messages"]:
        render_empty_state()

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

    st.markdown(
        '<p class="demo-footer">Mock banking demo · No real accounts or money.</p>',
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
