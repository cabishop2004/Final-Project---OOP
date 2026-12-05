"""Whole-program tests: run main() with scripted keyboard input

Each case reads tests/data/<name>.in as the user's keystrokes and compares
everything the app prints with tests/data/<name>.ans.  The network is
replaced by a fake so the results are the same on every machine.
"""

import contextlib
import io
import json
import os
import unittest
import urllib.error
from email.message import Message
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

from congress_tracker import app
from congress_tracker.manager import TradeManager
from tests.helpers import make_raw_response, make_raw_trade

DATA_DIR = Path(__file__).parent / "data"

FAKE_MEMBERS: dict[str, dict[str, Any]] = {
    "nancy-pelosi": make_raw_response(
        make_raw_trade(ticker="UBER", transactionDate="2026-05-29",
                       disclosureDate="2026-06-24"),
        make_raw_trade(ticker="NVDA", type="Sale (Partial)",
                       transactionDate="2026-03-02",
                       disclosureDate="2026-05-12", amountMin=100001,
                       amountMax=250000,
                       amountLabel="$100,001 - $250,000"),
        make_raw_trade(ticker="AAPL", transactionDate="2026-01-15",
                       disclosureDate="2026-02-01", amountMin=15001,
                       amountMax=50000, amountLabel="$15,001 - $50,000"),
        make_raw_trade(ticker="--", type="Exchange", owner="Joint",
                       transactionDate="2026-04-10",
                       disclosureDate="2026-04-20", amountMin=1001,
                       amountMax=15000, amountLabel="$1,001 - $15,000")),
    "ro-khanna": make_raw_response(
        make_raw_trade(memberSlug="ro-khanna", memberName="Ro Khanna",
                       ticker="MSFT", owner="Self",
                       transactionDate="2026-02-02",
                       disclosureDate="2026-02-20", amountMin=1001,
                       amountMax=15000, amountLabel="$1,001 - $15,000")),
}


def fake_urlopen(request: Any, timeout: float = 0) -> MagicMock:
    """Stand in for urllib.request.urlopen using FAKE_MEMBERS

    Args:
        request: the Request the client built
        timeout: ignored; accepted so the signature matches urlopen

    Returns:
        MagicMock: a fake reply holding JSON for that member

    Raises:
        HTTPError: 404 for tommy-tuberville (simulated)
        URLError: for any other member not in FAKE_MEMBERS
    """
    slug = request.full_url.rsplit("/", 1)[-1]
    if slug == "tommy-tuberville":
        raise urllib.error.HTTPError(request.full_url, 404, "Not Found",
                                     Message(), None)
    if slug not in FAKE_MEMBERS:
        raise urllib.error.URLError("simulated outage")
    reply = MagicMock()
    reply.__enter__.return_value = io.StringIO(json.dumps(FAKE_MEMBERS[slug]))
    return reply


class TestWholeProgram(unittest.TestCase):
    """Compare the full program output with the .ans files"""

    def setUp(self) -> None:
        """Start from a clean singleton."""
        TradeManager.reset_instance()

    def tearDown(self) -> None:
        """Leave no shared instance behind."""
        TradeManager.reset_instance()

    def _run_case(self, name: str) -> None:
        """Run the program with name.in as input and compare to name.ans

        Args:
            name: the test case name, like "test1"
        """
        keystrokes = (DATA_DIR / f"{name}.in").read_text()
        expected = (DATA_DIR / f"{name}.ans").read_text()
        output = io.StringIO()
        environment = {"COLUMNS": "100", "NO_COLOR": "1"}
        with patch.dict(os.environ, environment), \
                patch("congress_tracker.client.urllib.request.urlopen",
                      fake_urlopen), \
                patch("sys.stdin", io.StringIO(keystrokes)), \
                contextlib.redirect_stdout(output):
            os.environ.pop("FORCE_COLOR", None)
            app.main()
        self.assertEqual(output.getvalue(), expected)

    def test_case1_one_member_then_quit(self) -> None:
        """Browse one member's trades, then quit."""
        self._run_case("test1")

    def test_case2_sort_filter_watch_and_log(self) -> None:
        """Use every sub-menu option, then look at a second member."""
        self._run_case("test2")

    def test_case3_errors_bad_input_and_end_of_input(self) -> None:
        """404, outage, invalid id, bad menu answer, input ends."""
        self._run_case("test3")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
