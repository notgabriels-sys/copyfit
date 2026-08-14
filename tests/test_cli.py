"""Behavioral tests for Copyfit's command-line contract."""

from copyfit import cli


def test_check_returns_zero_for_locked_copy_within_declared_budget_without_writing(
    tmp_path, capsys
) -> None:
    """A ready declared copy plan must be checked read-only and return success."""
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
text = "Short copy."
max_characters = 20
max_lines = 2
state = "locked"
notes = ""
""".strip(),
        encoding="utf-8",
    )

    result = cli.main(["check", str(plan_path)])

    assert result == 0
    assert "status: declared" in capsys.readouterr().out
    assert sorted(path.name for path in tmp_path.iterdir()) == ["copy-plan.toml"]


def test_check_returns_two_and_names_declared_limit_and_review_gaps(tmp_path, capsys) -> None:
    """A valid plan still needs a nonzero result when copy is over budget or unreviewed."""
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
text = "This field is intentionally too long."
max_characters = 10
state = "locked"
notes = ""

[[entries]]
id = "long-description"
position = 2
destination = "Example platform"
field = "Long description"
text = "Fits its declared budget."
max_characters = 80
state = "review"
notes = "Confirm the last sentence."
""".strip(),
        encoding="utf-8",
    )

    result = cli.main(["check", str(plan_path)])

    output = capsys.readouterr().out
    assert result == 2
    assert "status: incomplete" in output
    assert "over declared limits: short-description" in output
    assert "unresolved declared entries: long-description" in output


def test_build_writes_an_incomplete_review_bundle_and_returns_two(tmp_path, capsys) -> None:
    """An unfinished but valid copy plan deserves a review bundle with a nonzero status."""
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
text = "Short copy."
max_characters = 20
state = "review"
notes = "Confirm the first sentence."
""".strip(),
        encoding="utf-8",
    )
    output_dir = tmp_path / "review"

    result = cli.main(["build", str(plan_path), "--output", str(output_dir)])

    assert result == 2
    assert (output_dir / "COPY_REVIEW.md").is_file()
    assert (output_dir / "copy-matrix.csv").is_file()
    assert (output_dir / "manifest.json").is_file()
    assert "status: incomplete" in capsys.readouterr().out


def test_check_returns_two_and_names_blank_declared_copy(tmp_path, capsys) -> None:
    """A blank locked field must remain visible to command-line review callers."""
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
text = ""
max_characters = 20
state = "locked"
notes = "Write this field before publishing."
""".strip(),
        encoding="utf-8",
    )

    result = cli.main(["check", str(plan_path)])

    output = capsys.readouterr().out
    assert result == 2
    assert "blank declared copy: short-description" in output


def test_check_returns_one_with_a_clear_error_for_an_invalid_copy_plan(tmp_path, capsys) -> None:
    """Malformed declared input must not be mistaken for an incomplete reviewable plan."""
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
text = "Short copy."
max_characters = 0
state = "locked"
notes = ""
""".strip(),
        encoding="utf-8",
    )

    result = cli.main(["check", str(plan_path)])

    captured = capsys.readouterr()
    assert result == 1
    assert captured.out == ""
    expected_error = "copyfit: invalid plan: copy entry max_characters must be greater than zero"
    assert expected_error in captured.err
