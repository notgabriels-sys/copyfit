"""Configuration parsing for Copyfit."""

import tomllib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Release:
    """Declared release context for a copy plan."""

    title: str
    artist: str
    requirements_basis: str


@dataclass(frozen=True)
class CopyEntry:
    """One declared platform-copy field and its declared budget."""

    id: str
    position: int
    destination: str
    field: str
    text: str
    max_characters: int
    max_lines: int | None
    state: str
    notes: str
    character_count: int
    line_count: int


@dataclass(frozen=True)
class CopyPlan:
    """A declared set of release-copy entries."""

    release: Release
    entries: tuple[CopyEntry, ...]


def measure_text(value: str) -> tuple[int, int]:
    """Count Unicode code points and logical lines in declared text."""
    return len(value), len(value.splitlines())


def load_plan(path: Path) -> CopyPlan:
    """Load a declared copy plan without looking up external platform rules."""
    with path.open("rb") as handle:
        document = tomllib.load(handle)

    release_document = document["release"]
    release = Release(
        title=release_document["title"],
        artist=release_document["artist"],
        requirements_basis=release_document["requirements_basis"],
    )
    entries = tuple(
        CopyEntry(
            id=item["id"],
            position=item["position"],
            destination=item["destination"],
            field=item["field"],
            text=item["text"],
            max_characters=item["max_characters"],
            max_lines=item.get("max_lines"),
            state=item["state"],
            notes=item["notes"],
            character_count=measure_text(item["text"])[0],
            line_count=measure_text(item["text"])[1],
        )
        for item in document["entries"]
    )
    ordered_entries = tuple(sorted(entries, key=lambda entry: entry.position))
    if not ordered_entries:
        raise ValueError("copy plan requires at least one declared entry")
    if len({entry.id.casefold() for entry in ordered_entries}) != len(ordered_entries):
        raise ValueError("copy entry IDs must be unique without regard to case")
    if [entry.position for entry in ordered_entries] != list(range(1, len(ordered_entries) + 1)):
        raise ValueError("copy entry positions must be contiguous and begin at 1")
    if any(entry.max_characters <= 0 for entry in ordered_entries):
        raise ValueError("copy entry max_characters must be greater than zero")
    if any(entry.max_lines is not None and entry.max_lines <= 0 for entry in ordered_entries):
        raise ValueError("copy entry max_lines must be greater than zero when declared")
    if any(entry.state not in {"draft", "review", "locked"} for entry in ordered_entries):
        raise ValueError("copy entry state must be draft, review, or locked")
    return CopyPlan(release=release, entries=ordered_entries)
