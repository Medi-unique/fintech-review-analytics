"""Unit tests for thematic analysis."""

from src.themes import assign_theme, preprocess_text


def test_preprocess_text_normalizes() -> None:
    assert preprocess_text("Slow Transfer!!!") == "slow transfer"


def test_assign_theme_transaction() -> None:
    assert assign_theme("Transfer is very slow and pending forever") == "Transaction Performance"


def test_assign_theme_account_access() -> None:
    assert assign_theme("Cannot login, OTP not received") == "Account Access"


def test_assign_theme_default() -> None:
    assert assign_theme("hello world") == "General Feedback"
