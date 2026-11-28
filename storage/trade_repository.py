"""SQLite persistence for detecting previously processed trades."""

from __future__ import annotations

import hashlib
import sqlite3
from pathlib import Path

from models.trade import Trade


class TradeRepository:
    """track processed congressional trades using SQLite."""

    def __init__(
        self,
        database_path: str | Path,
    ) -> None:
        """initialize trade persistence."""
        self.__database_path = Path(
            database_path
        )

        self.__database_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.__initialize()

    @property
    def database_path(self) -> Path:
        """return the configured database path."""
        return self.__database_path

    def __connect(
        self,
    ) -> sqlite3.Connection:
        """create a SQLite connection."""
        return sqlite3.connect(
            self.__database_path
        )

    def __initialize(
        self,
    ) -> None:
        """create the processed trade table."""
        with self.__connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS processed_trades (
                    fingerprint TEXT PRIMARY KEY,
                    processed_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

    @staticmethod
    def fingerprint(
        trade: Trade,
    ) -> str:
        """create a stable fingerprint for one trade."""
        transaction_date = (
            trade.transaction_date.isoformat()
            if trade.transaction_date
            else ""
        )

        disclosure_date = (
            trade.disclosure_date.isoformat()
            if trade.disclosure_date
            else ""
        )

        raw = "|".join(
            [
                trade.politician.casefold(),
                trade.chamber.casefold(),
                trade.symbol.upper(),
                trade.trade_type.value,
                trade.amount_range,
                transaction_date,
                disclosure_date,
                trade.source_url,
            ]
        )

        return hashlib.sha256(
            raw.encode("utf-8")
        ).hexdigest()

    def is_seen(
        self,
        trade: Trade,
    ) -> bool:
        """return whether a trade was already processed."""
        fingerprint = self.fingerprint(
            trade
        )

        with self.__connect() as connection:
            row = connection.execute(
                """
                SELECT 1
                FROM processed_trades
                WHERE fingerprint = ?
                """,
                (fingerprint,),
            ).fetchone()

        return row is not None

    def record_new(
        self,
        trades: list[Trade],
    ) -> list[Trade]:
        """record and return only previously unseen trades."""
        new_trades: list[Trade] = []

        with self.__connect() as connection:
            for trade in trades:
                fingerprint = self.fingerprint(
                    trade
                )

                cursor = connection.execute(
                    """
                    INSERT OR IGNORE INTO processed_trades (
                        fingerprint
                    )
                    VALUES (?)
                    """,
                    (fingerprint,),
                )

                if cursor.rowcount > 0:
                    new_trades.append(
                        trade
                    )

        return new_trades

    def count(
        self,
    ) -> int:
        """return the number of processed trades."""
        with self.__connect() as connection:
            row = connection.execute(
                """
                SELECT COUNT(*)
                FROM processed_trades
                """
            ).fetchone()

        if row is None:
            return 0

        return int(
            row[0]
        )
