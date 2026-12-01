"""Tests for the TradeManager singleton"""

import unittest
from datetime import date
from typing import Any
from unittest.mock import MagicMock

from hypothesis import given, strategies as st

from congress_tracker.adapter import NO_TICKER, TradeAdapter
from congress_tracker.errors import CongressAPIError
from congress_tracker.manager import DEFAULT_MEMBERS, TradeManager
from congress_tracker.models import Trade, TradeType
from congress_tracker.observers import ActivityLog
from congress_tracker.strategies import (AllTradesFilter, ByAmountStrategy,
                                         ByDateStrategy, TradeTypeFilter)
from tests.helpers import (TRADES, FakeClient, make_raw_response,
                           make_raw_trade, make_trade)

MEMBERS = {"Alice": "alice-a", "Bob": "bob-b"}
RESPONSES = {
    "alice-a": make_raw_response(
        make_raw_trade(ticker="AAA", transactionDate="2026-01-01"),
        make_raw_trade(ticker="BBB", type="Sale (Full)",
                       transactionDate="2026-02-01"),
        make_raw_trade(ticker="AAA", transactionDate="2026-03-01")),
    "bob-b": make_raw_response(make_raw_trade(ticker="ZZZ")),
}


class TestTradeManager(unittest.TestCase):
    """Tests for TradeManager"""

    def setUp(self) -> None:
        """Reset the singleton and build fakes for each test."""
        TradeManager.reset_instance()
        self.client = FakeClient(RESPONSES)
        self.manager = TradeManager(self.client, TradeAdapter(), MEMBERS)

    def tearDown(self) -> None:
        """Leave no shared instance behind."""
        TradeManager.reset_instance()

    def test_is_singleton(self) -> None:
        """Creating a second manager returns the first one."""
        other = TradeManager(self.client, TradeAdapter(), {"Z": "z"})
        self.assertIs(other, self.manager)
        self.assertEqual(self.manager.members, ["Alice", "Bob"])

    def test_reset_instance_allows_new_manager(self) -> None:
        """After a reset a new instance is created."""
        TradeManager.reset_instance()
        fresh = TradeManager(self.client, TradeAdapter(), {"Z": "z"})
        self.assertIsNot(fresh, self.manager)

    def test_requires_a_member(self) -> None:
        """An empty member list is rejected."""
        TradeManager.reset_instance()
        with self.assertRaises(ValueError):
            TradeManager(self.client, TradeAdapter(), {})

    def test_default_members_are_valid(self) -> None:
        """The built-in menu uses valid member ids."""
        self.assertTrue(DEFAULT_MEMBERS)
        for slug in DEFAULT_MEMBERS.values():
            self.assertTrue(self.client.is_valid_slug(slug), slug)

    def test_selected_member_getter_and_setter(self) -> None:
        """A known member can be selected; an unknown one cannot."""
        self.assertEqual(self.manager.selected_member, "Alice")
        self.manager.selected_member = "Bob"
        self.assertEqual(self.manager.selected_member, "Bob")
        with self.assertRaises(ValueError):
            self.manager.selected_member = "Nobody"

    def test_trades_empty_before_loading(self) -> None:
        """Nothing is known until load() is called."""
        self.assertEqual(self.manager.trades, [])

    def test_load_returns_and_stores_trades(self) -> None:
        """Loading translates the raw data and keeps it."""
        trades = self.manager.load()
        self.assertEqual(len(trades), 3)
        self.assertEqual(self.manager.trades, trades)
        self.assertEqual(self.client.calls, ["alice-a"])

    def test_load_uses_the_cache(self) -> None:
        """A second load does not download again, unless refreshed."""
        self.manager.load()
        self.manager.load()
        self.assertEqual(self.client.calls, ["alice-a"])
        self.manager.load(refresh=True)
        self.assertEqual(self.client.calls, ["alice-a", "alice-a"])

    def test_load_failure_keeps_old_data(self) -> None:
        """A failed refresh raises and leaves the old trades in place."""
        first = self.manager.load()
        self.client.fail = True
        with self.assertRaises(CongressAPIError):
            self.manager.load(refresh=True)
        self.assertEqual(self.manager.trades, first)

    def test_load_translation_failure(self) -> None:
        """Data the adapter rejects raises and is not stored."""
        bad: dict[str, Any] = {"nope": 1}
        self.client.responses["bob-b"] = bad
        self.manager.selected_member = "Bob"
        with self.assertRaises(CongressAPIError):
            self.manager.load()
        self.assertEqual(self.manager.trades, [])

    def test_observers_are_notified_on_every_load(self) -> None:
        """Attached observers hear about loads, even cached ones."""
        log = ActivityLog()
        self.manager.attach(log)
        self.manager.load()
        self.manager.load()
        self.assertEqual(log.entries, ["Loaded 3 trades for Alice"] * 2)

    def test_attach_twice_and_detach(self) -> None:
        """An observer is only added once, and can be removed."""
        log = ActivityLog()
        self.manager.attach(log)
        self.manager.attach(log)
        self.manager.load()
        self.assertEqual(len(log), 1)
        self.manager.detach(log)
        self.manager.detach(log)  # detaching again is harmless
        self.manager.load()
        self.assertEqual(len(log), 1)

    def test_view_filters_then_sorts(self) -> None:
        """view() applies the filter and the ordering together."""
        self.manager.load()
        purchases = self.manager.view(ByDateStrategy(),
                                      TradeTypeFilter(TradeType.PURCHASE))
        self.assertEqual([t.transaction_date for t in purchases],
                         [date(2026, 3, 1), date(2026, 1, 1)])
        everything = self.manager.view(ByAmountStrategy(), AllTradesFilter())
        self.assertEqual(len(everything), 3)

    def test_add_member(self) -> None:
        """A valid member is added to the menu."""
        self.manager.add_member(" Carol ", "carol-c")
        self.assertIn("Carol", self.manager.members)

    def test_add_member_rejects_bad_input(self) -> None:
        """A blank name or an unsafe id is refused."""
        with self.assertRaises(ValueError):
            self.manager.add_member("  ", "carol-c")
        with self.assertRaises(ValueError):
            self.manager.add_member("Carol", "../carol")
        self.assertEqual(self.manager.members, ["Alice", "Bob"])

    def test_summarize(self) -> None:
        """Totals count purchases, sales, late filings and tickers."""
        trades = [make_trade(ticker="AAA"),
                  make_trade(ticker="AAA", trade_type=TradeType.SALE,
                             disclosure=date(2027, 1, 1)),
                  make_trade(ticker=NO_TICKER, trade_type=TradeType.OTHER)]
        summary = TradeManager.summarize(trades)
        self.assertEqual(summary.trade_count, 3)
        self.assertEqual(summary.purchases, 1)
        self.assertEqual(summary.sales, 1)
        self.assertEqual(summary.late_filings, 1)
        self.assertEqual(summary.top_ticker, "AAA")
        self.assertEqual(summary.estimated_total, 3 * 750000.5)

    def test_summarize_empty(self) -> None:
        """An empty list gives zeros and a dash."""
        summary = TradeManager.summarize([])
        self.assertEqual(summary.trade_count, 0)
        self.assertEqual(summary.top_ticker, "-")

    def test_summarize_only_tickerless_trades(self) -> None:
        """Trades without tickers never become the top ticker."""
        summary = TradeManager.summarize([make_trade(ticker=NO_TICKER)])
        self.assertEqual(summary.top_ticker, "-")

    @given(st.lists(TRADES, max_size=20))
    def test_summarize_counts_add_up(self, trades: list[Trade]) -> None:
        """Purchases and sales never exceed the number of trades."""
        summary = TradeManager.summarize(trades)
        self.assertEqual(summary.trade_count, len(trades))
        self.assertTrue(summary.purchases + summary.sales <= len(trades))
        self.assertTrue(summary.late_filings <= len(trades))

    def test_works_with_a_plain_mock_client(self) -> None:
        """Any object with fetch_member can be used as the client."""
        TradeManager.reset_instance()
        client = MagicMock(spec=FakeClient)
        client.fetch_member.return_value = RESPONSES["bob-b"]
        manager = TradeManager(client, TradeAdapter(), MEMBERS)
        manager.selected_member = "Bob"
        self.assertEqual(len(manager.load()), 1)
        client.fetch_member.assert_called_once_with("bob-b")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
