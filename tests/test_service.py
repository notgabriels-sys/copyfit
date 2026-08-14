"""Behavioral tests for Copyfit's declared copy assessment."""

from copyfit import config, service


def test_assess_marks_locked_copy_within_its_declared_budgets_as_declared() -> None:
    """Only a locked entry within every declared limit can be a declared fit."""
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

    assessment = service.assess(plan)

    assert assessment.status == "declared"
    assert assessment.entries[0].characters_remaining == 9
    assert assessment.entries[0].lines_remaining == 1
    assert assessment.over_limit_entry_ids == ()


def test_assess_keeps_a_locked_entry_incomplete_when_it_exceeds_declared_limits() -> None:
    """A locked label must not conceal a declared character or line overrun."""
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
                state="locked",
                notes="",
                character_count=18,
                line_count=3,
            ),
        ),
    )

    assessment = service.assess(plan)

    assert assessment.status == "incomplete"
    assert assessment.entries[0].characters_remaining == -1
    assert assessment.entries[0].lines_remaining == -1
    assert assessment.over_limit_entry_ids == ("short-description",)


def test_assess_keeps_within_budget_draft_copy_incomplete() -> None:
    """A field still under review cannot become declared solely by fitting its budget."""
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
                max_lines=None,
                state="review",
                notes="Confirm the first sentence.",
                character_count=11,
                line_count=1,
            ),
        ),
    )

    assessment = service.assess(plan)

    assert assessment.status == "incomplete"
    assert assessment.entries[0].lines_remaining is None
    assert assessment.over_limit_entry_ids == ()
    assert assessment.unresolved_entry_ids == ("short-description",)


def test_assess_keeps_blank_locked_copy_incomplete() -> None:
    """An empty declared field cannot become ready merely by fitting its budgets."""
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

    assessment = service.assess(plan)

    assert assessment.status == "incomplete"
    assert assessment.empty_entry_ids == ("short-description",)
