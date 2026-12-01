"""Command line interface built with the rich library"""

from typing import TextIO

from rich.console import Console
from rich.markup import escape
from rich.panel import Panel
from rich.table import Table

from congress_tracker.errors import CongressAPIError
from congress_tracker.manager import TradeManager
from congress_tracker.models import Trade, TradeSummary, TradeType
from congress_tracker.observers import ActivityLog, WatchlistAlert
from congress_tracker.strategies import (AllTradesFilter, ByAmountStrategy,
                                         ByDateStrategy, ByTickerStrategy,
                                         FilterStrategy, LateFilingFilter,
                                         MinAmountFilter, SortStrategy,
                                         TradeTypeFilter)

QUIT_CHOICE = "q"
CUSTOM_CHOICE = "c"
MAX_ROWS = 20
BIG_TRADE_DOLLARS = 100_000
ATTRIBUTION = ("Trade data compiled by Tracefour (https://tracefour.com), "
               "CC BY 4.0, from public STOCK Act disclosures")
DISCLAIMER = "For information only. This is not investment advice."


class TrackerUI:
    """Shows menus, trade tables, a summary and watchlist alerts"""

    def __init__(self, manager: TradeManager, watchlist: WatchlistAlert,
                 activity_log: ActivityLog, console: Console | None = None,
                 input_stream: TextIO | None = None) -> None:
        """Initialize the interface

        Args:
            manager: the trade manager that does the real work
            watchlist: observer holding the watched tickers and alerts
            activity_log: observer holding the session history
            console: rich console to print to (a new one if None)
            input_stream: where answers are read from (keyboard if None)
        """
        self._manager = manager
        self._watchlist = watchlist
        self._activity_log = activity_log
        self._console = console or Console()
        self._input = input_stream  # tests pass a StringIO, not a keyboard

    def _read_text(self, prompt: str) -> str:
        """Ask for a line of text

        Args:
            prompt: the question to show

        Returns:
            str: the answer without surrounding spaces

        Raises:
            EOFError: when the input stream has run out
        """
        line: str = self._console.input(f"{prompt}: ", stream=self._input)
        if line == "":
            raise EOFError  # readline() only returns "" at end of input
        return line.strip()

    def _read_choice(self, prompt: str, choices: list[str]) -> str:
        """Prompt until the answer is one of the choices

        Args:
            prompt: the question to show
            choices: the answers that are accepted

        Returns:
            str: the accepted answer, lowercase

        Raises:
            EOFError: when the input stream has run out
        """
        while True:
            answer = self._read_text(prompt).lower()
            if answer in choices:
                return answer
            self._console.print(f"Please enter one of: {', '.join(choices)}")

    def _build_member_table(self) -> Table:
        """Build the numbered member menu

        Returns:
            Table: a rich table with one row per member
        """
        table = Table(title="Members of Congress")
        table.add_column("#", justify="right")
        table.add_column("Member")
        for number, name in enumerate(self._manager.members, start=1):
            table.add_row(str(number), escape(name))
        return table

    def ask_member(self) -> str | None:
        """Show the menu and ask which member to look up

        Returns:
            str | None: the chosen member's name, or None if the user quits

        Raises:
            EOFError: when the input stream has run out
        """
        names = self._manager.members
        choices = [str(i) for i in range(1, len(names) + 1)]
        choices += [CUSTOM_CHOICE, QUIT_CHOICE]
        self._console.print(self._build_member_table())
        answer = self._read_choice(
            "Pick a number, c for a custom member id, q to quit", choices)
        if answer == QUIT_CHOICE:
            return None
        if answer == CUSTOM_CHOICE:
            name = self._ask_custom_member()
            if name is None:
                return self.ask_member()  # error was shown; ask again
            return name
        return names[int(answer) - 1]  # menu numbers start at 1

    def _ask_custom_member(self) -> str | None:
        """Ask for a member id typed by the user and add it to the menu

        Returns:
            str | None: the new member's name, or None if the id was invalid

        Raises:
            EOFError: when the input stream has run out
        """
        slug = self._read_text("Member id (like nancy-pelosi)").lower()
        name = slug.replace("-", " ").title()
        try:
            self._manager.add_member(name, slug)
        except ValueError as error:
            self.show_error(str(error))
            return None
        return name

    def _trade_row(self, trade: Trade) -> tuple[str, ...]:
        """Turn one trade into the cells of a table row

        Args:
            trade: the trade to show

        Returns:
            tuple[str, ...]: the text of each column
        """
        if trade.trade_type == TradeType.PURCHASE:
            kind = "[green]Purchase[/green]"
        elif trade.trade_type == TradeType.SALE:
            kind = "[red]Sale[/red]"
        else:
            kind = "Other"
        late = " [bold red]LATE[/bold red]" if trade.is_late else ""
        return (trade.transaction_date.isoformat(), escape(trade.ticker),
                kind, escape(trade.owner), escape(trade.amount_label),
                f"{trade.days_to_disclose}{late}")

    def show_trades(self, trades: list[Trade], sort_name: str,
                    filter_name: str) -> None:
        """Display a table of trades

        Args:
            trades: the trades to show (only the first MAX_ROWS are listed)
            sort_name: label of the current ordering
            filter_name: label of the current filter
        """
        table = Table(title=f"{escape(self._manager.selected_member)}: "
                      f"{filter_name}, {sort_name}")
        for heading in ("Date", "Ticker", "Type", "Owner", "Amount",
                        "Days to disclose"):
            table.add_column(heading)
        for trade in trades[:MAX_ROWS]:
            table.add_row(*self._trade_row(trade))
        self._console.print(table)
        if len(trades) > MAX_ROWS:
            self._console.print(f"Showing {MAX_ROWS} of {len(trades)} trades")
        elif not trades:
            self._console.print("No trades match this view")

    def show_summary(self, summary: TradeSummary) -> None:
        """Display the totals panel

        Args:
            summary: the totals to show
        """
        body = (f"Trades: {summary.trade_count} "
                f"({summary.purchases} purchases, {summary.sales} sales)\n"
                f"Estimated value: ${summary.estimated_total:,.0f}\n"
                f"Most traded ticker: {escape(summary.top_ticker)}\n"
                f"Late disclosures: {summary.late_filings}")
        if summary.estimated_total >= BIG_TRADE_DOLLARS:
            body += "\nThis view contains large trades"
        self._console.print(Panel(body, title="Summary"))

    def show_alerts(self) -> None:
        """Display the trades that match the watchlist, if there are any"""
        alerts = self._watchlist.alerts
        if not alerts:
            return
        lines = [f"{trade}  ({trade.amount_label})" for trade in alerts[:5]]
        self._console.print(Panel(escape("\n".join(lines)),
                                  title="Watchlist alerts"))

    def show_error(self, message: str) -> None:
        """Display an error message in red

        Args:
            message: the text to show (escaped so it can't act as markup)
        """
        self._console.print(f"[bold red]Error:[/bold red] {escape(message)}")

    def show_log(self) -> None:
        """Display what was loaded during this session"""
        entries = self._activity_log.entries
        self._console.print(Panel(escape("\n".join(entries)),
                                  title="Session activity"))

    def _ask_sort(self) -> SortStrategy:
        """Ask how the trades should be ordered

        Returns:
            SortStrategy: the chosen strategy

        Raises:
            EOFError: when the input stream has run out
        """
        options: dict[str, SortStrategy] = {
            "1": ByDateStrategy(),
            "2": ByAmountStrategy(),
            "3": ByTickerStrategy(),
        }
        for key, strategy in options.items():
            self._console.print(f"  {key}. {strategy.name}")
        return options[self._read_choice("Sort by", list(options))]

    def _ask_filter(self) -> FilterStrategy:
        """Ask which trades should be shown

        Returns:
            FilterStrategy: the chosen strategy

        Raises:
            EOFError: when the input stream has run out
        """
        options: dict[str, FilterStrategy] = {
            "1": AllTradesFilter(),
            "2": TradeTypeFilter(TradeType.PURCHASE),
            "3": TradeTypeFilter(TradeType.SALE),
            "4": MinAmountFilter(BIG_TRADE_DOLLARS),
            "5": LateFilingFilter(),
        }
        for key, strategy in options.items():
            self._console.print(f"  {key}. {strategy.name}")
        return options[self._read_choice("Show", list(options))]

    def _browse(self) -> None:
        """Show the selected member's trades and handle the sub-menu

        Raises:
            EOFError: when the input stream has run out
        """
        try:
            self._manager.load()
        except CongressAPIError as error:
            self.show_error(str(error))
            return
        sort_strategy: SortStrategy = ByDateStrategy()
        filter_strategy: FilterStrategy = AllTradesFilter()
        while True:
            trades = self._manager.view(sort_strategy, filter_strategy)
            self.show_trades(trades, sort_strategy.name, filter_strategy.name)
            self.show_summary(self._manager.summarize(trades))
            self.show_alerts()
            action = self._read_choice(
                "s)ort f)ilter w)atch ticker l)og r)efresh b)ack",
                ["s", "f", "w", "l", "r", "b"])
            if action == "s":
                sort_strategy = self._ask_sort()
            elif action == "f":
                filter_strategy = self._ask_filter()
            elif action == "w":
                self._watchlist.watch(
                    self._read_text("Ticker(s) to watch").split())
                self._manager.load()  # cached, so it only re-notifies
            elif action == "l":
                self.show_log()
            elif action == "r":
                try:
                    self._manager.load(refresh=True)
                except CongressAPIError as error:
                    self.show_error(str(error))
            else:
                return

    def run(self) -> None:
        """Main loop: pick a member, browse the trades, repeat until quit"""
        self._console.print("[bold]Congress Stock Tracker[/bold]")
        self._console.print(DISCLAIMER)
        while True:
            try:
                name = self.ask_member()
                if name is None:
                    break
                self._manager.selected_member = name
                self._browse()
            except (EOFError, KeyboardInterrupt):
                break  # end of input or Ctrl+C counts as quit
        self._console.print(ATTRIBUTION, markup=False, highlight=False)
        self._console.print("Goodbye!")
