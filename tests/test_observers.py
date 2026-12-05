"""Tests for the observers"""

import unittest

from hypothesis import given, strategies as st

from congress_tracker.models import Trade
from congress_tracker.observers import (ActivityLog, TradeObserver,
                                        WatchlistAlert)
from tests.helpers import make_trade


class TestWatchlistAlert(unittest.TestCase):
    """Tests for WatchlistAlert"""

    def test_cannot_instantiate_abstract_base(self) -> None:
        """The abstract observer cannot be used directly."""
        with self.assertRaises(TypeError):
            TradeObserver()  # type: ignore[abstract]

    def test_starts_empty(self) -> None:
        """A new watchlist has nothing in it."""
        watchlist = WatchlistAlert()
        self.assertEqual(watchlist.tickers, [])
        self.assertEqual(watchlist.alerts, [])
        self.assertEqual(len(watchlist), 0)

    def test_watch_one_ticker(self) -> None:
        """A single symbol is tidied and added."""
        watchlist = WatchlistAlert()
        watchlist.watch(" nvda ")
        self.assertEqual(watchlist.tickers, ["NVDA"])

    def test_watch_several_tickers(self) -> None:
        """A list of symbols is added; blanks are skipped."""
        watchlist = WatchlistAlert(["tsla", "aapl"])
        watchlist.watch(["msft", "  ", "tsla"])
        self.assertEqual(watchlist.tickers, ["AAPL", "MSFT", "TSLA"])

    def test_tickers_setter_replaces_the_list(self) -> None:
        """Assigning to tickers starts a new watchlist."""
        watchlist = WatchlistAlert(["aaa"])
        watchlist.tickers = ["bbb", "ccc"]
        self.assertEqual(watchlist.tickers, ["BBB", "CCC"])

    def test_update_flags_only_watched_trades(self) -> None:
        """Alerts hold the trades whose ticker is watched."""
        watchlist = WatchlistAlert(["uber"])
        trades = [make_trade(ticker="UBER"), make_trade(ticker="NVDA")]
        watchlist.update("Nancy Pelosi", trades)
        self.assertEqual(watchlist.alerts, [trades[0]])

    def test_update_replaces_old_alerts(self) -> None:
        """A new update forgets the previous alerts."""
        watchlist = WatchlistAlert(["uber"])
        watchlist.update("A", [make_trade(ticker="UBER")])
        watchlist.update("B", [make_trade(ticker="NVDA")])
        self.assertEqual(watchlist.alerts, [])

    def test_alerts_returns_a_copy(self) -> None:
        """Changing the returned list does not change the watchlist."""
        watchlist = WatchlistAlert(["uber"])
        watchlist.update("A", [make_trade(ticker="UBER")])
        watchlist.alerts.clear()
        self.assertEqual(len(watchlist.alerts), 1)

    def test_contains_and_len(self) -> None:
        """The in operator and len() work."""
        watchlist = WatchlistAlert(["uber", "nvda"])
        self.assertIn("uber", watchlist)
        self.assertNotIn("TSLA", watchlist)
        self.assertNotIn(42, watchlist)
        self.assertEqual(len(watchlist), 2)

    @given(st.lists(st.text(max_size=6), max_size=10))
    def test_tickers_are_always_upper_case_and_sorted(
            self, symbols: list[str]) -> None:
        """Whatever is added, the list is clean and ordered."""
        watchlist = WatchlistAlert(symbols)
        result = watchlist.tickers
        self.assertEqual(result, sorted(result))
        for ticker in result:
            self.assertEqual(ticker, ticker.strip().upper())
            self.assertTrue(ticker)


class TestActivityLog(unittest.TestCase):
    """Tests for ActivityLog"""

    def test_starts_empty(self) -> None:
        """A new log has no entries."""
        log = ActivityLog()
        self.assertEqual(log.entries, [])
        self.assertEqual(len(log), 0)

    def test_update_adds_an_entry(self) -> None:
        """Each update adds one line, oldest first."""
        log = ActivityLog()
        log.update("Nancy Pelosi", [make_trade(), make_trade(ticker="X")])
        log.update("Ro Khanna", [])
        self.assertEqual(log.entries, ["Loaded 2 trades for Nancy Pelosi",
                                       "Loaded 0 trades for Ro Khanna"])

    def test_iteration_and_len(self) -> None:
        """The log can be looped over and counted."""
        log = ActivityLog()
        log.update("A", [])
        log.update("B", [])
        self.assertEqual(list(log), log.entries)
        self.assertEqual(len(log), 2)

    @given(st.lists(st.text(max_size=10), max_size=10))
    def test_one_entry_per_update(self, names: list[str]) -> None:
        """The log grows by exactly one entry per update."""
        log = ActivityLog()
        empty: list[Trade] = []
        for name in names:
            log.update(name, empty)
        self.assertEqual(len(log), len(names))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
