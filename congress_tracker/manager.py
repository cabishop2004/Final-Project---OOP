"""Singleton manager: the facade between the interface and the data layers"""

from collections import Counter

from congress_tracker.adapter import NO_TICKER, TradeAdapter
from congress_tracker.client import TracefourClient
from congress_tracker.models import Trade, TradeSummary, TradeType
from congress_tracker.observers import TradeObserver
from congress_tracker.strategies import FilterStrategy, SortStrategy

# display name -> member id used by the data service
DEFAULT_MEMBERS: dict[str, str] = {
    "Nancy Pelosi": "nancy-pelosi",
    "Tommy Tuberville": "tommy-tuberville",
    "Josh Gottheimer": "josh-gottheimer",
    "Marjorie Taylor Greene": "marjorie-taylor-greene",
    "Dan Crenshaw": "dan-crenshaw",
    "Ro Khanna": "ro-khanna",
}


class TradeManager:
    """Singleton class that holds the app's state and coordinates the work

    It is also the Subject of the Observer pattern: observers are told every
    time trades are loaded.
    """

    # class-level attribute, shared by ALL instances/calls
    _instance: "TradeManager | None" = None

    def __new__(cls, *args: object, **kwargs: object) -> "TradeManager":
        """Ensure only one TradeManager instance ever exists

        Returns:
            TradeManager: the single shared instance
        """
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, client: TracefourClient, adapter: TradeAdapter,
                 members: dict[str, str]) -> None:
        """Initialize the manager (only runs real setup once)

        Args:
            client: object that downloads the raw data
            adapter: object that translates raw data into Trade objects
            members: display name -> member id

        Raises:
            ValueError: if members is empty
        """
        if not hasattr(self, "_initialized"):
            if not members:
                type(self)._instance = None  # drop the half-built instance
                raise ValueError("At least one member is required")
            self._client = client
            self._adapter = adapter
            self._members = dict(members)  # copy, so the caller's dict is safe
            self._selected_member = next(iter(self._members))  # first member
            self._cache: dict[str, list[Trade]] = {}
            self._observers: list[TradeObserver] = []
            self._initialized = True

    @classmethod
    def reset_instance(cls) -> None:
        """Forget the shared instance so a new one can be made (for tests)"""
        cls._instance = None

    @property
    def members(self) -> list[str]:
        """Get the names of the available members

        Returns:
            list[str]: member names in menu order
        """
        return list(self._members)

    @property
    def selected_member(self) -> str:
        """Get the currently selected member

        Returns:
            str: the member's display name
        """
        return self._selected_member

    @selected_member.setter
    def selected_member(self, name: str) -> None:
        """Select a member by name

        Args:
            name: one of the names in members

        Raises:
            ValueError: if the member is not known
        """
        if name not in self._members:
            raise ValueError(f"Unknown member: {name}")
        self._selected_member = name

    @property
    def trades(self) -> list[Trade]:
        """Get the trades loaded for the selected member

        Returns:
            list[Trade]: a copy of the trades (empty if none were loaded)
        """
        slug = self._members[self._selected_member]
        return list(self._cache.get(slug, []))

    def add_member(self, name: str, slug: str) -> None:
        """Add a member to the menu

        Args:
            name: the display name
            slug: the member id used by the data service

        Raises:
            ValueError: if the name is blank or the id is not valid
        """
        if not name.strip():
            raise ValueError("The member name cannot be blank")
        if not self._client.is_valid_slug(slug):
            raise ValueError(f"Invalid member id: {slug!r}")
        self._members[name.strip()] = slug

    def attach(self, observer: TradeObserver) -> None:
        """Start telling an observer when trades are loaded

        Args:
            observer: the object to notify
        """
        if observer not in self._observers:
            self._observers.append(observer)

    def detach(self, observer: TradeObserver) -> None:
        """Stop telling an observer when trades are loaded

        Args:
            observer: the object to stop notifying
        """
        if observer in self._observers:
            self._observers.remove(observer)

    def _notify(self, trades: list[Trade]) -> None:
        """Tell every observer about the trades of the selected member

        Args:
            trades: the trades that were just loaded
        """
        for observer in self._observers:
            observer.update(self._selected_member, trades)

    def load(self, refresh: bool = False) -> list[Trade]:
        """Load the selected member's trades (from memory when possible)

        Args:
            refresh: True to download again even if the trades are cached

        Returns:
            list[Trade]: the member's trades

        Raises:
            CongressAPIError: if the download or translation fails
        """
        slug = self._members[self._selected_member]
        if refresh or slug not in self._cache:
            raw = self._client.fetch_member(slug)
            # only stored if adapt() succeeded, so a failure keeps old data
            self._cache[slug] = self._adapter.adapt(raw)
        trades = list(self._cache[slug])
        self._notify(trades)
        return trades

    def view(self, sort_strategy: SortStrategy,
             filter_strategy: FilterStrategy) -> list[Trade]:
        """Get the selected member's trades filtered and sorted

        Args:
            sort_strategy: how to order the trades
            filter_strategy: which trades to keep

        Returns:
            list[Trade]: the chosen trades in the chosen order
        """
        kept = filter_strategy.apply(self.trades)
        return sort_strategy.sort(kept)

    @staticmethod
    def summarize(trades: list[Trade]) -> TradeSummary:
        """Calculate totals for a list of trades

        Args:
            trades: the trades to summarize

        Returns:
            TradeSummary: counts, estimated dollar total and top ticker
        """
        tickers = Counter(trade.ticker for trade in trades
                          if trade.ticker != NO_TICKER)
        top_ticker = tickers.most_common(1)[0][0] if tickers else "-"
        return TradeSummary(
            trade_count=len(trades),
            purchases=sum(t.trade_type == TradeType.PURCHASE for t in trades),
            sales=sum(t.trade_type == TradeType.SALE for t in trades),
            estimated_total=sum(trade.amount_mid for trade in trades),
            top_ticker=top_ticker,
            late_filings=sum(trade.is_late for trade in trades),
        )
