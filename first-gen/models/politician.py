"""domain model for a member of Congress."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Politician:
    """represent a member of Congress."""

    name: str
    chamber: str
    party: str = ""
    state: str = ""
