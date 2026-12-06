"""Tests for the sort and filter strategies"""

import unittest
from datetime import date

from hypothesis import given, strategies as st

from congress_tracker.models import Trade, TradeType
from congress_tracker.strategies import (AllTradesFilter, ByAmountStrategy,
                                         ByDateStrategy, ByTickerStrategy,
                                         FilterStrategy, LateFilingFilter,
                                         MinAmountFilter, SortStrategy,
                                         TradeTypeFilter)
from tests.helpers import TRADES, make_trade


def sample_trades() -> list[Trade]:
    """Build a small, mixed list of trades

    Returns:
        list[Trade]: four trades with different dates, types and amounts
    """
    return [
        make_trade(ticker="CCC", transaction=date(2026, 1, 10),
                   disclosure=date(2026, 1, 20), amount_min=1,
                   amount_max=1000),
        make_trade(ticker="AAA", transaction=date(2026, 3, 10),
                   disclosure=date(2026, 6, 20), amount_min=100001,
                   amount_max=250000, trade_type=TradeType.SALE),
        make_trade(ticker="BBB", transaction=date(2026, 2, 10),
                   disclosure=date(2026, 2, 20), amount_min=15001,
                   amount_max=50000, trade_type=TradeType.OTHER),
        make_trade(ticker="DDD", transaction=date(2026, 4, 10),
                   disclosure=date(2026, 4, 25), amount_min=50001,
                   amount_max=100000),
    ]


def tickers(trades: list[Trade]) -> list[str]:
    """List the ticker symbols of some trades

    Args:
        trades: the trades

    Returns:
        list[str]: their tickers, in order
    """
    return [trade.ticker for trade in trades]


class TestSortStrategies(unittest.TestCase):
    """Tests for the SortStrategy classes"""

    def test_cannot_instantiate_abstract_base(self) -> None:
        """The abstract base class cannot be used directly."""
        with self.assertRaises(TypeError):
            SortStrategy()  # type: ignore[abstract]

    def test_by_date_newest_first(self) -> None:
        """The most recent trade comes first."""
        result = ByDateStrategy().sort(sample_trades())
        self.assertEqual(tickers(result), ["DDD", "AAA", "BBB", "CCC"])

    def test_by_amount_largest_first(self) -> None:
        """The biggest dollar range comes first."""
        result = ByAmountStrategy().sort(sample_trades())
        self.assertEqual(tickers(result), ["AAA", "DDD", "BBB", "CCC"])

    def test_by_ticker_alphabetical(self) -> None:
        """Trades are ordered A to Z."""
        result = ByTickerStrategy().sort(sample_trades())
        self.assertEqual(tickers(result), ["AAA", "BBB", "CCC", "DDD"])

    def test_names_are_class_attributes(self) -> None:
        """Each strategy has its own label."""
        names = {ByDateStrategy().name, ByAmountStrategy().name,
                 ByTickerStrategy().name}
        self.assertEqual(len(names), 3)

    def test_empty_list(self) -> None:
        """Sorting nothing gives nothing."""
        for strategy in (ByDateStrategy(), ByAmountStrategy(),
                         ByTickerStrategy()):
            self.assertEqual(strategy.sort([]), [])

    def test_sort_does_not_change_the_input(self) -> None:
        """The original list keeps its order."""
        trades = sample_trades()
        before = tickers(trades)
        ByDateStrategy().sort(trades)
        self.assertEqual(tickers(trades), before)

    @given(st.lists(TRADES, max_size=20))
    def test_every_strategy_keeps_all_trades_in_order(
            self, trades: list[Trade]) -> None:
        """Sorting only reorders, and the order is correct."""
        by_date = ByDateStrategy().sort(trades)
        by_amount = ByAmountStrategy().sort(trades)
        by_ticker = ByTickerStrategy().sort(trades)
        for result in (by_date, by_amount, by_ticker):
            self.assertEqual(len(result), len(trades))
        dates = [t.transaction_date for t in by_date]
        self.assertEqual(dates, sorted(dates, reverse=True))
        amounts = [t.amount_mid for t in by_amount]
        self.assertEqual(amounts, sorted(amounts, reverse=True))
        symbols = tickers(by_ticker)
        self.assertEqual(symbols, sorted(symbols))


class TestFilterStrategies(unittest.TestCase):
    """Tests for the FilterStrategy classes"""

    def test_cannot_instantiate_abstract_base(self) -> None:
        """The abstract base class cannot be used directly."""
        with self.assertRaises(TypeError):
            FilterStrategy()  # type: ignore[abstract]

    def test_all_trades_keeps_everything(self) -> None:
        """Nothing is removed."""
        trades = sample_trades()
        self.assertEqual(AllTradesFilter().apply(trades), trades)
        self.assertEqual(AllTradesFilter().name, "all trades")

    def test_trade_type_filter(self) -> None:
        """Only the chosen type is kept, and the name says which."""
        purchases = TradeTypeFilter(TradeType.PURCHASE)
        sales = TradeTypeFilter(TradeType.SALE)
        self.assertEqual(tickers(purchases.apply(sample_trades())),
                         ["CCC", "DDD"])
        self.assertEqual(tickers(sales.apply(sample_trades())), ["AAA"])
        self.assertEqual(purchases.name, "purchase only")

    def test_min_amount_filter(self) -> None:
        """Only trades whose range reaches the minimum are kept."""
        big = MinAmountFilter(100_000)
        self.assertEqual(tickers(big.apply(sample_trades())), ["AAA"])
        self.assertIn("$100,000", big.name)

    def test_min_amount_setter(self) -> None:
        """The minimum can change, but never below zero."""
        filter_ = MinAmountFilter(10)
        filter_.minimum = 500
        self.assertEqual(filter_.minimum, 500)
        with self.assertRaises(ValueError):
            filter_.minimum = -1
        with self.assertRaises(ValueError):
            MinAmountFilter(-5)

    def test_late_filing_filter(self) -> None:
        """Only trades disclosed after 45 days are kept."""
        late = LateFilingFilter()
        self.assertEqual(tickers(late.apply(sample_trades())), ["AAA"])
        self.assertEqual(late.name, "late disclosures")

    @given(st.lists(TRADES, max_size=20), st.integers(0, 3_000_000))
    def test_apply_returns_only_matching_trades(
            self, trades: list[Trade], minimum: int) -> None:
        """Every kept trade passes the filter, and none are invented."""
        kept = MinAmountFilter(minimum).apply(trades)
        self.assertTrue(len(kept) <= len(trades))
        for trade in kept:
            self.assertIn(trade, trades)
            self.assertTrue(trade.amount_mid >= minimum)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
