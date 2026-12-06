"""Tests for the Tracefour client (the network is always replaced)"""

import io
import unittest
import urllib.error
from email.message import Message
from unittest.mock import MagicMock, patch

from hypothesis import given, strategies as st

from congress_tracker.client import BASE_URL, TracefourClient
from congress_tracker.errors import DataFormatError, NetworkError

URLOPEN = "congress_tracker.client.urllib.request.urlopen"


def fake_reply(text: str) -> MagicMock:
    """Build a stand-in for urlopen's context manager

    Args:
        text: the body the fake server "sends"

    Returns:
        MagicMock: an object usable in a with statement
    """
    reply = MagicMock()
    reply.__enter__.return_value = io.StringIO(text)
    return reply


def http_error(code: int) -> urllib.error.HTTPError:
    """Build an HTTP error like the one urlopen raises

    Args:
        code: the HTTP status code

    Returns:
        HTTPError: an error with that status
    """
    return urllib.error.HTTPError("https://x", code, "msg", Message(), None)


class TestTracefourClient(unittest.TestCase):
    """Tests for TracefourClient"""

    def test_is_valid_slug_accepts_good_ids(self) -> None:
        """Lowercase words joined by hyphens are fine."""
        self.assertTrue(TracefourClient.is_valid_slug("nancy-pelosi"))
        self.assertTrue(TracefourClient.is_valid_slug("ro-khanna"))
        self.assertTrue(TracefourClient.is_valid_slug("a1"))

    def test_is_valid_slug_rejects_bad_ids(self) -> None:
        """Anything that could change the URL is refused."""
        for bad in ("", "Nancy-Pelosi", "a b", "../x", "a/b", "a?b=c",
                    "-a", "a-", "a--b", "a" * 81, "ok\n"):
            self.assertFalse(TracefourClient.is_valid_slug(bad), bad)

    @given(st.text())
    def test_is_valid_slug_never_fails(self, text: str) -> None:
        """Valid ids never contain URL special characters."""
        if TracefourClient.is_valid_slug(text):
            self.assertNotIn("/", text)
            self.assertNotIn("?", text)
            self.assertNotIn("#", text)

    def test_build_url(self) -> None:
        """The member id is appended to the base address."""
        self.assertEqual(TracefourClient.build_url("nancy-pelosi"),
                         f"{BASE_URL}/nancy-pelosi")

    def test_build_url_invalid_slug(self) -> None:
        """An invalid id raises ValueError."""
        with self.assertRaises(ValueError):
            TracefourClient.build_url("../etc/passwd")

    @patch(URLOPEN)
    def test_fetch_member_returns_decoded_json(self,
                                               urlopen: MagicMock) -> None:
        """A good reply is decoded and returned."""
        urlopen.return_value = fake_reply('{"data": {"trades": []}}')
        data = TracefourClient().fetch_member("nancy-pelosi")
        self.assertEqual(data, {"data": {"trades": []}})
        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, f"{BASE_URL}/nancy-pelosi")

    def test_fetch_member_invalid_slug(self) -> None:
        """An invalid id never reaches the network."""
        with patch(URLOPEN) as urlopen:
            with self.assertRaises(DataFormatError):
                TracefourClient().fetch_member("Not Valid")
        urlopen.assert_not_called()

    @patch(URLOPEN)
    def test_fetch_member_http_errors(self, urlopen: MagicMock) -> None:
        """Each status code gets its own friendly message."""
        for code, words in ((404, "No trades"), (429, "Too many"),
                            (500, "error 500")):
            urlopen.side_effect = http_error(code)
            with self.assertRaises(NetworkError) as context:
                TracefourClient().fetch_member("nancy-pelosi")
            self.assertIn(words, str(context.exception))

    @patch(URLOPEN)
    def test_fetch_member_network_error(self, urlopen: MagicMock) -> None:
        """Connection problems become NetworkError."""
        urlopen.side_effect = urllib.error.URLError("offline")
        with self.assertRaises(NetworkError):
            TracefourClient().fetch_member("nancy-pelosi")

    @patch(URLOPEN)
    def test_fetch_member_bad_json(self, urlopen: MagicMock) -> None:
        """A reply that is not JSON becomes DataFormatError."""
        urlopen.return_value = fake_reply("<html>not json</html>")
        with self.assertRaises(DataFormatError):
            TracefourClient().fetch_member("nancy-pelosi")

    @patch(URLOPEN)
    def test_fetch_member_json_that_is_not_an_object(
            self, urlopen: MagicMock) -> None:
        """A JSON list instead of an object is rejected."""
        urlopen.return_value = fake_reply("[1, 2, 3]")
        with self.assertRaises(DataFormatError):
            TracefourClient().fetch_member("nancy-pelosi")

    def test_describe_status(self) -> None:
        """Status codes are described for the user."""
        self.assertIn("No trades", TracefourClient.describe_status(404))
        self.assertIn("Too many", TracefourClient.describe_status(429))
        self.assertIn("503", TracefourClient.describe_status(503))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
