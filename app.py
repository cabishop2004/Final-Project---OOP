"""Flask frontend for the Congressional Stock Trade Tracker."""

from __future__ import annotations

import os
from datetime import date
from pathlib import Path

from dotenv import load_dotenv
from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from models.alert_match import AlertMatch
from models.politician import Politician
from models.subscription import Subscription
from models.trade import Trade, TradeType
from models.user import User
from notifiers.console_notifier import (
    ConsoleNotifier,
)
from notifiers.email_notifier import (
    EmailNotifier,
)
from notifiers.sms_notifier import (
    SMSNotifier,
)
from providers.data_provider import (
    DataProviderError,
)
from services.alert_service import (
    AlertService,
)
from services.market_manager import (
    MarketManager,
)
from services.notification_service import (
    NotificationService,
)
from services.scheduler import Scheduler
from storage.subscription_repository import (
    SubscriptionRepository,
)
from storage.trade_repository import (
    TradeRepository,
)


load_dotenv()

DATABASE_PATH = Path(
    os.getenv(
        "TRACKER_DB_PATH",
        "data/tracker.db",
    )
)

DEMO_USER = User(
    user_id=1,
    name="Demo User",
    email=os.getenv(
        "DEMO_EMAIL",
        "",
    ).strip(),
    phone=os.getenv(
        "DEMO_PHONE",
        "",
    ).strip(),
)

app = Flask(__name__)

app.secret_key = os.getenv(
    "FLASK_SECRET_KEY",
    "development-secret",
)


def quote_api_key() -> str:
    """return the configured Twelve Data API key."""
    return os.getenv(
        "TWELVE_DATA_API_KEY",
        "",
    ).strip()


def market_manager() -> MarketManager:
    """return the singleton market manager."""
    return MarketManager.instance(
        quote_api_key()
    )


def subscription_repository() -> SubscriptionRepository:
    """return the subscription repository."""
    return SubscriptionRepository(
        DATABASE_PATH
    )


def trade_repository() -> TradeRepository:
    """return the processed trade repository."""
    return TradeRepository(
        DATABASE_PATH
    )


def scheduler() -> Scheduler:
    """create the polling service."""
    return Scheduler(
        manager=market_manager(),
        repository=subscription_repository(),
        alert_service=AlertService(),
        trade_repository=trade_repository(),
    )


def notification_service() -> NotificationService:
    """create available notification channels."""
    service = NotificationService()

    service.register(
        "web",
        ConsoleNotifier(),
    )

    smtp_host = os.getenv(
        "SMTP_HOST",
        "",
    ).strip()

    smtp_sender = os.getenv(
        "SMTP_SENDER",
        "",
    ).strip()

    if (
        smtp_host
        and smtp_sender
    ):
        service.register(
            "email",
            EmailNotifier(
                smtp_host=smtp_host,
                smtp_port=int(
                    os.getenv(
                        "SMTP_PORT",
                        "587",
                    )
                ),
                sender=smtp_sender,
                username=os.getenv(
                    "SMTP_USERNAME",
                    "",
                ).strip(),
                password=os.getenv(
                    "SMTP_PASSWORD",
                    "",
                ),
                use_tls=(
                    os.getenv(
                        "SMTP_USE_TLS",
                        "true",
                    ).lower()
                    == "true"
                ),
            ),
        )

    twilio_sid = os.getenv(
        "TWILIO_ACCOUNT_SID",
        "",
    ).strip()

    twilio_token = os.getenv(
        "TWILIO_AUTH_TOKEN",
        "",
    ).strip()

    twilio_number = os.getenv(
        "TWILIO_FROM_NUMBER",
        "",
    ).strip()

    if (
        twilio_sid
        and twilio_token
        and twilio_number
    ):
        service.register(
            "sms",
            SMSNotifier(
                account_sid=twilio_sid,
                auth_token=twilio_token,
                from_number=twilio_number,
            ),
        )

    return service


@app.template_filter(
    "display_date"
)
def display_date(
    value: date | None,
) -> str:
    """format a date for display."""
    if value is None:
        return "Unknown"

    return value.strftime(
        "%b %d, %Y"
    )


@app.template_filter(
    "money"
)
def money(
    value: float | int,
) -> str:
    """format a numeric value as currency."""
    return f"${value:,.2f}"


@app.template_filter(
    "compact_number"
)
def compact_number(
    value: int,
) -> str:
    """format a large integer."""
    if value >= 1_000_000_000_000:
        return (
            f"{value / 1_000_000_000_000:.2f}T"
        )

    if value >= 1_000_000_000:
        return (
            f"{value / 1_000_000_000:.2f}B"
        )

    if value >= 1_000_000:
        return (
            f"{value / 1_000_000:.2f}M"
        )

    if value >= 1_000:
        return (
            f"{value / 1_000:.2f}K"
        )

    return str(
        value
    )


@app.route("/")
def dashboard() -> str:
    """display recent congressional trades."""
    error: str | None = None
    trades: list[Trade] = []

    query = request.args.get(
        "q",
        "",
    ).strip().lower()

    chamber = request.args.get(
        "chamber",
        "",
    ).strip().lower()

    trade_type = request.args.get(
        "type",
        "",
    ).strip().lower()

    try:
        trades = (
            market_manager().recent_trades(
                limit=50
            )
        )

    except DataProviderError as caught_error:
        error = str(
            caught_error
        )

    if query:
        trades = [
            trade
            for trade in trades
            if (
                query
                in trade.politician.lower()
                or query
                in trade.symbol.lower()
                or query
                in trade.asset_description.lower()
            )
        ]

    if chamber:
        trades = [
            trade
            for trade in trades
            if trade.chamber.lower()
            == chamber
        ]

    if trade_type:
        trades = [
            trade
            for trade in trades
            if (
                trade.trade_type.value.lower()
                == trade_type
            )
        ]

    purchase_count = sum(
        trade.trade_type
        == TradeType.PURCHASE
        for trade in trades
    )

    sale_count = sum(
        trade.trade_type
        == TradeType.SALE
        for trade in trades
    )

    member_count = len(
        {
            trade.politician
            for trade in trades
        }
    )

    return render_template(
        "dashboard.html",
        trades=trades,
        query=query,
        chamber=chamber,
        trade_type=trade_type,
        purchase_count=purchase_count,
        sale_count=sale_count,
        member_count=member_count,
        trade_api_online=(
            error is None
        ),
        quote_configured=bool(
            quote_api_key()
        ),
        error=error,
    )


@app.route("/politicians")
def politicians() -> str:
    """display politicians represented in recent trade data."""
    politicians_by_key: dict[
        tuple[str, str],
        dict[str, object],
    ] = {}

    error: str | None = None

    try:
        trades = (
            market_manager().recent_trades(
                limit=100
            )
        )

        for trade in trades:
            key = (
                trade.politician,
                trade.chamber,
            )

            entry = politicians_by_key.setdefault(
                key,
                {
                    "politician": Politician(
                        name=trade.politician,
                        chamber=trade.chamber,
                    ),
                    "count": 0,
                    "tickers": set(),
                },
            )

            entry["count"] = (
                int(
                    entry["count"]
                )
                + 1
            )

            tickers = entry[
                "tickers"
            ]

            if isinstance(
                tickers,
                set,
            ):
                tickers.add(
                    trade.symbol
                )

    except DataProviderError as caught_error:
        error = str(
            caught_error
        )

    entries = sorted(
        politicians_by_key.values(),
        key=lambda entry: (
            -int(
                entry["count"]
            ),
            str(
                entry["politician"]
            ),
        ),
    )

    return render_template(
        "politicians.html",
        entries=entries,
        error=error,
    )


@app.route(
    "/subscriptions",
    methods=[
        "GET",
        "POST",
    ],
)
def subscriptions() -> str:
    """display or create subscriptions."""
    repository = (
        subscription_repository()
    )

    if request.method == "POST":
        politician = request.form.get(
            "politician",
            "",
        ).strip()

        ticker = request.form.get(
            "ticker",
            "",
        ).strip()

        trade_type_value = (
            request.form.get(
                "trade_type",
                "",
            ).strip()
        )

        channel = request.form.get(
            "channel",
            "web",
        ).strip()

        trade_type: TradeType | None

        if trade_type_value:
            try:
                trade_type = TradeType(
                    trade_type_value
                )

            except ValueError:
                flash(
                    "Invalid trade type.",
                    "error",
                )

                return redirect(
                    url_for(
                        "subscriptions"
                    )
                )

        else:
            trade_type = None

        try:
            repository.add(
                Subscription(
                    subscription_id=None,
                    user_id=DEMO_USER.user_id,
                    politician=politician,
                    ticker=ticker,
                    trade_type=trade_type,
                    channel=channel,
                )
            )

        except ValueError as error:
            flash(
                str(
                    error
                ),
                "error",
            )

        else:
            flash(
                "Subscription created.",
                "success",
            )

        return redirect(
            url_for(
                "subscriptions"
            )
        )

    saved = repository.list_for_user(
        DEMO_USER.user_id
    )

    return render_template(
        "subscriptions.html",
        subscriptions=saved,
        user=DEMO_USER,
    )


@app.post(
    "/subscriptions/"
    "<int:subscription_id>/delete"
)
def delete_subscription(
    subscription_id: int,
) -> str:
    """delete a saved subscription."""
    deleted = (
        subscription_repository().delete(
            subscription_id,
            DEMO_USER.user_id,
        )
    )

    flash(
        (
            "Subscription removed."
            if deleted
            else "Subscription not found."
        ),
        (
            "success"
            if deleted
            else "error"
        ),
    )

    return redirect(
        url_for(
            "subscriptions"
        )
    )


@app.route("/alerts")
def alerts() -> str:
    """preview current matching alerts."""
    matches: list[AlertMatch] = []
    error: str | None = None

    try:
        matches = scheduler().poll(
            user_id=DEMO_USER.user_id,
            limit=50,
        )

    except DataProviderError as caught_error:
        error = str(
            caught_error
        )

    return render_template(
        "alerts.html",
        matches=matches,
        error=error,
        channels=(
            notification_service()
            .channels
        ),
        processed_count=(
            trade_repository()
            .count()
        ),
    )


@app.post("/alerts/process")
def process_alerts() -> str:
    """process unseen trades and dispatch matching alerts."""
    try:
        matches = scheduler().poll_new(
            user_id=DEMO_USER.user_id,
            limit=50,
        )

    except DataProviderError as error:
        flash(
            str(
                error
            ),
            "error",
        )

        return redirect(
            url_for(
                "alerts"
            )
        )

    attempted, sent = (
        notification_service().send_all(
            matches,
            DEMO_USER,
        )
    )

    flash(
        (
            f"Processed {attempted} matching "
            f"new alerts. {sent} notifications "
            "were delivered."
        ),
        "success",
    )

    return redirect(
        url_for(
            "alerts"
        )
    )


@app.route("/stock")
def stock_lookup() -> str:
    """display current stock quote information."""
    symbol = request.args.get(
        "symbol",
        "",
    ).strip().upper()

    quote = None
    error: str | None = None

    if symbol:
        try:
            quote = (
                market_manager()
                .stock_quote(
                    symbol
                )
            )

        except DataProviderError as caught_error:
            error = str(
                caught_error
            )

    return render_template(
        "stock.html",
        symbol=symbol,
        quote=quote,
        quote_configured=bool(
            quote_api_key()
        ),
        error=error,
    )


@app.route("/about")
def about() -> str:
    """display project information."""
    return render_template(
        "about.html"
    )


def main() -> None:
    """run the Flask development server."""
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True,
    )


if __name__ == "__main__":
    main()
