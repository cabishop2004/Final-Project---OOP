"""HTTP client for the Tracefour congress API (the only network code)"""

import json
import re
import urllib.error
import urllib.request
from typing import Any

from congress_tracker.errors import DataFormatError, NetworkError

BASE_URL = "https://tracefour.com/v1/congress"
TIMEOUT_SECONDS = 10
USER_AGENT = "congress-tracker-student-project"
MAX_SLUG_LENGTH = 80
SLUG_PATTERN = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")


class TracefourClient:
    """Fetches raw trade JSON for one member from the Tracefour API"""

    @staticmethod
    def is_valid_slug(slug: str) -> bool:
        """Check that a member id is safe to put in a URL

        Args:
            slug: a member id like "nancy-pelosi"

        Returns:
            bool: True if it is lowercase letters, digits and single hyphens
        """
        if len(slug) > MAX_SLUG_LENGTH:
            return False
        return SLUG_PATTERN.fullmatch(slug) is not None

    @staticmethod
    def build_url(slug: str) -> str:
        """Build the request URL for one member

        Args:
            slug: a member id like "nancy-pelosi"

        Returns:
            str: the full URL

        Raises:
            ValueError: if the slug is not valid
        """
        if not TracefourClient.is_valid_slug(slug):
            raise ValueError(f"Invalid member id: {slug!r}")
        return f"{BASE_URL}/{slug}"

    def fetch_member(self, slug: str) -> dict[str, Any]:
        """Download and decode one member's disclosed trades

        Args:
            slug: a member id like "nancy-pelosi"

        Returns:
            dict: the decoded JSON exactly as the service sent it

        Raises:
            DataFormatError: if the slug is invalid or the reply is not JSON
            NetworkError: if the service cannot be reached or refuses us
        """
        try:
            url = self.build_url(slug)
        except ValueError as error:
            raise DataFormatError(str(error)) from error
        request = urllib.request.Request(url, headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
        })
        try:
            with urllib.request.urlopen(
                    request, timeout=TIMEOUT_SECONDS) as reply:
                data = json.load(reply)
        except urllib.error.HTTPError as error:
            # HTTPError is a kind of OSError, so it must be caught first
            raise NetworkError(self.describe_status(error.code)) from error
        except OSError as error:
            raise NetworkError(
                f"Could not reach the data service: {error}") from error
        except ValueError as error:
            raise DataFormatError(
                "The data service did not send valid JSON") from error
        if not isinstance(data, dict):
            raise DataFormatError("The data service sent an unexpected reply")
        return data

    @staticmethod
    def describe_status(code: int) -> str:
        """Turn an HTTP status code into a friendly message

        Args:
            code: the HTTP status code

        Returns:
            str: text that can be shown to the user
        """
        if code == 404:
            return "No trades were found for that member"
        if code == 429:
            return "Too many requests; wait a while and try again"
        return f"The data service answered with error {code}"
