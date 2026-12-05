"""tests for SMTP email notifications."""

from __future__ import annotations

from unittest.mock import Mock, patch

from models.user import User
from notifiers.email_notifier import (
    EmailNotifier,
)


@patch(
    "notifiers.email_notifier.smtplib.SMTP"
)
def test_send_email(
    smtp_class: Mock,
) -> None:
    """configured users should receive email alerts."""
    smtp = smtp_class.return_value.__enter__.return_value

    notifier = EmailNotifier(
        smtp_host="smtp.example.com",
        smtp_port=587,
        sender="alerts@example.com",
        username="user",
        password="password",
    )

    user = User(
        user_id=1,
        name="Test",
        email="test@example.com",
    )

    assert notifier.send(
        user,
        "Trade alert",
    )

    smtp.starttls.assert_called_once()
    smtp.login.assert_called_once_with(
        "user",
        "password",
    )

    smtp.send_message.assert_called_once()


def test_send_email_without_address() -> None:
    """users without email addresses cannot receive email."""
    notifier = EmailNotifier(
        smtp_host="smtp.example.com",
        smtp_port=587,
        sender="alerts@example.com",
    )

    user = User(
        user_id=1,
        name="Test",
    )

    assert not notifier.send(
        user,
        "Trade alert",
    )
