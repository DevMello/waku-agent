"""DETERMINISTIC EVAL — SOUL.md uses a portable text encoding."""

from pathlib import Path

import pytest

from waku.config import load_settings
from waku.ops.dashboard import memory_action
from waku.runtime.session import DEFAULT_SOUL, load_soul

PERSONA = "Always answer in Chinese 中文。 Keep it short — two sentences. \U0001f680"


@pytest.fixture
def require_explicit_text_encoding(monkeypatch):
    """Make implicit writes fail on every OS, as they can on Windows."""
    original_write_text = Path.write_text

    def reject_implicit_encoding(path, data, encoding=None, *args, **kwargs):
        if encoding is None:
            raise UnicodeEncodeError("gbk", "\U0001f680", 0, 1, "illegal multibyte sequence")
        return original_write_text(path, data, *args, encoding=encoding, **kwargs)

    monkeypatch.setattr(Path, "write_text", reject_implicit_encoding)


def test_dashboard_saved_soul_is_written_as_utf8(
    tmp_path, monkeypatch, require_explicit_text_encoding
):
    """The dashboard writes SOUL.md and the next agent turn reads it back, so the
    two have to agree on the encoding."""
    monkeypatch.setenv("WAKU_HOME", str(tmp_path / "home"))
    settings = load_settings()

    assert memory_action({"action": "save_soul", "content": PERSONA}) == {"ok": True}

    assert PERSONA in (tmp_path / "home" / "SOUL.md").read_bytes().decode("utf-8")
    assert load_soul(settings).strip() == PERSONA


def test_saving_the_default_persona_unedited_keeps_it_readable(
    tmp_path, monkeypatch, require_explicit_text_encoding
):
    """DEFAULT_SOUL carries em dashes, so a user who opens the SOUL editor and
    saves without typing anything is enough to trigger this."""
    monkeypatch.setenv("WAKU_HOME", str(tmp_path / "home"))
    settings = load_settings()
    assert not DEFAULT_SOUL.isascii()

    assert memory_action({"action": "save_soul", "content": DEFAULT_SOUL}) == {"ok": True}

    assert load_soul(settings) == DEFAULT_SOUL.strip() + "\n"
