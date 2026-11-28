"""Twilio SMS implementation of the notifier interface."""

from __future__ import annotations

import requests

from models.user import User
from notifiers.notifier import Notifier


class SMSNotifier(Notifier):
    """send congressional trade alerts through Twilio SMS."""

    def __init__(
        self,
        account_sid: str,
        auth_token: str,
        from_number: str,
    ) -> None:
        """initialize Twilio configuration."""
        self.__account_sid = account_sid
        self.__auth_token = auth_token
        self.__from_number = from_number

    def send(
        self,
        user: User,
        message: str,
    ) -> bool:
        """send an SMS alert to a user."""
        if not user.phone:
            return False

        url = (
            "https://api.twilio.com/2010-04-01/"
            f"Accounts/{self.__account_sid}/"
            "Messages.json"
        )

        try:
            response = requests.post(
                url,
                data={
                    "To": user.phone,
                    "From": self.__from_number,
                    "Body": message,
                },
                auth=(
                    self.__account_sid,
                    self.__auth_token,
                ),
                timeout=10,
            )

            response.raise_for_status()

        except requests.RequestException:
            return False

        return True
