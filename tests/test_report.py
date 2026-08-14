"""Behavioral tests for Copyfit review outputs."""

import hashlib
import json

import pytest

from copyfit import config, report, service


def test_render_markdown_states_the_declared_counting_boundary_and_budgets() -> None:
    """Human review must expose declared counts without claiming platform-editor verification."""
    plan = config.CopyPlan(
        release=config.Release(
            title="Example transmission",
            artist="Example Artist",
            requirements_basis="Artist-declared limits from a current platform editor.",
        ),
        entries=(
            config.CopyEntry(
                id="short-description",
                position=1,
                destination="Example platform",
                field="Short description",
                text="Short copy.",
                max_characters=20,
                max_lines=2,
                state="locked",
                notes="",
                character_count=11,
                line_count=1,
            ),
        ),
    )

    content = report.render_markdown(plan, service.assess(plan))

    assert "DECLARED COPY REVIEW" in content
    assert "UNICODE CODE POINTS" in content
    assert "PLATFORM EDITOR" in content
    assert (
        "| 1 | short-description | Example platform | Short description | 11 | 20 | 9 |" in content
    )


def test_render_markdown_keeps_over_budget_and_unresolved_copy_visible() -> None:
    """A review must name both a declared limit breach and an unsettled field."""
    plan = config.CopyPlan(
        release=config.Release(
            title="Example transmission",
            artist="Example Artist",
            requirements_basis="Artist-declared limits from a current platform editor.",
        ),
        entries=(
            config.CopyEntry(
                id="short-description",
                position=1,
                destination="Example platform",
                field="Short description",
                text="First\nSecond\nThird",
                max_characters=17,
                max_lines=2,
                state="review",
                notes="Confirm the first line.",
                character_count=18,
                line_count=3,
            ),
        ),
    )

    content = report.render_markdown(plan, service.assess(plan))

    assert "INCOMPLETE DECLARED COPY REVIEW" in content
    assert "Over declared limits: short-description" in content
    assert "Unresolved declared entries: short-description" in content
    assert "    First\n    Second\n    Third" in content


def test_render_markdown_names_blank_declared_copy_as_a_review_gap() -> None:
    """The written review must expose an empty field even when it is marked locked."""
    plan = config.CopyPlan(
        release=config.Release(
            title="Example transmission",
            artist="Example Artist",
            requirements_basis="Artist-declared limits from a current platform editor.",
        ),
        entries=(
            config.CopyEntry(
                id="short-description",
                position=1,
                destination="Example platform",
                field="Short description",
                text="",
                max_characters=20,
                max_lines=2,
                state="locked",
                notes="Write this field before publishing.",
                character_count=0,
                line_count=0,
            ),
        ),
    )

    content = report.render_markdown(plan, service.assess(plan))

    assert "Blank declared copy: short-description" in content


def test_render_csv_exports_declared_counts_limits_and_text() -> None:
    """The spreadsheet export must retain review data without flattening multiline copy."""
    plan = config.CopyPlan(
        release=config.Release(
            title="Example transmission",
            artist="Example Artist",
            requirements_basis="Artist-declared limits from a current platform editor.",
        ),
        entries=(
            config.CopyEntry(
                id="short-description",
                position=1,
                destination="Example platform",
                field="Short description",
                text="First\nSecond",
                max_characters=20,
                max_lines=2,
                state="locked",
                notes="",
                character_count=12,
                line_count=2,
            ),
        ),
    )

    content = report.render_csv(plan, service.assess(plan))

    assert content.splitlines()[0] == (
        "position,id,destination,field,character_count,max_characters,characters_remaining,"
        "line_count,max_lines,lines_remaining,state,declared_fit,text,notes"
    )
    assert (
        '1,short-description,Example platform,Short description,12,20,8,2,2,0,locked,within,"First'
        in content
    )
    assert 'Second",' in content


def test_write_bundle_creates_portable_declared_copy_review_artifacts(tmp_path) -> None:
    """A written review needs the human table, CSV, and manifest in one new folder."""
    plan = config.CopyPlan(
        release=config.Release(
            title="Example transmission",
            artist="Example Artist",
            requirements_basis="Artist-declared limits from a current platform editor.",
        ),
        entries=(
            config.CopyEntry(
                id="short-description",
                position=1,
                destination="Example platform",
                field="Short description",
                text="Short copy.",
                max_characters=20,
                max_lines=2,
                state="locked",
                notes="",
                character_count=11,
                line_count=1,
            ),
        ),
    )
    output_dir = tmp_path / "copy-review"

    report.write_bundle(plan, service.assess(plan), output_dir)

    assert sorted(path.name for path in output_dir.iterdir()) == [
        "COPY_REVIEW.md",
        "copy-matrix.csv",
        "manifest.json",
    ]
    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["declared_status"] == "declared"
    assert manifest["assessment"]["empty_entry_ids"] == []
    markdown = (output_dir / "COPY_REVIEW.md").read_bytes()
    assert manifest["artifacts"]["COPY_REVIEW.md"] == {
        "bytes": len(markdown),
        "sha256": hashlib.sha256(markdown).hexdigest(),
    }
    assert str(tmp_path) not in json.dumps(manifest)


def test_write_bundle_refuses_to_replace_an_existing_copy_review(tmp_path) -> None:
    """A pre-existing output folder must stay untouched rather than be overwritten."""
    plan = config.CopyPlan(
        release=config.Release(
            title="Example transmission",
            artist="Example Artist",
            requirements_basis="Artist-declared limits from a current platform editor.",
        ),
        entries=(
            config.CopyEntry(
                id="short-description",
                position=1,
                destination="Example platform",
                field="Short description",
                text="Short copy.",
                max_characters=20,
                max_lines=2,
                state="locked",
                notes="",
                character_count=11,
                line_count=1,
            ),
        ),
    )
    output_dir = tmp_path / "copy-review"
    output_dir.mkdir()
    marker = output_dir / "keep.txt"
    marker.write_text("preserve", encoding="utf-8")

    with pytest.raises(FileExistsError, match="refusing to overwrite"):
        report.write_bundle(plan, service.assess(plan), output_dir)

    assert marker.read_text(encoding="utf-8") == "preserve"
