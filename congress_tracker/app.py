"""Application setup: wires the classes together and starts the interface"""

from congress_tracker.adapter import TradeAdapter
from congress_tracker.client import TracefourClient
from congress_tracker.manager import DEFAULT_MEMBERS, TradeManager
from congress_tracker.observers import ActivityLog, WatchlistAlert
from congress_tracker.ui import TrackerUI


def main() -> None:
    """Wire the application's classes together and run the interface"""
    client = TracefourClient()
    adapter = TradeAdapter()
    manager = TradeManager(client, adapter, DEFAULT_MEMBERS)
    watchlist = WatchlistAlert()
    activity_log = ActivityLog()
    manager.attach(watchlist)
    manager.attach(activity_log)
    TrackerUI(manager, watchlist, activity_log).run()
