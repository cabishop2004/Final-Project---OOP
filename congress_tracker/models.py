"""Domain model: the objects the rest of the app works with"""

from datetime import date
from enum import Enum
from typing import NamedTuple


class Chamber(Enum):
    """Which chamber of Congress a member belongs to"""

    HOUSE = "house"
    SENATE = "senate"
    UNKNOWN = "unknown"

    @classmethod
    def from_text(cls, text: str) -> "Chamber":
        """Alternate constructor that reads the service's text

        Args:
            text: the chamber as the service wrote it, like "house"

        Returns:
            Chamber: the matching chamber (UNKNOWN if not recognized)
        """
        cleaned = text.strip().lower()
        for chamber in cls:
            if chamber.value == cleaned:
                return chamber
        return cls.UNKNOWN


class TradeType(Enum):
    """What kind of transaction a trade was"""

    PURCHASE = "purchase"
    SALE = "sale"
    OTHER = "other"

    @classmethod
    def from_text(cls, text: str) -> "TradeType":
        """Alternate constructor that reads the service's text

        Args:
            text: the type as filed, like "Purchase" or "Sale (Partial)"

        Returns:
            TradeType: PURCHASE, SALE, or OTHER for anything else
        """
        cleaned = text.strip().lower()
        if cleaned.startswith("purchase"):
            return cls.PURCHASE
        if cleaned.startswith("sale"):
            return cls.SALE
        return cls.OTHER


class TradeSummary(NamedTuple):
    """Totals calculated for a list of trades"""

    trade_count: int
    purchases: int
    sales: int
    estimated_total: float
    top_ticker: str
    late_filings: int


class Trade:
    """One disclosed stock transaction by a member of Congress

    A trade is a record of something that already happened, so every
    attribute is read-only (a getter, no setter).
    """

    # STOCK Act rule: trades must be reported within 45 days
    LATE_AFTER_DAYS = 45  # class attribute, shared by ALL trades

    def __init__(self, member_name: str, member_slug: str, chamber: Chamber,
                 party: str, ticker: str, asset_description: str,
                 trade_type: TradeType, owner: str, transaction_date: date,
                 disclosure_date: date, amount_min: int, amount_max: int,
                 amount_label: str, source_link: str) -> None:
        """Initialize a trade

        Args:
            member_name: full name of the member of Congress
            member_slug: kebab-case id used by the data service
            chamber: House or Senate
            party: party letter such as D or R
            ticker: stock ticker symbol
            asset_description: description of the asset
            trade_type: purchase, sale or other
            owner: who owns the asset
            transaction_date: day the trade happened
            disclosure_date: day the trade was disclosed
            amount_min: lower bound of the reported dollar range
            amount_max: upper bound of the reported dollar range
            amount_label: the dollar range exactly as it was filed
            source_link: link to the original filing
        """
        self._member_name = member_name
        self._member_slug = member_slug
        self._chamber = chamber
        self._party = party
        self._ticker = ticker
        self._asset_description = asset_description
        self._trade_type = trade_type
        self._owner = owner
        self._transaction_date = transaction_date
        self._disclosure_date = disclosure_date
        self._amount_min = amount_min
        self._amount_max = amount_max
        self._amount_label = amount_label
        self._source_link = source_link

    @property
    def member_name(self) -> str:
        """Get the full name of the member of Congress

        Returns:
            str: full name of the member of Congress
        """
        return self._member_name

    @property
    def member_slug(self) -> str:
        """Get the kebab-case id used by the data service

        Returns:
            str: kebab-case id used by the data service
        """
        return self._member_slug

    @property
    def chamber(self) -> Chamber:
        """Get the House or Senate

        Returns:
            Chamber: House or Senate
        """
        return self._chamber

    @property
    def party(self) -> str:
        """Get the party letter such as D or R

        Returns:
            str: party letter such as D or R
        """
        return self._party

    @property
    def ticker(self) -> str:
        """Get the stock ticker symbol (N/A when there is none)

        Returns:
            str: stock ticker symbol (N/A when there is none)
        """
        return self._ticker

    @property
    def asset_description(self) -> str:
        """Get the description of the asset

        Returns:
            str: description of the asset
        """
        return self._asset_description

    @property
    def trade_type(self) -> TradeType:
        """Get the purchase, sale or other

        Returns:
            TradeType: purchase, sale or other
        """
        return self._trade_type

    @property
    def owner(self) -> str:
        """Get the who owns the asset (Self, Spouse, Joint...)

        Returns:
            str: who owns the asset (Self, Spouse, Joint...)
        """
        return self._owner

    @property
    def transaction_date(self) -> date:
        """Get the day the trade happened

        Returns:
            date: day the trade happened
        """
        return self._transaction_date

    @property
    def disclosure_date(self) -> date:
        """Get the day the trade was disclosed

        Returns:
            date: day the trade was disclosed
        """
        return self._disclosure_date

    @property
    def amount_min(self) -> int:
        """Get the lower bound of the reported dollar range

        Returns:
            int: lower bound of the reported dollar range
        """
        return self._amount_min

    @property
    def amount_max(self) -> int:
        """Get the upper bound of the reported dollar range

        Returns:
            int: upper bound of the reported dollar range
        """
        return self._amount_max

    @property
    def amount_label(self) -> str:
        """Get the the dollar range exactly as it was filed

        Returns:
            str: the dollar range exactly as it was filed
        """
        return self._amount_label

    @property
    def source_link(self) -> str:
        """Get the link to the original filing

        Returns:
            str: link to the original filing
        """
        return self._source_link

    @property
    def amount_mid(self) -> float:
        """Get the middle of the reported dollar range (calculated)

        Returns:
            float: the midpoint, used for sorting and totals only
        """
        return self.midpoint(self._amount_min, self._amount_max)

    @property
    def days_to_disclose(self) -> int:
        """Get how many days passed between the trade and its disclosure

        Returns:
            int: number of days (calculated)
        """
        return (self._disclosure_date - self._transaction_date).days

    @property
    def is_late(self) -> bool:
        """Check whether the trade was disclosed after the legal deadline

        Returns:
            bool: True if more than LATE_AFTER_DAYS days passed
        """
        return self.days_to_disclose > self.LATE_AFTER_DAYS

    @staticmethod
    def midpoint(low: int, high: int) -> float:
        """Find the middle of a dollar range

        Args:
            low: lower bound
            high: upper bound

        Returns:
            float: the value halfway between the two
        """
        return (low + high) / 2

    def _key(self) -> tuple[str, str, TradeType, str, date, int, int]:
        """Build the values that identify a trade

        Returns:
            tuple: member, ticker, type, owner, date and amount range
        """
        return (self._member_slug, self._ticker, self._trade_type,
                self._owner, self._transaction_date, self._amount_min,
                self._amount_max)

    def __eq__(self, other: object) -> bool:
        """Two trades are equal when their identifying values match

        Args:
            other: the object to compare with

        Returns:
            bool: True if equal (NotImplemented if other is not a Trade)
        """
        if not isinstance(other, Trade):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        """Hash that stays consistent with __eq__

        Returns:
            int: hash of the identifying values
        """
        return hash(self._key())

    def __lt__(self, other: "Trade") -> bool:
        """Order trades by date, then by ticker, so sorted() works

        Args:
            other: the trade to compare with

        Returns:
            bool: True if this trade comes first
        """
        mine = (self._transaction_date, self._ticker)
        theirs = (other._transaction_date, other._ticker)
        return mine < theirs

    def __str__(self) -> str:
        """Readable form of the trade

        Returns:
            str: text like 'Nancy Pelosi bought UBER on 2026-05-29'
        """
        verb = {TradeType.PURCHASE: "bought", TradeType.SALE: "sold"}.get(
            self._trade_type, "traded")
        return (f"{self._member_name} {verb} {self._ticker} "
                f"on {self._transaction_date.isoformat()}")

    def __repr__(self) -> str:
        """Developer-friendly form of the trade

        Returns:
            str: text like 'Trade(nancy-pelosi, UBER, 2026-05-29)'
        """
        return (f"Trade({self._member_slug}, {self._ticker}, "
                f"{self._transaction_date.isoformat()})")
