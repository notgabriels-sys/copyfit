"""Declared copy-budget assessment for Copyfit."""

from dataclasses import dataclass

from copyfit.config import CopyPlan


@dataclass(frozen=True)
class EntryAssessment:
    """Declared limit result for one copy entry."""

    id: str
    characters_remaining: int
    lines_remaining: int | None
    is_within_declared_limits: bool


@dataclass(frozen=True)
class Assessment:
    """Declared readiness and limit result for a complete copy plan."""

    status: str
    entries: tuple[EntryAssessment, ...]
    over_limit_entry_ids: tuple[str, ...]
    unresolved_entry_ids: tuple[str, ...]
    empty_entry_ids: tuple[str, ...]


def assess(plan: CopyPlan) -> Assessment:
    """Assess only the limits and review states explicitly declared in a copy plan."""
    entries = tuple(
        EntryAssessment(
            id=entry.id,
            characters_remaining=entry.max_characters - entry.character_count,
            lines_remaining=(
                None if entry.max_lines is None else entry.max_lines - entry.line_count
            ),
            is_within_declared_limits=(
                entry.character_count <= entry.max_characters
                and (entry.max_lines is None or entry.line_count <= entry.max_lines)
            ),
        )
        for entry in plan.entries
    )
    over_limit_entry_ids = tuple(
        entry.id for entry in entries if not entry.is_within_declared_limits
    )
    unresolved_entry_ids = tuple(entry.id for entry in plan.entries if entry.state != "locked")
    empty_entry_ids = tuple(entry.id for entry in plan.entries if not entry.text.strip())
    status = (
        "declared"
        if not over_limit_entry_ids and not unresolved_entry_ids and not empty_entry_ids
        else "incomplete"
    )
    return Assessment(
        status=status,
        entries=entries,
        over_limit_entry_ids=over_limit_entry_ids,
        unresolved_entry_ids=unresolved_entry_ids,
        empty_entry_ids=empty_entry_ids,
    )
