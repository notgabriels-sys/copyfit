"""Review-bundle rendering for Copyfit."""

import csv
import hashlib
import json
from io import StringIO
from pathlib import Path

from copyfit.config import CopyPlan
from copyfit.service import Assessment

DECLARED_BOUNDARY = (
    "DECLARED COPY REVIEW - COUNTS ARE PYTHON UNICODE CODE POINTS AND LOGICAL LINES; "
    "PLATFORM EDITOR, PUBLICATION, METADATA, RIGHTS, AND RELEASE STATUS UNVERIFIED"
)
INCOMPLETE_BOUNDARY = (
    "INCOMPLETE DECLARED COPY REVIEW - ONE OR MORE ENTRIES EXCEED A DECLARED LIMIT OR "
    "ARE BLANK OR REMAIN DRAFT/REVIEW; COUNTS ARE PYTHON UNICODE CODE POINTS AND LOGICAL LINES; "
    "PLATFORM EDITOR, PUBLICATION, METADATA, RIGHTS, AND RELEASE STATUS UNVERIFIED"
)


def markdown_cell(value: str) -> str:
    """Keep declared text within one portable Markdown table cell."""
    return (
        value.replace("\\", "\\\\")
        .replace("|", "\\|")
        .replace("\r\n", "\n")
        .replace("\r", "\n")
        .replace("\n", "<br>")
    )


def indented_text(value: str) -> str:
    """Render declared multiline copy as an unambiguous Markdown code block."""
    lines = value.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    return "\n".join(f"    {line}" for line in lines)


def render_markdown(plan: CopyPlan, assessment: Assessment) -> str:
    """Render a review of declared copy and declared limits only."""
    boundary = INCOMPLETE_BOUNDARY if assessment.status == "incomplete" else DECLARED_BOUNDARY
    results = {entry.id: entry for entry in assessment.entries}
    lines = [
        f"# Copyfit: {plan.release.title}",
        "",
        "## Declared assessment",
        "",
        f"**Status:** {assessment.status}",
        "",
        f"**Boundary:** {boundary}",
        "",
        f"**Artist:** {plan.release.artist}",
        f"**Declared basis:** {plan.release.requirements_basis}",
        "",
        "## Copy matrix",
        "",
        (
            "| Position | ID | Destination | Field | Characters | Max characters | Remaining | "
            "Lines | Max lines | Remaining | State | Declared fit |"
        ),
        "| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    if assessment.over_limit_entry_ids:
        lines.extend(
            [
                "",
                f"**Over declared limits: {', '.join(assessment.over_limit_entry_ids)}**",
                "",
            ]
        )
    if assessment.empty_entry_ids:
        lines.extend(
            [
                "",
                f"**Blank declared copy: {', '.join(assessment.empty_entry_ids)}**",
                "",
            ]
        )
    if assessment.unresolved_entry_ids:
        lines.extend(
            [
                "",
                f"**Unresolved declared entries: {', '.join(assessment.unresolved_entry_ids)}**",
                "",
            ]
        )
    for entry in plan.entries:
        result = results[entry.id]
        max_lines = "not declared" if entry.max_lines is None else str(entry.max_lines)
        lines_remaining = (
            "not declared" if result.lines_remaining is None else str(result.lines_remaining)
        )
        fit = "within limits" if result.is_within_declared_limits else "over limit"
        state = markdown_cell(entry.state)
        row_head = (
            "| "
            f"{entry.position} | {markdown_cell(entry.id)} | "
            f"{markdown_cell(entry.destination)} | {markdown_cell(entry.field)} | "
            f"{entry.character_count} | {entry.max_characters} | {result.characters_remaining} | "
        )
        row_tail = f"{entry.line_count} | {max_lines} | {lines_remaining} | {state} | {fit} |"
        lines.append(f"{row_head}{row_tail}")

    lines.extend(["", "## Declared copy", ""])
    for entry in plan.entries:
        lines.extend(
            [
                f"### {entry.position}. {entry.destination}: {entry.field}",
                "",
                indented_text(entry.text),
                "",
            ]
        )
        if entry.notes:
            lines.extend([f"**Notes:** {entry.notes}", ""])
    return "\n".join(lines) + "\n"


def render_csv(plan: CopyPlan, assessment: Assessment) -> str:
    """Render declared copy content, budgets, and assessment as a portable CSV table."""
    fields = (
        "position",
        "id",
        "destination",
        "field",
        "character_count",
        "max_characters",
        "characters_remaining",
        "line_count",
        "max_lines",
        "lines_remaining",
        "state",
        "declared_fit",
        "text",
        "notes",
    )
    results = {entry.id: entry for entry in assessment.entries}
    buffer = StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for entry in plan.entries:
        result = results[entry.id]
        writer.writerow(
            {
                "position": entry.position,
                "id": entry.id,
                "destination": entry.destination,
                "field": entry.field,
                "character_count": entry.character_count,
                "max_characters": entry.max_characters,
                "characters_remaining": result.characters_remaining,
                "line_count": entry.line_count,
                "max_lines": entry.max_lines,
                "lines_remaining": result.lines_remaining,
                "state": entry.state,
                "declared_fit": ("within" if result.is_within_declared_limits else "over"),
                "text": entry.text,
                "notes": entry.notes,
            }
        )
    return buffer.getvalue()


def write_bundle(plan: CopyPlan, assessment: Assessment, output_dir: Path) -> None:
    """Write a new portable copy review bundle from declared text and limits."""
    output_dir = Path(output_dir)
    if output_dir.exists():
        raise FileExistsError(f"refusing to overwrite existing output: {output_dir}")

    artifacts = {
        "COPY_REVIEW.md": render_markdown(plan, assessment),
        "copy-matrix.csv": render_csv(plan, assessment),
    }
    output_dir.mkdir(parents=True)
    for name, content in artifacts.items():
        (output_dir / name).write_text(content, encoding="utf-8")

    boundary = INCOMPLETE_BOUNDARY if assessment.status == "incomplete" else DECLARED_BOUNDARY
    manifest = {
        "schema_version": 1,
        "tool": "copyfit",
        "declared_status": assessment.status,
        "boundary": boundary,
        "count_method": "Python Unicode code points (len) and logical lines (splitlines)",
        "release": {
            "title": plan.release.title,
            "artist": plan.release.artist,
            "requirements_basis": plan.release.requirements_basis,
        },
        "assessment": {
            "empty_entry_ids": list(assessment.empty_entry_ids),
            "over_limit_entry_ids": list(assessment.over_limit_entry_ids),
            "unresolved_entry_ids": list(assessment.unresolved_entry_ids),
        },
        "artifacts": {
            name: {
                "sha256": hashlib.sha256(content.encode("utf-8")).hexdigest(),
                "bytes": len(content.encode("utf-8")),
            }
            for name, content in artifacts.items()
        },
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
