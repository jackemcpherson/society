"""Event loading and management system.

This module handles loading market events from JSON and providing
them to the game engine.
"""

import json
from pathlib import Path

from society.core.models import Industry
from society.core.state import MarketEvent


def load_events(events_path: Path | None = None) -> list[MarketEvent]:
    """Load market events from JSON file.

    Args:
        events_path: Path to events.json file. If None, uses default location.

    Returns:
        List of MarketEvent objects.

    Raises:
        FileNotFoundError: If events file doesn't exist.
        ValueError: If JSON is invalid or events are malformed.
    """
    if events_path is None:
        events_path = (
            Path(__file__).parent.parent.parent.parent / "data" / "events.json"
        )

    if not events_path.exists():
        raise FileNotFoundError(f"Events file not found: {events_path}")

    with open(events_path) as f:
        events_data = json.load(f)

    events = []
    for event_dict in events_data:
        try:
            event = MarketEvent(**event_dict)
            events.append(event)
        except Exception as e:
            raise ValueError(f"Invalid event data: {event_dict}") from e

    return events


def get_events_for_industry(
    events: list[MarketEvent],
    industry: Industry,
) -> list[MarketEvent]:
    """Filter events by target industry.

    Args:
        events: List of all events.
        industry: Industry to filter by.

    Returns:
        List of events targeting the specified industry.
    """
    return [e for e in events if e.target_industry == industry]


def get_available_events(
    events: list[MarketEvent],
    already_played: list[str],
    allow_repeats: bool = True,
) -> list[MarketEvent]:
    """Get events that can be played this round.

    Args:
        events: List of all events.
        already_played: Event IDs that have been used.
        allow_repeats: Whether to allow playing events multiple times.

    Returns:
        List of events available for selection.
    """
    if allow_repeats:
        return events

    return [e for e in events if e.id not in already_played]
