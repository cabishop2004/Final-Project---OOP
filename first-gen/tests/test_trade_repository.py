"""tests for duplicate trade persistence."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from models.trade import (
    Trade,
    TradeType,
)
from storage.trade_repository import (
    TradeRepository,
)


def make_trade() -> Trade:
    """create one reusable test trade."""
    return Trade(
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
        source_url="https://example.com/1",
    )


def test_record_new_filters_duplicates(
    tmp_path: Path,
) -> None:
    """the same trade should only be considered new once."""
    repository = TradeRepository(
        tmp_path / "test.db"
    )

    trade = make_trade()

    assert repository.record_new(
        [trade]
    ) == [trade]

    assert repository.record_new(
        [trade]
    ) == []


def test_is_seen_after_record(
    tmp_path: Path,
) -> None:
    """recorded trades should be recognized later."""
    repository = TradeRepository(
        tmp_path / "test.db"
    )

    trade = make_trade()

    assert not repository.is_seen(
        trade
    )

    repository.record_new(
        [trade]
    )

    assert repository.is_seen(
        trade
    )


def test_count_tracks_unique_trades(
    tmp_path: Path,
) -> None:
    """count should represent unique processed trades."""
    repository = TradeRepository(
        tmp_path / "test.db"
    )

    trade = make_trade()

    repository.record_new(
        [
            trade,
            trade,
        ]
    )

    assert repository.count() == 1
