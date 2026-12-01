"""Shared helpers for the test modules (not a test module itself)"""

from datetime import date
from typing import Any

from hypothesis import strategies as st

from congress_tracker.client import TracefourClient
from congress_tracker.errors import NetworkError
from congress_tracker.models import Chamber, Trade, TradeType


def make_trade(ticker: str = "UBER",
               trade_type: TradeType = TradeType.PURCHASE,
               transaction: date = date(2026, 5, 29),
               disclosure: date = date(2026, 6, 24),
               amount_min: int = 500001, amount_max: int = 1000000,
               owner: str = "Spouse", slug: str = "nancy-pelosi",
               name: str = "Nancy Pelosi") -> Trade:
    """Build a Trade with sensible defaults

    Args:
        ticker: stock ticker symbol
        trade_type: purchase, sale or other
        transaction: day the trade happened
        disclosure: day the trade was disclosed
        amount_min: lower bound of the dollar range
        amount_max: upper bound of the dollar range
        owner: who owns the asset
        slug: member id
        name: member name

    Returns:
        Trade: a trade with the given values
    """
    return Trade(name, slug, Chamber.HOUSE, "D", ticker, f"{ticker} Inc",
                 trade_type, owner, transaction, disclosure, amount_min,
                 amount_max, f"${amount_min:,} - ${amount_max:,}",
                 "https://example.com/filing.pdf")


def make_raw_trade(**overrides: Any) -> dict[str, Any]:
    """Build one raw trade record shaped like the real API's

    Args:
        **overrides: fields to replace, using the API's field names

    Returns:
        dict: a fake decoded trade record
    """
    record: dict[str, Any] = {
        "filingId": "nancy-pelosi|UBER|2026-05-29|Purchase",
        "memberSlug": "nancy-pelosi",
        "memberName": "Nancy Pelosi",
        "chamber": "house",
        "district": "CA11",
        "party": "D",
        "ticker": "UBER",
        "assetDescription": "Uber Technologies Inc",
        "assetType": "Stock Option",
        "type": "Purchase",
        "owner": "Spouse",
        "transactionDate": "2026-05-29",
        "disclosureDate": "2026-06-24",
        "amountLabel": "$500,001 - $1,000,000",
        "amountMin": 500001,
        "amountMax": 1000000,
        "amountMid": 750001,
        "sourceLink": "https://example.com/filing.pdf",
        "ingestedAt": "2026-06-24T18:58:56.037Z",
    }
    record.update(overrides)
    return record


def make_raw_response(*records: dict[str, Any]) -> dict[str, Any]:
    """Wrap raw trade records in the API's envelope

    Args:
        *records: raw trade records

    Returns:
        dict: a fake decoded member response
    """
    return {"data": {"trades": list(records)},
            "meta": {"attribution": {"page": "https://tracefour.com"}}}


class FakeClient(TracefourClient):
    """A client that never touches the network

    It is a subclass of the real client, so it also has the real
    is_valid_slug and build_url methods.
    """

    def __init__(self, responses: dict[str, dict[str, Any]]) -> None:
        """Initialize the fake

        Args:
            responses: member id -> the JSON to hand back
        """
        self.responses = dict(responses)  # copy, so tests cannot leak
        self.calls: list[str] = []
        self.fail = False

    def fetch_member(self, slug: str) -> dict[str, Any]:
        """Hand back canned JSON and remember the call

        Args:
            slug: a member id

        Returns:
            dict: the canned response

        Raises:
            NetworkError: if fail is set or the member is unknown
        """
        self.calls.append(slug)
        if self.fail or slug not in self.responses:
            raise NetworkError("No trades were found for that member")
        return self.responses[slug]


TRADES = st.builds(
    make_trade,
    ticker=st.text(alphabet="ABCDEFGHIJ", min_size=1, max_size=4),
    trade_type=st.sampled_from(list(TradeType)),
    transaction=st.dates(min_value=date(2020, 1, 1),
                         max_value=date(2026, 1, 1)),
    disclosure=st.dates(min_value=date(2026, 1, 2),
                        max_value=date(2026, 12, 31)),
    amount_min=st.integers(min_value=1, max_value=500_000),
    amount_max=st.integers(min_value=500_001, max_value=5_000_000),
)
