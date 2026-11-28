"""tests for notification dispatch."""

from __future__ import annotations

from datetime import date
from unittest.mock import Mock

from models.alert_match import (
    AlertMatch,
)
from models.subscription import (
    Subscription,
)
from models.trade import (
    Trade,
    TradeType,
)
from models.user import User
from services.notification_service import (
    NotificationService,
)


def make_match(
    channel: str,
) -> AlertMatch:
    """create one matched alert."""
    trade = Trade(
        symbol="NVDA",
        politician="Example Member",
        chamber="House",
        asset_description="NVIDIA",
        trade_type=TradeType.PURCHASE,
        amount_range="$1,001 - $15,000",
        transaction_date=date(
            2026,
            1,
            1,
        ),
        disclosure_date=date(
            2026,
            1,
            10,
        ),
        owner="",
        source_url="",
    )

    subscription = Subscription(
        subscription_id=1,
        user_id=1,
        ticker="NVDA",
        channel=channel,
    )

    return AlertMatch(
        subscription=subscription,
        trade=trade,
        message="Trade alert",
    )


def test_registered_notifier_is_used() -> None:
    """registered channels should dispatch alerts."""
    notifier = Mock()
    notifier.send.return_value = True

    service = NotificationService()

    service.register(
        "web",
        notifier,
    )

    user = User(
        user_id=1,
        name="Test",
    )

    assert service.send(
        make_match("web"),
        user,
    )

    notifier.send.assert_called_once()


def test_missing_channel_returns_false() -> None:
    """unregistered channels should not report success."""
    service = NotificationService()

    user = User(
        user_id=1,
        name="Test",
    )

    assert not service.send(
        make_match("sms"),
        user,
    )


def test_send_all_counts_results() -> None:
    """send_all should report attempts and successes."""
    notifier = Mock()

    notifier.send.side_effect = [
        True,
        False,
    ]

    service = NotificationService()

    service.register(
        "web",
        notifier,
    )

    user = User(
        user_id=1,
        name="Test",
    )

    attempted, successful = service.send_all(
        [
            make_match("web"),
            make_match("web"),
        ],
        user,
    )

    assert attempted == 2
    assert successful == 1
