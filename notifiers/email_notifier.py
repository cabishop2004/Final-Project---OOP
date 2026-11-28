"""SMTP email implementation of the notifier interface."""

from __future__ import annotations

import smtplib
from email.message import EmailMessage

from models.user import User
from notifiers.notifier import Notifier


class EmailNotifier(Notifier):
    """send congressional trade alerts through SMTP."""

    def __init__(
        self,
        smtp_host: str,
        smtp_port: int,
        sender: str,
        username: str = "",
        password: str = "",
        use_tls: bool = True,
    ) -> None:
        """initialize SMTP configuration."""
        self.__smtp_host = smtp_host
        self.__smtp_port = smtp_port
        self.__sender = sender
        self.__username = username
        self.__password = password
        self.__use_tls = use_tls

    def send(
        self,
        user: User,
        message: str,
    ) -> bool:
        """send an email alert to a user."""
        if not user.email:
            return False

        email = EmailMessage()

        email["Subject"] = (
            "Congressional Stock Trade Alert"
        )

        email["From"] = self.__sender
        email["To"] = user.email

        email.set_content(
            message
        )

        try:
            with smtplib.SMTP(
                self.__smtp_host,
                self.__smtp_port,
                timeout=10,
            ) as smtp:
                if self.__use_tls:
                    smtp.starttls()

                if self.__username:
                    smtp.login(
                        self.__username,
                        self.__password,
                    )

                smtp.send_message(
                    email
                )

        except (
            OSError,
            smtplib.SMTPException,
        ):
            return False

        return True
