"""Observer pattern: objects that are told whenever trades are loaded"""

from abc import ABC, abstractmethod
from collections.abc import Iterable, Iterator

from congress_tracker.models import Trade


class TradeObserver(ABC):
    """Abstract base class for anything that reacts to newly loaded trades"""

    @abstractmethod
    def update(self, member_name: str, trades: list[Trade]) -> None:
        """React to a member's trades being loaded

        Args:
            member_name: the member whose trades were loaded
            trades: all trades now known for that member
        """


class WatchlistAlert(TradeObserver):
    """Flags trades in stocks the user chose to watch"""

    def __init__(self, tickers: Iterable[str] = ()) -> None:
        """Initialize the watchlist

        Args:
            tickers: ticker symbols to watch from the start
        """
        self._tickers: set[str] = set()
        self._alerts: list[Trade] = []
        self.watch(tickers)

    @property
    def tickers(self) -> list[str]:
        """Get the watched ticker symbols

        Returns:
            list[str]: the symbols in alphabetical order
        """
        return sorted(self._tickers)

    @tickers.setter
    def tickers(self, values: Iterable[str]) -> None:
        """Replace the whole watchlist

        Args:
            values: the new ticker symbols
        """
        self._tickers = set()
        self.watch(values)

    @property
    def alerts(self) -> list[Trade]:
        """Get the trades that matched the watchlist at the last update

        Returns:
            list[Trade]: a copy of the flagged trades
        """
        return list(self._alerts)

    def watch(self, tickers: str | Iterable[str]) -> None:
        """Add one ticker, or several, to the watchlist

        Args:
            tickers: a single symbol like "NVDA", or a list of symbols
        """
        if isinstance(tickers, str):
            tickers = [tickers]
        for ticker in tickers:
            cleaned = ticker.strip().upper()
            if cleaned:
                self._tickers.add(cleaned)

    def update(self, member_name: str, trades: list[Trade]) -> None:
        """Flag the trades whose ticker is on the watchlist

        Args:
            member_name: the member whose trades were loaded
            trades: all trades now known for that member
        """
        self._alerts = [trade for trade in trades
                        if trade.ticker in self._tickers]

    def __contains__(self, ticker: object) -> bool:
        """Support the "in" operator

        Args:
            ticker: a symbol to look for

        Returns:
            bool: True if the symbol is on the watchlist
        """
        return isinstance(ticker, str) and ticker.upper() in self._tickers

    def __len__(self) -> int:
        """Support len()

        Returns:
            int: how many symbols are watched
        """
        return len(self._tickers)


class ActivityLog(TradeObserver):
    """Keeps a short history of what was loaded during the session"""

    def __init__(self) -> None:
        """Initialize an empty log"""
        self._entries: list[str] = []

    @property
    def entries(self) -> list[str]:
        """Get the log lines

        Returns:
            list[str]: a copy of the entries, oldest first
        """
        return list(self._entries)

    def update(self, member_name: str, trades: list[Trade]) -> None:
        """Record that trades were loaded

        Args:
            member_name: the member whose trades were loaded
            trades: all trades now known for that member
        """
        self._entries.append(f"Loaded {len(trades)} trades for {member_name}")

    def __iter__(self) -> Iterator[str]:
        """Support looping over the entries

        Returns:
            Iterator[str]: an iterator over the log lines
        """
        return iter(self._entries)

    def __len__(self) -> int:
        """Support len()

        Returns:
            int: how many entries there are
        """
        return len(self._entries)
