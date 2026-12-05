"""Tests for the domain models"""

import unittest
from datetime import date

from hypothesis import given, strategies as st

from congress_tracker.models import Chamber, Trade, TradeSummary, TradeType
from tests.helpers import make_trade


class TestChamber(unittest.TestCase):
    """Tests for Chamber"""

    def test_from_text_house(self) -> None:
        """House is recognized in any capitalization."""
        self.assertEqual(Chamber.from_text("House"), Chamber.HOUSE)

    def test_from_text_senate_with_spaces(self) -> None:
        """Surrounding spaces are ignored."""
        self.assertEqual(Chamber.from_text("  senate "), Chamber.SENATE)

    def test_from_text_unknown(self) -> None:
        """Anything else becomes UNKNOWN."""
        self.assertEqual(Chamber.from_text("parliament"), Chamber.UNKNOWN)

    @given(st.text())
    def test_from_text_always_returns_a_chamber(self, text: str) -> None:
        """No text can make the conversion fail."""
        self.assertIsInstance(Chamber.from_text(text), Chamber)


class TestTradeType(unittest.TestCase):
    """Tests for TradeType"""

    def test_purchase(self) -> None:
        """Purchase is recognized."""
        self.assertEqual(TradeType.from_text("Purchase"), TradeType.PURCHASE)

    def test_partial_sale(self) -> None:
        """Both full and partial sales count as SALE."""
        self.assertEqual(TradeType.from_text("Sale (Partial)"),
                         TradeType.SALE)
        self.assertEqual(TradeType.from_text("sale (full)"), TradeType.SALE)

    def test_exchange_is_other(self) -> None:
        """Types we do not list become OTHER."""
        self.assertEqual(TradeType.from_text("Exchange"), TradeType.OTHER)

    @given(st.text())
    def test_from_text_always_returns_a_type(self, text: str) -> None:
        """No text can make the conversion fail."""
        self.assertIsInstance(TradeType.from_text(text), TradeType)


class TestTrade(unittest.TestCase):
    """Tests for Trade"""

    def test_every_property_returns_constructor_value(self) -> None:
        """Each getter returns what was passed in."""
        trade = make_trade()
        self.assertEqual(trade.member_name, "Nancy Pelosi")
        self.assertEqual(trade.member_slug, "nancy-pelosi")
        self.assertEqual(trade.chamber, Chamber.HOUSE)
        self.assertEqual(trade.party, "D")
        self.assertEqual(trade.ticker, "UBER")
        self.assertEqual(trade.asset_description, "UBER Inc")
        self.assertEqual(trade.trade_type, TradeType.PURCHASE)
        self.assertEqual(trade.owner, "Spouse")
        self.assertEqual(trade.transaction_date, date(2026, 5, 29))
        self.assertEqual(trade.disclosure_date, date(2026, 6, 24))
        self.assertEqual(trade.amount_min, 500001)
        self.assertEqual(trade.amount_max, 1000000)
        self.assertEqual(trade.amount_label, "$500,001 - $1,000,000")
        self.assertTrue(trade.source_link.startswith("https://"))

    def test_calculated_properties(self) -> None:
        """Midpoint and days to disclose are calculated."""
        trade = make_trade()
        self.assertEqual(trade.amount_mid, 750000.5)
        self.assertEqual(trade.days_to_disclose, 26)
        self.assertFalse(trade.is_late)

    def test_is_late_after_45_days(self) -> None:
        """The deadline is exactly 45 days."""
        on_time = make_trade(transaction=date(2026, 1, 1),
                             disclosure=date(2026, 2, 15))
        late = make_trade(transaction=date(2026, 1, 1),
                          disclosure=date(2026, 2, 16))
        self.assertEqual(on_time.days_to_disclose, Trade.LATE_AFTER_DAYS)
        self.assertFalse(on_time.is_late)
        self.assertTrue(late.is_late)

    def test_midpoint_static_method(self) -> None:
        """midpoint works without a Trade object."""
        self.assertEqual(Trade.midpoint(0, 10), 5)
        self.assertEqual(Trade.midpoint(1, 2), 1.5)
        self.assertEqual(Trade.midpoint(7, 7), 7)

    @given(st.integers(0, 10**9), st.integers(0, 10**9))
    def test_midpoint_is_between_the_bounds(self, a: int, b: int) -> None:
        """The midpoint never leaves the range."""
        low, high = min(a, b), max(a, b)
        self.assertTrue(low <= Trade.midpoint(low, high) <= high)

    def test_equality_and_hash(self) -> None:
        """Equal trades compare equal and hash alike."""
        first = make_trade()
        second = make_trade()
        self.assertEqual(first, second)
        self.assertEqual(hash(first), hash(second))
        self.assertNotEqual(first, make_trade(ticker="NVDA"))
        self.assertNotEqual(first, "not a trade")
        self.assertEqual(len({first, second}), 1)

    def test_ordering_by_date_then_ticker(self) -> None:
        """sorted() works because of __lt__."""
        early = make_trade(transaction=date(2026, 1, 1))
        late = make_trade(transaction=date(2026, 3, 1))
        same_day_a = make_trade(ticker="AAA", transaction=date(2026, 2, 1))
        same_day_b = make_trade(ticker="BBB", transaction=date(2026, 2, 1))
        ordered = sorted([late, same_day_b, early, same_day_a])
        self.assertEqual(ordered, [early, same_day_a, same_day_b, late])

    def test_str_uses_a_verb(self) -> None:
        """The text says bought, sold or traded."""
        self.assertIn("bought UBER", str(make_trade()))
        self.assertIn("sold UBER",
                      str(make_trade(trade_type=TradeType.SALE)))
        self.assertIn("traded UBER",
                      str(make_trade(trade_type=TradeType.OTHER)))

    def test_repr(self) -> None:
        """The developer form names the member, ticker and date."""
        self.assertEqual(repr(make_trade()),
                         "Trade(nancy-pelosi, UBER, 2026-05-29)")


class TestTradeSummary(unittest.TestCase):
    """Tests for TradeSummary"""

    def test_fields_by_name(self) -> None:
        """The summary can be read by field name."""
        summary = TradeSummary(3, 2, 1, 1000.0, "UBER", 1)
        self.assertEqual(summary.trade_count, 3)
        self.assertEqual(summary.top_ticker, "UBER")
        self.assertEqual(summary.late_filings, 1)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
