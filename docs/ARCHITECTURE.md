# Architecture: Congress Stock Tracker

The design is explained with the **4+1 view model**. Every diagram lives in
`uml/` as PlantUML source (`.puml`) with a rendered `.png` next to it.
Regenerate them with `make create-uml`.

## 1. Logical view (classes and how they work together)

* `uml/classes.puml`: every class with its members, grouped as class
  variables, instance variables, properties, class/static methods,
  overloaded methods and instance methods.
* `uml/relationships.puml`: how the classes collaborate, with multiplicity
  and the design-pattern stereotypes.

Responsibilities:

| Class | Responsibility |
|-------|----------------|
| `Trade` | One disclosed stock trade (immutable, read-only properties) |
| `TradeSummary` | Totals for a list of trades (`NamedTuple`) |
| `TracefourClient` | Downloads JSON over HTTPS, turns failures into `NetworkError` / `DataFormatError` |
| `TradeAdapter` | Translates the API's JSON into `Trade` objects |
| `TradeManager` | Single entry point for the UI: load, cache, sort, filter, summarize, notify |
| `SortStrategy`, `FilterStrategy` and subclasses | Interchangeable ways to order and select trades |
| `TradeObserver`, `WatchlistAlert`, `ActivityLog` | React whenever trades are loaded |
| `TrackerUI` | All terminal input and output (rich) |

## 2. Process view (what happens at run time)

* `uml/sequence.puml`: picking a member, from keypress to table, including
  the cache check, the observers, and the error path.
* `uml/activity.puml`: the interface's main loop and its sub-menu.

Object interaction in words: the UI never talks to the network. It asks the
`TradeManager` to `load()`. The manager asks the `TracefourClient` for raw
JSON, hands it to the `TradeAdapter`, caches the resulting `Trade` list, and
then notifies every attached observer. The UI then asks the manager for a
`view(sort_strategy, filter_strategy)` and draws it.

## 3. Development view (packages and modules)

* `uml/package.puml`: the package and module layout and the allowed imports.

Imports only point downward: `tracker` → `app` → `ui` → `manager` →
`adapter`/`client`/`strategies`/`observers` → `models`/`errors`. Nothing in
`models` or `errors` imports anything from the package, so there are no
cycles.

## 4. Physical view (where it runs)

* `uml/deployment.puml`: a Docker container on the developer's computer calls
  the Tracefour API over HTTPS; GitHub Actions builds and tests the same
  Dockerfile.

## +1. Scenarios (use cases)

* `uml/usecase.puml`: pick or add a member, view, sort, filter, watch a
  ticker, see alerts, refresh, read the session log.

## Design patterns (the rubric requires 3; we use 4)

| Pattern | Where | Why |
|---------|-------|-----|
| **Adapter** | `TradeAdapter` | The API's JSON shape is not ours. Only the adapter knows the field names, so an API change touches one class. |
| **Singleton** | `TradeManager` (`__new__` + `_initialized` guard, `reset_instance()` for tests) | There must be exactly one cache and one list of observers. |
| **Observer** | `TradeObserver` with `WatchlistAlert` and `ActivityLog` | New reactions to "trades loaded" can be added without editing the manager. |
| **Strategy** | `SortStrategy` and `FilterStrategy` families | The user changes sorting and filtering at run time; the manager never has an `if` per option. |

Also present, as a side effect: **Facade** (`TradeManager` hides client,
adapter, cache and observers from the UI) and **Template Method**
(`FilterStrategy.apply` is concrete and calls the abstract `matches`).

## Fundamental OOD concepts

| Concept | Where |
|---------|-------|
| Inheritance | Strategies, observers, and `CongressAPIError` → `NetworkError` / `DataFormatError` |
| Abstraction | `SortStrategy`, `FilterStrategy`, `TradeObserver` are ABCs with `@abstractmethod` |
| Getters and setters | `@property` on every `Trade` attribute; setters on `TradeManager.selected_member`, `WatchlistAlert.tickers`, `MinAmountFilter.minimum` (with validation) |
| Attributes and methods | Private `_attributes`, class attributes (`Trade.LATE_AFTER_DAYS`, `SortStrategy.NAME`), static and class methods (`Trade.midpoint`, `TradeType.from_text`, `TradeManager.summarize`) |
| Overloading | See the note below |

### A note on overloading in Python

Python has no compile-time method overloading: a second `def` with the same
name replaces the first. The idiomatic equivalents are used instead:

* **Operator overloading**: `__eq__`, `__hash__`, `__lt__`, `__str__`,
  `__repr__` on `Trade`; `__contains__`, `__len__` on `WatchlistAlert`;
  `__iter__`, `__len__` on `ActivityLog`.
* **Polymorphic parameters**: `WatchlistAlert.watch` accepts either one
  ticker (`str`) or many (`Iterable[str]`).

`typing.overload` stubs were deliberately not used; they add declarations
that never run and would break the 100% coverage requirement.

## Quality gates

| Rubric item | Tooling |
|-------------|---------|
| Hypothesis-generated data | `tests/helpers.py` (`TRADES` strategy) and property tests in each test module |
| Mocking and patching | `unittest.mock.patch` on `urlopen`; `FakeClient` subclass; `MagicMock` observers |
| Coverage | `make run-test-coverage` fails below 100% |
| mypy | `make check-types` (strict, `mypy.ini`) |
| PEP 8 | `make check-style` (flake8), `make fix-style` (autopep8) |
| Docker | `Dockerfile`, `make docker-build / docker-run / docker-test` |
| CI-CD | `.github/workflows/ci.yml` (checks job and docker job) |
| API docs | `make create-docs` (pdoc into `docs/api`) |
