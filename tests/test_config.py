"""Behavioral tests for declared release-copy plan parsing."""

import pytest

from copyfit import config


def test_measure_text_counts_unicode_code_points_and_logical_lines() -> None:
    """Copy measurements must expose the exact declared counting method."""
    assert config.measure_text("A\nB") == (3, 2)


def test_load_plan_returns_declared_copy_measurements_and_limits(tmp_path) -> None:
    """A valid copy plan must retain declared context, content, and budget values."""
    plan_path = tmp_path / "copy-plan.toml"
    plan_path.write_text(
        """
[release]
title = "Example transmission"
artist = "Example Artist"
requirements_basis = "Artist-declared limits from a current platform editor."

[[entries]]
id = "release-description"
position = 1
destination = "Example platform"
field = "Release description"
text = "First line\\nSecond line"
max_characters = 80
max_lines = 2
state = "locked"
notes = ""
""".strip(),
        encoding="utf-8",
    )

    plan = config.load_plan(plan_path)

    assert plan.release.title == "Example transmission"
    assert plan.entries[0].character_count == 22
    assert plan.entries[0].line_count == 2
    assert plan.entries[0].max_characters == 80
    assert plan.entries[0].max_lines == 2


def test_load_plan_rejects_copy_ids_that_only_differ_by_case(tmp_path) -> None:
    """Exported copy rows need a stable case-insensitively unique identifier."""
    plan_path = tmp_path / "copy-plan.toml"
    plan_path.write_text(
        """
[release]
title = "Example transmission"
artist = "Example Artist"
requirements_basis = "Artist-declared limits from a current platform editor."

[[entries]]
id = "description"
position = 1
destination = "Example platform"
field = "Short description"
text = "First copy field."
max_characters = 80
state = "locked"
notes = ""

[[entries]]
id = "DESCRIPTION"
position = 2
destination = "Example platform"
field = "Long description"
text = "Second copy field."
max_characters = 80
state = "locked"
notes = ""
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="unique"):
        config.load_plan(plan_path)


def test_load_plan_rejects_noncontiguous_copy_positions(tmp_path) -> None:
    """The review order must be complete and start at its first declared entry."""
    plan_path = tmp_path / "copy-plan.toml"
    plan_path.write_text(
        """
[release]
title = "Example transmission"
artist = "Example Artist"
requirements_basis = "Artist-declared limits from a current platform editor."

[[entries]]
id = "short-description"
position = 1
destination = "Example platform"
field = "Short description"
text = "First copy field."
max_characters = 80
state = "locked"
notes = ""

[[entries]]
id = "long-description"
position = 3
destination = "Example platform"
field = "Long description"
text = "Second copy field."
max_characters = 80
state = "locked"
notes = ""
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="positions must be contiguous"):
        config.load_plan(plan_path)


def test_load_plan_rejects_a_nonpositive_declared_character_limit(tmp_path) -> None:
    """A written budget must be positive before its remaining count is meaningful."""
    plan_path = tmp_path / "copy-plan.toml"
    plan_path.write_text(
        """
[release]
title = "Example transmission"
artist = "Example Artist"
requirements_basis = "Artist-declared limits from a current platform editor."

[[entries]]
id = "short-description"
position = 1
destination = "Example platform"
field = "Short description"
text = "First copy field."
max_characters = 0
state = "locked"
notes = ""
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="max_characters"):
        config.load_plan(plan_path)


def test_load_plan_rejects_a_nonpositive_declared_line_limit(tmp_path) -> None:
    """An optional line budget must still be positive when the user declares one."""
    plan_path = tmp_path / "copy-plan.toml"
    plan_path.write_text(
        """
[release]
title = "Example transmission"
artist = "Example Artist"
requirements_basis = "Artist-declared limits from a current platform editor."

[[entries]]
id = "short-description"
position = 1
destination = "Example platform"
field = "Short description"
text = "First copy field."
max_characters = 80
max_lines = 0
state = "locked"
notes = ""
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="max_lines"):
        config.load_plan(plan_path)


def test_load_plan_rejects_an_unknown_declared_copy_state(tmp_path) -> None:
    """An exported status must not silently treat an unknown label as approved copy."""
    plan_path = tmp_path / "copy-plan.toml"
    plan_path.write_text(
        """
[release]
title = "Example transmission"
artist = "Example Artist"
requirements_basis = "Artist-declared limits from a current platform editor."

[[entries]]
id = "short-description"
position = 1
destination = "Example platform"
field = "Short description"
text = "First copy field."
max_characters = 80
state = "archived"
notes = ""
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="state"):
        config.load_plan(plan_path)
