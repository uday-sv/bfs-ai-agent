from __future__ import annotations

import streamlit as st

ThemeName = str

THEMES: dict[str, dict[str, str]] = {
    "light": {
        "bg": "#f4f7fb",
        "surface": "#ffffff",
        "surface_soft": "#eef4f8",
        "text": "#182230",
        "muted": "#667085",
        "border": "#dbe4ec",
        "accent": "#0f766e",
        "accent_soft": "#d9f2ef",
        "accent_contrast": "#ffffff",
        "input": "#ffffff",
        "assistant_bubble": "#ffffff",
        "user_gradient": "linear-gradient(135deg, #0f766e 0%, #14a094 100%)",
        "shadow": "0 18px 45px rgba(15, 35, 55, 0.08)",
        "chat_shadow": "0 8px 24px rgba(15, 35, 55, 0.06)",
        "alert_bg": "#fff8eb",
        "alert_border": "#f2c94c",
    },
    "dark": {
        "bg": "#0d1524",
        "surface": "#141e30",
        "surface_soft": "#1a2740",
        "text": "#eef4fb",
        "muted": "#a5b4cb",
        "border": "#2a3954",
        "accent": "#5eead4",
        "accent_soft": "rgba(94, 234, 212, 0.14)",
        "accent_contrast": "#06201d",
        "input": "#111a2b",
        "assistant_bubble": "#162033",
        "user_gradient": "linear-gradient(135deg, #2dd4bf 0%, #5eead4 100%)",
        "shadow": "0 18px 45px rgba(0, 0, 0, 0.32)",
        "chat_shadow": "0 10px 26px rgba(0, 0, 0, 0.24)",
        "alert_bg": "#2a2416",
        "alert_border": "#8a6d1d",
    },
}


def theme_names() -> tuple[str, ...]:
    return tuple(THEMES)


def theme_css(theme: ThemeName) -> str:
    palette = THEMES.get(theme, THEMES["light"])
    return f"""
<style>
:root {{
    --bfs-bg: {palette["bg"]};
    --bfs-surface: {palette["surface"]};
    --bfs-surface-soft: {palette["surface_soft"]};
    --bfs-text: {palette["text"]};
    --bfs-muted: {palette["muted"]};
    --bfs-border: {palette["border"]};
    --bfs-accent: {palette["accent"]};
    --bfs-accent-soft: {palette["accent_soft"]};
    --bfs-accent-contrast: {palette["accent_contrast"]};
    --bfs-input: {palette["input"]};
    --bfs-assistant-bubble: {palette["assistant_bubble"]};
    --bfs-user-gradient: {palette["user_gradient"]};
    --bfs-shadow: {palette["shadow"]};
    --bfs-chat-shadow: {palette["chat_shadow"]};
    --bfs-alert-bg: {palette["alert_bg"]};
    --bfs-alert-border: {palette["alert_border"]};
}}

html, body, .stApp,
[data-testid="stAppViewContainer"],
[data-testid="stHeader"] {{
    background: var(--bfs-bg) !important;
    color: var(--bfs-text) !important;
}}

body, .stApp, p, label, input, textarea,
[data-testid="stMarkdownContainer"] {{
    color: var(--bfs-text);
    font-family: Inter, ui-sans-serif, -apple-system, BlinkMacSystemFont,
        "Segoe UI", sans-serif;
}}

.block-container {{
    max-width: 1120px;
    padding: 2rem 1.25rem 8rem;
}}

#MainMenu, footer,
[data-testid="stToolbar"],
[data-testid="stDecoration"] {{
    visibility: hidden;
}}

header[data-testid="stHeader"] {{
    background: transparent;
}}

h1, h2, h3 {{
    color: var(--bfs-text);
    letter-spacing: -0.03em;
}}

.app-eyebrow, .sidebar-eyebrow, .card-kicker {{
    color: var(--bfs-accent);
    display: block;
    font-size: 0.74rem;
    font-weight: 800;
    letter-spacing: 0.11em;
    line-height: 1.2;
    margin-bottom: 0.35rem;
    text-transform: uppercase;
}}

.app-header h1 {{
    font-size: clamp(2rem, 5vw, 3.6rem);
    line-height: 1;
    margin: 0;
}}

.app-header p {{
    color: var(--bfs-muted);
    font-size: 1.02rem;
    margin: 0.65rem 0 0;
}}

.app-header .personal-greeting {{
    color: var(--bfs-text);
    font-weight: 700;
}}

.theme-spacer {{
    height: 0.4rem;
}}

[data-testid="stHorizontalBlock"]:has(.st-key-theme-toggle) {{
    align-items: flex-start;
    flex-wrap: nowrap !important;
}}

[data-testid="stHorizontalBlock"]:has(.st-key-theme-toggle)
    > [data-testid="stColumn"]:first-child {{
    flex: 1 1 auto;
    min-width: 0;
}}

[data-testid="stHorizontalBlock"]:has(.st-key-theme-toggle)
    > [data-testid="stColumn"]:has(.st-key-theme-toggle) {{
    flex: 0 0 4.5rem !important;
    min-width: 4.5rem !important;
    width: 4.5rem !important;
}}

[data-testid="stSidebar"] {{
    background: var(--bfs-surface) !important;
    border-right: 1px solid var(--bfs-border);
}}

[data-testid="stSidebar"] .block-container,
[data-testid="stSidebarContent"] {{
    padding-top: 2rem;
}}

.sidebar-brand {{
    align-items: baseline;
    display: flex;
    gap: 0.55rem;
    margin-bottom: 1.75rem;
}}

.sidebar-brand strong {{
    color: var(--bfs-text);
    font-size: 1.35rem;
    letter-spacing: -0.04em;
}}

.sidebar-brand span {{
    color: var(--bfs-muted);
    font-size: 0.82rem;
}}

.account-card {{
    background: linear-gradient(180deg, var(--bfs-surface), var(--bfs-surface-soft));
    border: 1px solid var(--bfs-border);
    border-radius: 20px;
    box-shadow: var(--bfs-chat-shadow);
    margin-bottom: 0.9rem;
    padding: 1rem;
}}

.account-card .account-topline {{
    align-items: center;
    color: var(--bfs-muted);
    display: flex;
    font-size: 0.82rem;
    justify-content: space-between;
    margin-bottom: 0.55rem;
}}

.account-card .account-name {{
    color: var(--bfs-text);
    font-weight: 750;
}}

.account-card .account-mask {{
    font-variant-numeric: tabular-nums;
}}

.account-card .account-balance {{
    color: var(--bfs-text);
    font-size: 1.55rem;
    font-weight: 800;
    letter-spacing: -0.03em;
}}

.account-card .account-code {{
    color: var(--bfs-muted);
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    margin-top: 0.25rem;
}}

.sidebar-note, .demo-footer {{
    color: var(--bfs-muted);
    font-size: 0.78rem;
    line-height: 1.45;
}}

.empty-state {{
    background:
        radial-gradient(circle at top right, var(--bfs-accent-soft), transparent 36%),
        var(--bfs-surface);
    border: 1px solid var(--bfs-border);
    border-radius: 28px;
    box-shadow: var(--bfs-shadow);
    margin: 1.4rem 0 1.25rem;
    padding: clamp(1.25rem, 4vw, 2.25rem);
}}

.empty-state h2 {{
    font-size: clamp(1.55rem, 4vw, 2.35rem);
    margin: 0;
}}

.empty-state p:not(.card-kicker) {{
    color: var(--bfs-muted);
    max-width: 620px;
}}

.stChatMessage {{
    background: transparent !important;
    border: 0 !important;
    margin: 0.55rem 0;
    padding: 0 !important;
}}

[data-testid="stChatMessageContent"] {{
    border-radius: 20px;
    box-shadow: var(--bfs-chat-shadow);
    max-width: 82%;
    padding: 0.8rem 1rem;
}}

.stChatMessage:has([data-testid="stChatMessageAvatarAssistant"])
    [data-testid="stChatMessageContent"] {{
    background: var(--bfs-assistant-bubble);
    border: 1px solid var(--bfs-border);
    border-bottom-left-radius: 7px;
}}

.stChatMessage:has([data-testid="stChatMessageAvatarUser"]) {{
    flex-direction: row-reverse;
}}

.stChatMessage:has([data-testid="stChatMessageAvatarUser"])
    [data-testid="stChatMessageContent"] {{
    background: var(--bfs-user-gradient);
    border: 1px solid transparent;
    border-bottom-right-radius: 7px;
    color: var(--bfs-accent-contrast);
    margin-left: auto;
}}

.stChatMessage:has([data-testid="stChatMessageAvatarUser"])
    [data-testid="stChatMessageContent"] * {{
    color: var(--bfs-accent-contrast) !important;
}}

.transfer-card {{
    background: var(--bfs-surface);
    border-radius: 22px;
    padding: 0.2rem 0.25rem 1rem;
}}

.transfer-card h3 {{
    font-size: 1.35rem;
    margin: 0;
}}

.transfer-amount {{
    color: var(--bfs-accent);
    font-size: clamp(2rem, 7vw, 3.2rem);
    font-variant-numeric: tabular-nums;
    font-weight: 850;
    letter-spacing: -0.045em;
    margin: 0.7rem 0;
}}

.transfer-route {{
    align-items: center;
    color: var(--bfs-text);
    display: flex;
    flex-wrap: wrap;
    gap: 0.6rem;
    font-weight: 750;
}}

.transfer-route .route-arrow {{
    color: var(--bfs-accent);
}}

.transfer-card p:not(.card-kicker) {{
    color: var(--bfs-muted);
    margin-top: 0.8rem;
}}

div[data-testid="stButton"] button {{
    background: var(--bfs-surface);
    border: 1px solid var(--bfs-border);
    border-radius: 999px;
    color: var(--bfs-text);
    font-weight: 700;
    min-height: 2.55rem;
    transition: border-color 140ms ease, box-shadow 140ms ease,
        transform 140ms ease;
}}

div[data-testid="stButton"] button:not([kind="primary"]) {{
    background: var(--bfs-surface) !important;
    color: var(--bfs-text) !important;
}}

div[data-testid="stButton"] button:hover {{
    border-color: var(--bfs-accent);
    box-shadow: 0 8px 18px rgba(15, 118, 110, 0.14);
    color: var(--bfs-text);
    transform: translateY(-1px);
}}

div[data-testid="stButton"] button[kind="primary"],
div[data-testid="stButton"] button[kind="primary"]:hover {{
    background: var(--bfs-accent);
    border-color: var(--bfs-accent);
    color: var(--bfs-accent-contrast);
}}

div[data-testid="stButton"] button *,
div[data-testid="stButton"] button[kind="primary"] * {{
    color: inherit !important;
}}

[data-testid="stBottom"],
.stBottom,
[data-testid="stBottom"] > div,
[data-testid="stBottomBlockContainer"],
[data-testid="stBottom"] .stElementContainer,
[data-testid="stBottom"] .stVerticalBlock {{
    background: var(--bfs-bg) !important;
    border-color: var(--bfs-border) !important;
    box-shadow: none !important;
}}

[data-testid="stChatInput"] {{
    background: transparent;
}}

[data-testid="stChatInput"] > div {{
    background: var(--bfs-surface) !important;
    border: 1px solid var(--bfs-border);
    border-radius: 24px;
}}

[data-testid="stChatInput"] textarea,
[data-testid="stChatInput"] input,
[data-baseweb="input"] > div {{
    background: var(--bfs-input) !important;
    border: 1px solid var(--bfs-border) !important;
    border-radius: 999px !important;
    color: var(--bfs-text) !important;
}}

[data-testid="stChatInput"] textarea::placeholder {{
    color: var(--bfs-muted);
}}

[data-testid="stAlert"] {{
    background: var(--bfs-alert-bg);
    border: 1px solid var(--bfs-alert-border);
    border-radius: 16px;
}}

[data-testid="stAlert"] * {{
    color: var(--bfs-text) !important;
}}

[data-testid="stProgress"] > div > div {{
    background-color: var(--bfs-accent) !important;
}}

[data-testid="stProgress"] p,
[data-testid="stCaptionContainer"] {{
    color: var(--bfs-muted) !important;
}}

hr {{
    border-color: var(--bfs-border);
}}

@media (max-width: 720px) {{
    .block-container {{
        padding: 1rem 0.75rem 7rem;
    }}

    .app-header h1 {{
        font-size: 2rem;
    }}

    .app-header p {{
        font-size: 0.94rem;
    }}

    [data-testid="stChatMessageContent"] {{
        max-width: 94%;
    }}

    .empty-state {{
        border-radius: 22px;
        margin-top: 0.75rem;
        padding: 1.2rem;
    }}

    .transfer-amount {{
        font-size: 2rem;
    }}
}}
</style>
"""


def inject_styles(theme: ThemeName) -> None:
    st.markdown(theme_css(theme), unsafe_allow_html=True)
