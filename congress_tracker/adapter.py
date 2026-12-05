"""Adapter that translates Tracefour JSON into the app's Trade objects"""

from datetime import date
from typing import Any

from congress_tracker.errors import DataFormatError
from congress_tracker.models import Chamber, Trade, TradeType

NO_TICKER = "N/A"  # shown when a filing has no stock ticker


class TradeAdapter:
    """Converts the third-party JSON shape into a list of Trade objects

    If the API changes, this is the only class that needs to change.
    """

    def adapt(self, raw: dict[str, Any]) -> list[Trade]:
        """Translate a whole member response into Trade objects

        Args:
            raw: the decoded JSON, like {"data": {"trades": [ {...}, ... ]}}

        Returns:
            list[Trade]: the trades in the app's own format

        Raises:
            DataFormatError: if the data is missing or malformed
        """
        try:
            raw_trades = raw["data"]["trades"]
            trades = [self.adapt_trade(item) for item in raw_trades]
        except (KeyError, TypeError) as error:
            raise DataFormatError(
                "The data service returned data in an unexpected format"
            ) from error
        return trades

    def adapt_trade(self, item: dict[str, Any]) -> Trade:
        """Translate one raw trade record into a Trade object

        Args:
            item: one entry of the trades list

        Returns:
            Trade: the trade in the app's own format

        Raises:
            DataFormatError: if a required field is missing or invalid
        """
        try:
            amount_min = int(item["amountMin"])
            amount_max = int(item["amountMax"])
            trade = Trade(
                member_name=str(item["memberName"]),
                member_slug=str(item["memberSlug"]),
                chamber=Chamber.from_text(str(item["chamber"])),
                party=str(item.get("party") or "?"),
                ticker=self.clean_ticker(item.get("ticker")),
                asset_description=str(item.get("assetDescription") or ""),
                trade_type=TradeType.from_text(str(item["type"])),
                owner=str(item.get("owner") or "Self"),
                transaction_date=date.fromisoformat(
                    str(item["transactionDate"])),
                disclosure_date=date.fromisoformat(
                    str(item["disclosureDate"])),
                amount_min=amount_min,
                amount_max=amount_max,
                amount_label=str(item.get("amountLabel")
                                 or f"${amount_min:,} - ${amount_max:,}"),
                source_link=str(item.get("sourceLink") or ""),
            )
        except (KeyError, TypeError, ValueError, AttributeError) as error:
            raise DataFormatError(
                "A trade record had missing or invalid fields"
            ) from error
        return trade

    @staticmethod
    def clean_ticker(value: object) -> str:
        """Tidy a ticker symbol from the service

        Args:
            value: the raw ticker, which may be None or blank

        Returns:
            str: the ticker in capitals, or NO_TICKER if there is none
        """
        text = str(value or "").strip().upper()
        if text in ("", "--"):  # House filings write -- for "no ticker"
            return NO_TICKER
        return text
