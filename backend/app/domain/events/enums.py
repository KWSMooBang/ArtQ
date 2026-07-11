"""Shared enums for the events domain.

Kept in their own module so ORM models, normalized schemas, mappers, and the sync
job can all import them without circular dependencies.
"""

from enum import StrEnum


class EventType(StrEnum):
    exhibition = "exhibition"
    performance = "performance"


class EventStatus(StrEnum):
    upcoming = "upcoming"
    ongoing = "ongoing"
    ending_soon = "ending_soon"
    ended = "ended"
