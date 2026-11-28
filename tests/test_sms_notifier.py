"""tests for Twilio SMS notifications."""

from __future__ import annotations

from unittest.mock import Mock, patch

from models.user import User
from notifiers.sms_notifier import (
    SMSNotifier,
)


@patch(
    "notifiers.sms_notifier.requests.post"
)
def test_send_sms(
    post: Mock,
) -> None:
    """configured users should receive SMS alerts."""
    response = Mock()
    post.return_value = response

    notifier = SMSNotifier(
        account_sid="sid",
        auth_token="token",
        from_number="+15550000000",
    )

    user = User(
        user_id=1,
        name="Test",
        phone="+15551111111",
    )

    assert notifier.send(
        user,
        "Trade alert",
    )

    response.raise_for_status.assert_called_once()

    post.assert_called_once()


def test_send_sms_without_phone() -> None:
    """users without phone numbers cannot receive SMS."""
    notifier = SMSNotifier(
        account_sid="sid",
        auth_token="token",
        from_number="+15550000000",
    )

    user = User(
        user_id=1,
        name="Test",
    )

    assert not notifier.send(
        user,
        "Trade alert",
    )
