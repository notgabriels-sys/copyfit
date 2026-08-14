# Copyfit

Copyfit is a small offline CLI for reviewing **declared** release-copy limits before you paste text into a platform editor. It counts the text you provide, compares it with the character and line limits you provide, and produces a clean Markdown/CSV review bundle.

It is useful for keeping a release description, short blurb, mailing-list subject, artist-page bio, or other delivery copy visible in one reviewable place. It never writes or rewrites your copy, looks up a platform rule, contacts an external service, or publishes anything.

## What it checks

- Each copy entry has a case-insensitively unique ID and a contiguous review position starting at `1`.
- Each entry has a positive, user-declared `max_characters` budget.
- An optional user-declared `max_lines` budget is positive when present.
- Every entry has one explicit review state: `draft`, `review`, or `locked`.
- The text fits the limits you declared.
- Blank text remains visible as incomplete, even if the entry is marked `locked`.

Copyfit's measurement method is intentionally fixed and transparent:

- **Characters** are Python Unicode code points (`len(text)`).
- **Lines** are Python logical lines (`text.splitlines()`).

Platform editors may count grapheme clusters, emojis, pasted formatting, or line breaks differently. Treat a Copyfit result as a local preflight, then confirm the current platform editor yourself.

## Install

Copyfit requires Python 3.11 or later.

```bash
python -m pip install .
```

For development:

```bash
python -m pip install -e .
python -m pytest -q
```

## Quick start

Copy the fictional example, then inspect it without writing anything:

```bash
cp examples/copyfit-example.toml release-copy.toml
copyfit check release-copy.toml
```

Build a new review bundle when the declaration looks right:

```bash
copyfit build release-copy.toml --output review/copyfit-example
```

`build` refuses to overwrite an existing output directory. Use a new directory for each review pass.

## Plan format

Every plan contains one `[release]` table and one or more `[[entries]]` tables. The limit values are yours to declare; Copyfit does not contain built-in platform limits.

```toml
[release]
title = "Example transmission"
artist = "Example Artist"
requirements_basis = "Limits copied manually from the current destination editor before review."

[[entries]]
id = "release-description"
position = 1
destination = "Example release page"
field = "Release description"
text = "A fictional description for a fictional release."
max_characters = 300
max_lines = 4
state = "locked"
notes = ""
```

| Field | Meaning |
| --- | --- |
| `title`, `artist` | Declared release context for the review bundle. |
| `requirements_basis` | Where the user-declared budgets came from, for example a current editor or distributor brief. |
| `id` | A case-insensitively unique stable entry identifier. |
| `position` | A unique, contiguous review order beginning at `1`. |
| `destination`, `field` | Human labels for the intended destination and field. They do not verify a platform or publication target. |
| `text` | The literal copy to measure. Multiline TOML strings are supported. |
| `max_characters` | Required user-declared character budget, measured as Python Unicode code points. |
| `max_lines` | Optional user-declared logical-line budget. Omit it when no line budget was given. |
| `state` | `draft`, `review`, or `locked`. Only nonblank, within-budget `locked` entries can result in `declared`. |
| `notes` | Optional review context. |

## Outputs

`copyfit build` writes exactly three files into the new output directory:

| File | Use |
| --- | --- |
| `COPY_REVIEW.md` | A human-readable matrix plus each declared copy field in full. |
| `copy-matrix.csv` | A portable spreadsheet table with counts, budgets, state, text, and notes. |
| `manifest.json` | Portable metadata, declared boundary, count method, and SHA-256/byte count for each generated artifact. |

The generated artifacts intentionally avoid absolute local paths.

## Exit codes

| Code | Meaning |
| ---: | --- |
| `0` | The plan is structurally valid; every entry is nonblank, within every declared budget, and `locked`. |
| `2` | The plan is structurally valid but has an over-budget, blank, `draft`, or `review` entry. `build` still writes the review bundle. |
| `1` | The plan is invalid or the requested output cannot be written. |

## Boundary

Copyfit does not know a destination's current limits, does not verify the count shown in any live editor, and does not certify publication, metadata, rights, or release readiness. Its `declared` result says only that the written plan meets the written rules you supplied under Copyfit's stated local counting method.

## License

[MIT](LICENSE)
