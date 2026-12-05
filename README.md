# Congress Stock Tracker

A terminal app for browsing stock trades disclosed by members of the US
Congress, built for CSCI 375 (OOP and Design Patterns).

## Features

* Pick a member from a menu, or add one by their Tracefour id
* Trades table with sorting (date, amount, ticker) and filtering (all,
  purchases, sales, minimum amount, late filings)
* Summary: counts, estimated total, most traded ticker, late filings
* Watchlist: type tickers and get alerts when a loaded member traded them
* Session log of what was loaded
* Clear error messages for network and data problems

## Design patterns

Adapter, Singleton, Observer and Strategy. See `docs/ARCHITECTURE.md`.

## Run

```
pip install -r requirements.txt
python3 tracker.py
```

With Docker:

```
make docker-build
make docker-run
```

## Test and check

```
pip install -r requirements-dev.txt
make check-all       # style, types, tests, 100% coverage
```

Other targets: `make help`.

## Documentation

* `docs/ARCHITECTURE.md`: 4+1 views, patterns, OOD concepts
* `docs/RUBRIC_CHECKLIST.md`: where each rubric row is covered
* `uml/`: PlantUML sources and rendered diagrams (`make create-uml`)
* `docs/api`: generated API docs (`make create-docs`)

## Data and attribution

Trade data comes from the [Tracefour](https://tracefour.com) public
Congress API (CC BY 4.0), which compiles House and Senate STOCK Act
disclosures. The API is keyless and limited to 60 requests per hour per IP.

This is a student project, **not investment advice**. Disclosed amounts are
ranges and filings can be late or incomplete.

## Notes

UML, test cases, and tooling were drafted with Claude; the team
reviewed, ran and verified everything Claude gave suggestions and drafts for.
