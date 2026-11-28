"""adapt CongressInvests responses into application models."""

from __future__ import annotations

from datetime import date
from typing import Any, Mapping

from models.trade import Trade, TradeType


class CongressAdapterError(ValueError):
    """indicate invalid congressional trade data."""


class CongressAdapter:
    """translate CongressInvests JSON into Trade objects."""

    @staticmethod
    def _text(
        payload: Mapping[str, Any],
        *keys: str,
    ) -> str:
        """return the first populated payload field as normalized text."""
        for key in keys:
            value = payload.get(key)

            if value not in (
                None,
                "",
            ):
                return str(value).strip()

        return ""

    @classmethod
    def _date(
        cls,
        payload: Mapping[str, Any],
        *keys: str,
    ) -> date | None:
        """convert the first populated API date field into a date."""
        value = cls._text(
            payload,
            *keys,
        )

        if not value:
            return None

        try:
            return date.fromisoformat(
                value[:10]
            )

        except ValueError as error:
            raise CongressAdapterError(
                f"invalid date value: {value}"
            ) from error

    @classmethod
    def adapt_trade(
        cls,
        payload: Mapping[str, Any],
    ) -> Trade:
        """convert one CongressInvests trade into an internal Trade."""
        politician = cls._text(
            payload,
            "member",
            "politician",
        )

        chamber = cls._text(
            payload,
            "chamber",
            "source",
        )

        ticker = cls._text(
            payload,
            "ticker",
            "symbol",
        ).upper()

        return Trade(
            symbol=ticker or "N/A",
            politician=politician or "Unknown",
            chamber=chamber or "Unknown",
            asset_description=cls._text(
                payload,
                "asset",
                "asset_description",
                "assetDescription",
            ),
            trade_type=TradeType.from_api(
                cls._text(
                    payload,
                    "trade_type",
                    "type",
                )
            ),
            amount_range=cls._text(
                payload,
                "amount",
                "amount_range",
            ),
            transaction_date=cls._date(
                payload,
                "transaction_date",
                "tx_date",
                "transactionDate",
            ),
            disclosure_date=cls._date(
                payload,
                "filing_date",
                "disclosed",
                "disclosure_date",
                "disclosureDate",
            ),
            owner=cls._text(
                payload,
                "owner",
            ),
            source_url=cls._text(
                payload,
                "api_url",
                "link",
                "source_url",
            ),
        )
