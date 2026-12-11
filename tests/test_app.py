from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).parents[1] / "app.py"


@pytest.mark.filterwarnings("ignore::UserWarning")
def test_missing_key_shows_friendly_message(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setattr("bfs_agent.config.load_dotenv", lambda *args, **kwargs: False)
    app = AppTest.from_file(str(APP_PATH), default_timeout=20)
    app.run()
    assert len(app.exception) == 0
    rendered = "\n".join(item.value for item in app.markdown)
    assert "Everyday Checking" in rendered
    assert "₹1,07,128.50" in rendered
    assert "Hi Uday" in rendered
    assert app.chat_input[0].disabled
    assert "Gemini is not configured" in app.warning[0].value
