"""Tests for the Tracefour adapter"""

import unittest
from typing import Any

from hypothesis import given, strategies as st

from congress_tracker.adapter import NO_TICKER, TradeAdapter
from congress_tracker.errors import CongressAPIError, DataFormatError
from congress_tracker.models import Chamber, TradeType
from tests.helpers import make_raw_response, make_raw_trade


class TestTradeAdapter(unittest.TestCase):
    """Tests for TradeAdapter"""

    def setUp(self) -> None:
        """Create an adapter for each test."""
        self.adapter = TradeAdapter()

    def test_adapt_translates_real_shape(self) -> None:
        """A normal response becomes a list of Trade objects."""
        trades = self.adapter.adapt(make_raw_response(make_raw_trade()))
        self.assertEqual(len(trades), 1)
        self.assertEqual(trades[0].ticker, "UBER")
        self.assertEqual(trades[0].chamber, Chamber.HOUSE)
        self.assertEqual(trades[0].trade_type, TradeType.PURCHASE)
        self.assertEqual(trades[0].amount_max, 1000000)

    def test_adapt_empty_list(self) -> None:
        """A member with no trades gives an empty list."""
        self.assertEqual(self.adapter.adapt(make_raw_response()), [])

    def test_adapt_several_trades(self) -> None:
        """Every record is translated, in order."""
        raw = make_raw_response(make_raw_trade(ticker="AAA"),
                                make_raw_trade(ticker="BBB", type="Sale"))
        trades = self.adapter.adapt(raw)
        self.assertEqual([t.ticker for t in trades], ["AAA", "BBB"])
        self.assertEqual(trades[1].trade_type, TradeType.SALE)

    def test_adapt_bad_envelope_raises(self) -> None:
        """A response without data.trades is rejected."""
        bad_responses: list[dict[str, Any]] = [
            {}, {"data": {}}, {"data": []}, {"data": {"trades": 5}}]
        for bad in bad_responses:
            with self.assertRaises(DataFormatError):
                self.adapter.adapt(bad)

    def test_adapt_bad_record_raises(self) -> None:
        """One broken record makes the whole response fail."""
        raw = make_raw_response(make_raw_trade(), {"memberName": "x"})
        with self.assertRaises(DataFormatError):
            self.adapter.adapt(raw)

    def test_adapt_trade_defaults_for_optional_fields(self) -> None:
        """Missing optional fields get sensible defaults."""
        record = make_raw_trade()
        for key in ("party", "ticker", "assetDescription", "owner",
                    "amountLabel", "sourceLink"):
            del record[key]
        trade = self.adapter.adapt_trade(record)
        self.assertEqual(trade.party, "?")
        self.assertEqual(trade.ticker, NO_TICKER)
        self.assertEqual(trade.owner, "Self")
        self.assertEqual(trade.amount_label, "$500,001 - $1,000,000")

    def test_adapt_trade_invalid_values_raise(self) -> None:
        """Bad dates and amounts are reported as DataFormatError."""
        for bad in (make_raw_trade(transactionDate="yesterday"),
                    make_raw_trade(amountMin="lots"),
                    make_raw_trade(disclosureDate=None)):
            with self.assertRaises(DataFormatError):
                self.adapter.adapt_trade(bad)

    def test_errors_are_congress_api_errors(self) -> None:
        """The UI can catch every adapter error with one type."""
        with self.assertRaises(CongressAPIError):
            self.adapter.adapt({})

    def test_clean_ticker(self) -> None:
        """Tickers are tidied; blanks become N/A."""
        self.assertEqual(TradeAdapter.clean_ticker(" nvda "), "NVDA")
        self.assertEqual(TradeAdapter.clean_ticker(None), NO_TICKER)
        self.assertEqual(TradeAdapter.clean_ticker("--"), NO_TICKER)
        self.assertEqual(TradeAdapter.clean_ticker(""), NO_TICKER)

    @given(st.text(alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZ", min_size=1,
                   max_size=5),
           st.integers(0, 10**6), st.integers(0, 10**6))
    def test_adapt_trade_keeps_values(self, ticker: str, low: int,
                                      extra: int) -> None:
        """Generated records keep their ticker and amounts."""
        record = make_raw_trade(ticker=ticker, amountMin=low,
                                amountMax=low + extra)
        trade = self.adapter.adapt_trade(record)
        self.assertEqual(trade.ticker, ticker)
        self.assertEqual(trade.amount_min, low)
        self.assertEqual(trade.amount_max, low + extra)

    @given(st.text())
    def test_clean_ticker_never_fails(self, text: str) -> None:
        """Any text gives a non-empty, upper-case ticker."""
        cleaned = TradeAdapter.clean_ticker(text)
        self.assertTrue(cleaned)
        self.assertEqual(cleaned, cleaned.upper())


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
