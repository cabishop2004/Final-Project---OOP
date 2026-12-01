"""Strategy pattern: interchangeable ways to sort and filter trades"""

from abc import ABC, abstractmethod

from congress_tracker.models import Trade, TradeType


class SortStrategy(ABC):
    """Abstract base class for the different ways to order trades"""

    NAME = "base"  # class attribute, each subclass sets its own

    @property
    def name(self) -> str:
        """Get the label shown in the interface

        Returns:
            str: a short description of the ordering
        """
        return self.NAME

    @abstractmethod
    def sort(self, trades: list[Trade]) -> list[Trade]:
        """Order a list of trades

        Args:
            trades: the trades to order (left unchanged)

        Returns:
            list[Trade]: a new, ordered list
        """


class ByDateStrategy(SortStrategy):
    """Newest trades first"""

    NAME = "newest first"

    def sort(self, trades: list[Trade]) -> list[Trade]:
        """Order by transaction date, newest first

        Args:
            trades: the trades to order

        Returns:
            list[Trade]: a new, ordered list
        """
        return sorted(trades, key=lambda trade: trade.transaction_date,
                      reverse=True)


class ByAmountStrategy(SortStrategy):
    """Biggest trades first"""

    NAME = "largest amount first"

    def sort(self, trades: list[Trade]) -> list[Trade]:
        """Order by the middle of the dollar range, largest first

        Args:
            trades: the trades to order

        Returns:
            list[Trade]: a new, ordered list
        """
        return sorted(trades, key=lambda trade: trade.amount_mid,
                      reverse=True)


class ByTickerStrategy(SortStrategy):
    """Alphabetical by ticker symbol"""

    NAME = "ticker A-Z"

    def sort(self, trades: list[Trade]) -> list[Trade]:
        """Order by ticker, then by date

        Args:
            trades: the trades to order

        Returns:
            list[Trade]: a new, ordered list
        """
        return sorted(trades, key=lambda trade: (trade.ticker,
                                                 trade.transaction_date))


class FilterStrategy(ABC):
    """Abstract base class for the different ways to select trades"""

    NAME = "base"  # class attribute, each subclass sets its own

    @property
    def name(self) -> str:
        """Get the label shown in the interface

        Returns:
            str: a short description of the filter
        """
        return self.NAME

    @abstractmethod
    def matches(self, trade: Trade) -> bool:
        """Decide whether one trade passes the filter

        Args:
            trade: the trade to test

        Returns:
            bool: True if the trade should be kept
        """

    def apply(self, trades: list[Trade]) -> list[Trade]:
        """Keep only the trades that match (the same for every filter)

        Args:
            trades: the trades to test (left unchanged)

        Returns:
            list[Trade]: a new list of the matching trades
        """
        return [trade for trade in trades if self.matches(trade)]


class AllTradesFilter(FilterStrategy):
    """Keeps every trade"""

    NAME = "all trades"

    def matches(self, trade: Trade) -> bool:
        """Accept any trade

        Args:
            trade: the trade to test

        Returns:
            bool: always True
        """
        return True


class TradeTypeFilter(FilterStrategy):
    """Keeps only purchases, or only sales"""

    def __init__(self, trade_type: TradeType) -> None:
        """Initialize the filter

        Args:
            trade_type: the kind of trade to keep
        """
        self._trade_type = trade_type

    @property
    def name(self) -> str:
        """Get the label shown in the interface

        Returns:
            str: text like "purchase only"
        """
        return f"{self._trade_type.value} only"

    def matches(self, trade: Trade) -> bool:
        """Accept trades of the chosen type

        Args:
            trade: the trade to test

        Returns:
            bool: True if the trade has the chosen type
        """
        return trade.trade_type == self._trade_type


class MinAmountFilter(FilterStrategy):
    """Keeps only trades above a dollar amount"""

    def __init__(self, minimum: int) -> None:
        """Initialize the filter

        Args:
            minimum: smallest accepted middle-of-range amount in dollars

        Raises:
            ValueError: if minimum is negative
        """
        self._minimum = 0
        self.minimum = minimum  # goes through the setter, so it is checked

    @property
    def minimum(self) -> int:
        """Get the smallest accepted amount

        Returns:
            int: dollars
        """
        return self._minimum

    @minimum.setter
    def minimum(self, value: int) -> None:
        """Change the smallest accepted amount

        Args:
            value: dollars, zero or more

        Raises:
            ValueError: if value is negative
        """
        if value < 0:
            raise ValueError("The minimum amount cannot be negative")
        self._minimum = value

    @property
    def name(self) -> str:
        """Get the label shown in the interface

        Returns:
            str: text like "amount of $100,000 or more"
        """
        return f"amount of ${self._minimum:,} or more"

    def matches(self, trade: Trade) -> bool:
        """Accept trades whose range is large enough

        Args:
            trade: the trade to test

        Returns:
            bool: True if the middle of the range reaches the minimum
        """
        return trade.amount_mid >= self._minimum


class LateFilingFilter(FilterStrategy):
    """Keeps only trades disclosed after the 45 day deadline"""

    NAME = "late disclosures"

    def matches(self, trade: Trade) -> bool:
        """Accept trades that were disclosed late

        Args:
            trade: the trade to test

        Returns:
            bool: True if the trade is late
        """
        return trade.is_late
