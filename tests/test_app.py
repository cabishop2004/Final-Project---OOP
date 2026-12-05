"""Tests for the application setup and the entry point"""

import unittest
from unittest.mock import MagicMock, patch

import tracker
from congress_tracker import app
from congress_tracker.manager import TradeManager
from congress_tracker.observers import ActivityLog, WatchlistAlert


class TestApp(unittest.TestCase):
    """Tests for app.main and the tracker entry module"""

    def setUp(self) -> None:
        """Start from a clean singleton."""
        TradeManager.reset_instance()

    def tearDown(self) -> None:
        """Leave no shared instance behind."""
        TradeManager.reset_instance()

    @patch("congress_tracker.app.TrackerUI")
    def test_main_runs_the_ui(self, ui_class: MagicMock) -> None:
        """main wires the classes together and runs the interface."""
        app.main()
        ui_class.assert_called_once()
        ui_class.return_value.run.assert_called_once()

    @patch("congress_tracker.app.TrackerUI")
    def test_main_passes_the_right_objects(self, ui_class: MagicMock) -> None:
        """The interface receives the manager and both observers."""
        app.main()
        manager, watchlist, log = ui_class.call_args.args
        self.assertIsInstance(manager, TradeManager)
        self.assertIsInstance(watchlist, WatchlistAlert)
        self.assertIsInstance(log, ActivityLog)
        self.assertIn("Nancy Pelosi", manager.members)

    @patch("congress_tracker.app.TrackerUI")
    def test_main_attaches_the_observers(self, ui_class: MagicMock) -> None:
        """Both observers are subscribed to the manager."""
        app.main()
        manager, watchlist, log = ui_class.call_args.args
        self.assertIn(watchlist, manager._observers)
        self.assertIn(log, manager._observers)

    def test_entry_module_exposes_main(self) -> None:
        """tracker.py only imports main and guards the call."""
        self.assertIs(getattr(tracker, "main"), app.main)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
