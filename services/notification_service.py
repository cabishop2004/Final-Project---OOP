"""dispatch matched trade alerts through notifier implementations."""

from __future__ import annotations

from models.alert_match import AlertMatch
from models.user import User
from notifiers.notifier import Notifier


class NotificationService:
    """choose notifier implementations by subscription channel."""

    def __init__(
        self,
    ) -> None:
        """initialize an empty notifier registry."""
        self.__notifiers: dict[
            str,
            Notifier,
        ] = {}

    @property
    def channels(
        self,
    ) -> tuple[str, ...]:
        """return registered notification channels."""
        return tuple(
            sorted(
                self.__notifiers
            )
        )

    def register(
        self,
        channel: str,
        notifier: Notifier,
    ) -> None:
        """register a notifier for one channel."""
        normalized = (
            channel.strip().lower()
        )

        if not normalized:
            raise ValueError(
                "channel cannot be empty"
            )

        self.__notifiers[
            normalized
        ] = notifier

    def send(
        self,
        match: AlertMatch,
        user: User,
    ) -> bool:
        """send one matched alert through its configured channel."""
        channel = (
            match.subscription.channel
            .strip()
            .lower()
        )

        notifier = self.__notifiers.get(
            channel
        )

        if notifier is None:
            return False

        return notifier.send(
            user,
            match.message,
        )

    def send_all(
        self,
        matches: list[AlertMatch],
        user: User,
    ) -> tuple[int, int]:
        """send all matches and return attempted and successful counts."""
        attempted = len(
            matches
        )

        successful = sum(
            self.send(
                match,
                user,
            )
            for match in matches
        )

        return (
            attempted,
            successful,
        )
