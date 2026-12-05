"""Tests for the rich command line interface"""

import io
import unittest
from datetime import date
from unittest.mock import patch

from hypothesis import given, strategies as st
from rich.console import Console

from congress_tracker.adapter import TradeAdapter
from congress_tracker.manager import TradeManager
from congress_tracker.models import Trade, TradeSummary, TradeType
from congress_tracker.observers import ActivityLog, WatchlistAlert
from congress_tracker.ui import (ATTRIBUTION, DISCLAIMER, MAX_ROWS,
                                 TrackerUI)
from tests.helpers import (TRADES, FakeClient, make_raw_response,
                           make_raw_trade, make_trade)

MEMBERS = {"Alice": "alice-a", "Bob": "bob-b"}
RESPONSES = {
    "alice-a": make_raw_response(
        make_raw_trade(ticker="AAA", transactionDate="2026-01-01"),
        make_raw_trade(ticker="BBB", type="Sale (Full)",
                       transactionDate="2026-02-01"),
        make_raw_trade(ticker="CCC", type="Exchange", amountMin=1,
                       amountMax=1000, transactionDate="2026-03-01")),
    "bob-b": make_raw_response(),
}


class TestTrackerUI(unittest.TestCase):
    """Tests for TrackerUI"""

    def setUp(self) -> None:
        """Build a UI that prints to a buffer and reads from a string."""
        TradeManager.reset_instance()
        self.client = FakeClient(RESPONSES)
        self.manager = TradeManager(self.client, TradeAdapter(), MEMBERS)
        self.watchlist = WatchlistAlert()
        self.log = ActivityLog()
        self.manager.attach(self.watchlist)
        self.manager.attach(self.log)
        self.buffer = io.StringIO()
        self.console = Console(file=self.buffer, width=100,
                               force_terminal=False)

    def tearDown(self) -> None:
        """Leave no shared instance behind."""
        TradeManager.reset_instance()

    def _make_ui(self, answers: str) -> TrackerUI:
        """Create a UI whose keyboard input is the given text

        Args:
            answers: what the "user" types, one answer per line

        Returns:
            TrackerUI: an interface printing to the test buffer
        """
        return TrackerUI(self.manager, self.watchlist, self.log,
                         self.console, io.StringIO(answers))

    def _output(self) -> str:
        """Get everything printed so far

        Returns:
            str: the text of the test console
        """
        return self.buffer.getvalue()

    def test_ask_member_returns_choice(self) -> None:
        """Entering a number returns that member's name."""
        self.assertEqual(self._make_ui("2\n").ask_member(), "Bob")
        self.assertIn("Alice", self._output())

    def test_ask_member_quit_returns_none(self) -> None:
        """Entering q means the user wants to quit."""
        self.assertIsNone(self._make_ui("q\n").ask_member())

    def test_ask_member_reprompts_on_bad_answer(self) -> None:
        """Invalid answers are rejected until a valid one arrives."""
        self.assertEqual(self._make_ui("9\nabc\n1\n").ask_member(), "Alice")
        self.assertIn("Please enter one of", self._output())

    def test_ask_member_custom_valid(self) -> None:
        """A custom member id is added to the menu."""
        name = self._make_ui("c\ncarol-c\n").ask_member()
        self.assertEqual(name, "Carol C")
        self.assertIn("Carol C", self.manager.members)

    def test_ask_member_custom_invalid_asks_again(self) -> None:
        """An unsafe member id shows an error, then the menu returns."""
        name = self._make_ui("c\nBad Id\n2\n").ask_member()
        self.assertEqual(name, "Bob")
        self.assertIn("Invalid member id", self._output())
        self.assertEqual(self._output().count("Members of"), 2)

    def test_ask_member_custom_invalid_then_quit(self) -> None:
        """After an error the user can still quit."""
        self.assertIsNone(self._make_ui("c\nBad Id\nq\n").ask_member())

    def test_ask_member_raises_when_input_ends(self) -> None:
        """An exhausted input stream raises EOFError."""
        with self.assertRaises(EOFError):
            self._make_ui("").ask_member()

    def test_show_trades_lists_rows(self) -> None:
        """Each kind of trade is shown, and late ones are flagged."""
        trades = [make_trade(),
                  make_trade(trade_type=TradeType.SALE),
                  make_trade(trade_type=TradeType.OTHER,
                             disclosure=date(2026, 12, 31))]
        self._make_ui("").show_trades(trades, "newest first", "all trades")
        text = self._output()
        for word in ("Purchase", "Sale", "Other", "UBER", "LATE",
                     "newest first", "all trades"):
            self.assertIn(word, text)

    def test_show_trades_limits_rows(self) -> None:
        """Only MAX_ROWS rows are listed, and the rest is counted."""
        trades = [make_trade() for _ in range(MAX_ROWS + 5)]
        self._make_ui("").show_trades(trades, "s", "f")
        self.assertIn(f"Showing {MAX_ROWS} of {MAX_ROWS + 5}",
                      self._output())

    def test_show_trades_empty(self) -> None:
        """An empty view says so."""
        self._make_ui("").show_trades([], "s", "f")
        self.assertIn("No trades match this view", self._output())

    def test_show_summary(self) -> None:
        """The totals are shown; large views get a note."""
        ui = self._make_ui("")
        ui.show_summary(TradeSummary(2, 1, 1, 500.0, "UBER", 0))
        self.assertIn("Trades: 2", self._output())
        self.assertNotIn("large trades", self._output())
        ui.show_summary(TradeSummary(2, 1, 1, 2_000_000.0, "UBER", 1))
        self.assertIn("large trades", self._output())

    def test_show_alerts(self) -> None:
        """Alerts appear only when something matches the watchlist."""
        ui = self._make_ui("")
        ui.show_alerts()
        self.assertNotIn("Watchlist alerts", self._output())
        self.watchlist.watch("uber")
        self.watchlist.update("Alice", [make_trade()])
        ui.show_alerts()
        self.assertIn("Watchlist alerts", self._output())

    def test_show_error_displays_message(self) -> None:
        """Error text is shown, even if it looks like rich markup."""
        self._make_ui("").show_error("bad [bold]thing[/bold]")
        self.assertIn("bad [bold]thing[/bold]", self._output())

    def test_show_log(self) -> None:
        """The session history is shown."""
        self.log.update("Alice", [])
        self._make_ui("").show_log()
        self.assertIn("Loaded 0 trades for Alice", self._output())

    def test_run_shows_trades_then_quits(self) -> None:
        """Choosing a member loads and shows their trades."""
        self._make_ui("1\nb\nq\n").run()
        text = self._output()
        for word in ("Congress Stock Tracker", DISCLAIMER, "Summary",
                     "AAA", "Goodbye!", "CC BY 4.0"):
            self.assertIn(word, text)
        self.assertIn(ATTRIBUTION.split(",")[0], text)
        self.assertEqual(self.client.calls, ["alice-a"])

    def test_run_sort_menu(self) -> None:
        """The sort sub-menu changes the ordering label."""
        self._make_ui("1\ns\n2\nb\nq\n").run()
        self.assertIn("largest amount first", self._output())

    def test_run_filter_menu(self) -> None:
        """The filter sub-menu changes the filter label."""
        self._make_ui("1\nf\n2\nb\nq\n").run()
        self.assertIn("purchase only", self._output())

    def test_run_watch_ticker_shows_alert(self) -> None:
        """Watching a ticker flags its trades straight away."""
        self._make_ui("1\nw\naaa bbb\nb\nq\n").run()
        self.assertIn("Watchlist alerts", self._output())
        self.assertEqual(self.watchlist.tickers, ["AAA", "BBB"])
        self.assertEqual(self.client.calls, ["alice-a"])  # cached

    def test_run_log_menu(self) -> None:
        """The log option shows the session activity."""
        self._make_ui("1\nl\nb\nq\n").run()
        self.assertIn("Loaded 3 trades for Alice", self._output())

    def test_run_refresh_downloads_again(self) -> None:
        """Refresh asks the client for fresh data."""
        self._make_ui("1\nr\nb\nq\n").run()
        self.assertEqual(self.client.calls, ["alice-a", "alice-a"])

    def test_run_refresh_error_is_shown(self) -> None:
        """A failed refresh shows an error and keeps the old trades."""
        self.manager.selected_member = "Alice"
        self.manager.load()
        self.client.fail = True
        self._make_ui("1\nr\nb\nq\n").run()
        self.assertIn("Error:", self._output())
        self.assertIn("AAA", self._output())

    def test_run_load_error_returns_to_menu(self) -> None:
        """A failed first load shows an error and the menu again."""
        self.client.fail = True
        self._make_ui("1\nq\n").run()
        self.assertIn("Error:", self._output())
        self.assertIn("Goodbye!", self._output())

    def test_run_bad_choice_reprompts(self) -> None:
        """An invalid sub-menu answer is asked again."""
        self._make_ui("1\nx\nb\nq\n").run()
        self.assertIn("Please enter one of: s, f, w, l, r, b",
                      self._output())

    def test_run_custom_member_error_then_quit(self) -> None:
        """A bad custom id shows an error, and the menu still works."""
        self._make_ui("c\nbad id\nq\n").run()
        self.assertIn("Invalid member id", self._output())
        self.assertIn("Goodbye!", self._output())

    def test_run_ends_cleanly_when_input_ends(self) -> None:
        """Running out of input behaves like quitting."""
        self._make_ui("").run()
        self.assertIn("Goodbye!", self._output())

    def test_run_ends_cleanly_in_the_middle_of_browsing(self) -> None:
        """Running out of input inside the sub-menu also quits."""
        self._make_ui("1\n").run()
        self.assertIn("Goodbye!", self._output())

    def test_run_handles_ctrl_c(self) -> None:
        """Ctrl+C counts as quit."""
        ui = self._make_ui("")
        with patch.object(ui, "ask_member", side_effect=KeyboardInterrupt):
            ui.run()
        self.assertIn("Goodbye!", self._output())

    def test_default_console_is_created(self) -> None:
        """Without a console argument the UI makes its own."""
        ui = TrackerUI(self.manager, self.watchlist, self.log)
        self.assertIsNotNone(ui._console)

    @given(st.lists(TRADES, max_size=30))
    def test_show_trades_handles_any_list(self, trades: list[Trade]) -> None:
        """Any list of trades can be displayed."""
        buffer = io.StringIO()
        ui = TrackerUI(self.manager, self.watchlist, self.log,
                       Console(file=buffer, width=100))
        ui.show_trades(trades, "sorted", "filtered")
        self.assertIn("sorted", buffer.getvalue())


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
