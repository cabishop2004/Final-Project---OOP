# Rubric checklist

Where to find each rubric row. Rows marked **team** are not code and are
for the team to complete.

| # | Requirement | Where it is |
|---|-------------|-------------|
| 1 | 4+1 views | `docs/ARCHITECTURE.md`, `uml/classes`, `relationships`, `sequence`, `activity`, `package`, `deployment`, `usecase` |
| 2 | 3 design patterns | Adapter, Singleton, Observer, Strategy (table in `docs/ARCHITECTURE.md`) |
| 3 | Fundamental OOD | Inheritance, ABCs, properties, operator overloading, class and static members (`docs/ARCHITECTURE.md`) |
| 4 | Software management | **team**: Gantt / Kanban / GitHub Projects board (screenshots in the repo) |
| 5 | Documentation | UML in `uml/`; object interaction in `docs/ARCHITECTURE.md`; API docs in `docs/api` |
| 6 | Testing and CI-CD | `tests/` (hypothesis, mock, patch), 100% coverage, mypy strict, `.github/workflows/ci.yml`, `Dockerfile` |
| 7 | Clean code and modularity | flake8 clean; package `congress_tracker` with one module per responsibility |
| 8 | Requirements and execution | `README.md` features list; `make run` |
| 9 | Team presentation | **team**: slides; suggested story below |
| 10 | Individual contributions | **team**: each member's commits, issues and pull requests |
| Bonus | UI, database, security, real world | `rich` terminal UI; real public data (STOCK Act); input validation (`is_valid_slug`), timeouts, non-root Docker user. No database yet. |

## Presentation story (suggestions)

* Problem: Congress members must disclose trades within 45 days; the data is
  public but hard to browse. `Trade.is_late` flags late filings.
* Demo: pick a member, sort, filter, watch a ticker.
* Patterns: show `relationships.png` and point at the four stereotypes.
* Testing anecdote: hypothesis found that a ticker literally named `NONE`
  was being treated as "no ticker". We narrowed the sentinels to `""` and
  `"--"`.
