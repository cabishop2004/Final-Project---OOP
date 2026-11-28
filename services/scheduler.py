"""poll congressional trade data and process subscriptions."""

from __future__ import annotations

from models.alert_match import AlertMatch
from services.alert_service import AlertService
from services.market_manager import MarketManager
from storage.subscription_repository import (
    SubscriptionRepository,
)
from storage.trade_repository import (
    TradeRepository,
)


class Scheduler:
    """coordinate congressional trade polling and alert matching."""

    def __init__(
        self,
        manager: MarketManager,
        repository: SubscriptionRepository,
        alert_service: AlertService,
        trade_repository: TradeRepository | None = None,
        interval_seconds: int = 900,
    ) -> None:
        """initialize scheduler dependencies."""
        if interval_seconds <= 0:
            raise ValueError(
                "interval_seconds must be greater than zero"
            )

        self.__manager = manager
        self.__repository = repository
        self.__alert_service = alert_service
        self.__trade_repository = trade_repository
        self.__interval_seconds = interval_seconds

    @property
    def interval_seconds(
        self,
    ) -> int:
        """return the polling interval."""
        return self.__interval_seconds

    def poll(
        self,
        user_id: int,
        limit: int = 50,
    ) -> list[AlertMatch]:
        """preview current trades against saved subscriptions."""
        trades = self.__manager.recent_trades(
            limit=limit
        )

        subscriptions = (
            self.__repository.list_for_user(
                user_id
            )
        )

        return self.__alert_service.process(
            trades,
            subscriptions,
        )

    def poll_new(
        self,
        user_id: int,
        limit: int = 50,
    ) -> list[AlertMatch]:
        """process only trades that have not been seen before."""
        trades = self.__manager.recent_trades(
            limit=limit
        )

        if self.__trade_repository is not None:
            trades = (
                self.__trade_repository.record_new(
                    trades
                )
            )

        subscriptions = (
            self.__repository.list_for_user(
                user_id
            )
        )

        return self.__alert_service.process(
            trades,
            subscriptions,
        )
