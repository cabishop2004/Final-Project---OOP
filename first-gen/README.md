# First-Generation Flask Version

> **Earlier project implementation — not the final showcase version.**
>
> This directory contains Caleb's original Flask/web implementation.
> It used CongressInvests, Twelve Data, SQLite, browser-based pages,
> subscriptions, and optional notification services.
>
> The repository root contains the streamlined final version used for
> the CSCI 375 showcase.

---

# Congressional Stock Trade Tracker and Alert System

CSCI 375 Object-Oriented Programming Final Project
Fall 2026

## Team

- Caleb Bishop
- Eric Dellett

## Overview

The Congressional Stock Trade Tracker and Alert System is a Python web application that retrieves publicly available congressional securities disclosures, normalizes the data into internal object-oriented models, and allows users to monitor trades that match their interests.

The application also provides stock quote lookup, customizable alert subscriptions, duplicate-trade detection, and interchangeable notification services.

Congressional disclosures are delayed and transaction values are normally reported as ranges. This application is intended for informational and educational purposes rather than real-time investment decisions.

## Features

- Live congressional trade feed
- Search by politician, ticker symbol, or asset description
- Filter trades by chamber and transaction type
- Browse politicians appearing in recent disclosures
- Retrieve live stock quote information
- Create persistent trade subscriptions
- Filter alerts by politician, ticker, and transaction type
- SQLite subscription persistence
- Duplicate disclosure detection
- Alert preview and processing
- Web/console notification support
- SMTP email notifier implementation
- Twilio SMS notifier implementation
- API error handling
- Unit tests with mocked API responses
- Flask web frontend

## Data Sources

### CongressInvests

Congressional financial disclosure data is retrieved by `CongressInvestsProvider`.

No project API key is required for this provider.

### Twelve Data

Current stock quote information is retrieved by `TwelveDataProvider`.

A Twelve Data API key must be configured locally in `.env`.

API credentials are never committed to the repository.

## Object-Oriented Architecture

The application separates external services from internal application objects.

### Models

- `Trade` — normalized congressional financial disclosure
- `TradeType` — purchase, sale, exchange, or other transaction type
- `Politician` — member of Congress
- `StockQuote` — normalized stock market information
- `User` — application user
- `Subscription` — saved alert rule
- `AlertMatch` — relationship between a matched trade and subscription

### Provider Abstraction

`TradeDataProvider` and `QuoteDataProvider` define abstract provider interfaces.

Concrete implementations include:

- `CongressInvestsProvider`
- `TwelveDataProvider`

This allows external data sources to be replaced without changing the rest of the application.

### Adapter Pattern

External APIs return their own JSON structures.

The following adapters translate those responses into internal application objects:

- `CongressAdapter`
- `TwelveDataAdapter`

This prevents third-party API field names from spreading throughout the program.

### Singleton Pattern

`MarketManager` provides one application-level interface to financial data providers.

It uses the Singleton pattern so the Flask application shares one manager instance.

### Alert Services

`AlertService` compares retrieved trades with saved subscriptions.

`MessageFormatter` creates readable trade alert messages.

`NotificationService` dispatches matched alerts through registered notifier implementations.

### Notification Polymorphism

`Notifier` defines the common notification interface.

Implementations include:

- `ConsoleNotifier`
- `EmailNotifier`
- `SMSNotifier`

The alert system can therefore support multiple notification methods without changing its matching logic.

### Persistence

`SubscriptionRepository` stores alert subscriptions in SQLite.

`TradeRepository` stores hashes of processed disclosures so duplicate trades can be ignored during future processing cycles.

### Scheduler

`Scheduler` coordinates:

1. retrieving congressional trades,
2. detecting new records,
3. loading subscriptions,
4. matching trades against subscriptions,
5. returning alert matches for notification.

## Project Structure

    Final-Project---OOP/
    ├── adapters/
    │   ├── congress_adapter.py
    │   └── twelve_data_adapter.py
    ├── data/
    ├── models/
    │   ├── alert_match.py
    │   ├── politician.py
    │   ├── stock_quote.py
    │   ├── subscription.py
    │   ├── trade.py
    │   └── user.py
    ├── notifiers/
    │   ├── console_notifier.py
    │   ├── email_notifier.py
    │   ├── notifier.py
    │   └── sms_notifier.py
    ├── providers/
    │   ├── congress_invests_provider.py
    │   ├── data_provider.py
    │   └── twelve_data_provider.py
    ├── services/
    │   ├── alert_service.py
    │   ├── market_manager.py
    │   ├── message_formatter.py
    │   ├── notification_service.py
    │   └── scheduler.py
    ├── static/
    ├── storage/
    │   ├── subscription_repository.py
    │   └── trade_repository.py
    ├── templates/
    ├── tests/
    ├── app.py
    ├── Makefile
    ├── requirements.txt
    ├── .env.example
    ├── abstract.txt
    └── 4+1 Design Analysis.pdf

## Installation

Install dependencies with:

    make install

or:

    python -m pip install -r requirements.txt

## Configuration

Create a local `.env` file.

At minimum:

    TWELVE_DATA_API_KEY=your_key_here

Optional configuration:

    FLASK_SECRET_KEY=
    TRACKER_DB_PATH=data/tracker.db

    DEMO_EMAIL=
    DEMO_PHONE=

    SMTP_HOST=
    SMTP_PORT=587
    SMTP_SENDER=
    SMTP_USERNAME=
    SMTP_PASSWORD=
    SMTP_USE_TLS=true

    TWILIO_ACCOUNT_SID=
    TWILIO_AUTH_TOKEN=
    TWILIO_FROM_NUMBER=

Email and SMS credentials are optional.

Without them, the application still supports the web/console notification demonstration.

## Running the Application

Start Flask with:

    make run

The development server runs on port 5000.

Primary routes:

- `/` — congressional trade feed
- `/politicians` — politicians in recent disclosures
- `/subscriptions` — create and manage subscriptions
- `/alerts` — preview and process alerts
- `/stock` — stock quote lookup
- `/about` — project architecture and information

## Testing

Run the complete test suite:

    make test

Run syntax checks and tests:

    make check

Run coverage:

    make coverage

Run style checks:

    make style

External API behavior is tested using mocks so unit tests do not depend on third-party availability.

## Example Workflow

1. Open the congressional trade feed.
2. Search for a politician or ticker.
3. Create a subscription for a ticker such as `NVDA`.
4. Open the Alerts page.
5. Review matching disclosures.
6. Process new alerts.
7. Previously processed trade records are stored to prevent duplicate processing.
8. Open Stock Lookup to retrieve current quote information.

## Security

Secrets are stored locally in `.env`.

The `.env` file is ignored by Git and must never be committed.

The repository includes `.env.example` containing only configuration variable names.

## Limitations

Congressional financial disclosures are not real-time trade records.

Members of Congress may report transactions days after they occur, and transaction values are generally published as ranges rather than exact values.

Third-party APIs may enforce rate limits, change their response formats, or temporarily become unavailable.

Email and SMS delivery require separately configured external service credentials.

## Course Concepts Demonstrated

- encapsulation
- inheritance
- abstraction
- polymorphism
- abstract base classes
- dataclasses
- enums
- Singleton design pattern
- Adapter design pattern
- repository pattern
- REST API integration
- JSON normalization
- SQLite persistence
- Flask web development
- automated unit testing
- mocked external services
- exception handling
- environment-based configuration
- Git and GitHub workflow

## Project Status

Implementation complete for the CSCI 375 Fall 2026 final project.
