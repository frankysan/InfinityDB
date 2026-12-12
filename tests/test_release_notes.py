from __future__ import annotations

from datetime import date

import pytest

from infinity_db import __version__
from infinity_db.web.release_notes import (
    ReleaseNotesError,
    load_release_notes,
    parse_release_notes,
    render_release_notes_html,
)


def test_checked_in_changelog_parses_current_and_historical_releases() -> None:
    all_releases = load_release_notes()
    releases = tuple(release for release in all_releases if release.released_on is not None)

    assert releases[0].version == __version__
    assert releases[0].sections[0].heading == "Player summary"

    release_130 = next(release for release in releases if release.version == "1.3.0")
    assert release_130.released_on == date(2026, 11, 28)
    assert any(
        "side-by-side Unit comparison" in item
        for group in release_130.sections[0].children for item in group
    )
    assert [section.heading for section in release_130.detail_sections] == [
        "Added", "Changed", "Fixed", "Upgrade notes",
    ]

    release_122 = next(release for release in releases if release.version == "1.2.2")
    assert release_122.released_on == date(2026, 11, 26)
    assert any("General profiles" in item for item in release_122.player_summary)
    assert [section.heading for section in release_122.detail_sections] == [
        "Added", "Changed", "Fixed",
    ]

    release_121 = next(release for release in releases if release.version == "1.2.1")
    assert release_121.released_on == date(2026, 11, 25)
    assert any("Shadowcrow Operator" in item for item in release_121.player_summary)
    assert [section.heading for section in release_121.detail_sections] == ["Changed"]

    release_120 = next(release for release in releases if release.version == "1.2.0")
    assert release_120.released_on == date(2026, 11, 23)
    assert any("ITS Season 17" in item and "ITS Season 18" in item
               for item in release_120.player_summary)
    assert [section.heading for section in release_120.detail_sections] == [
        "Added", "Changed", "Fixed", "Upgrade notes",
    ]
    assert all(release.version is not None for release in releases)

    release_110 = next(release for release in releases if release.version == "1.1.0")
    assert release_110.released_on == date(2026, 11, 15)
    assert any("Expanded Unit Explorer" in item for item in release_110.player_summary)
    assert [section.heading for section in release_110.detail_sections] == [
        "Added", "Changed", "Fixed", "Upgrade notes",
    ]

    prior = next(release for release in releases if release.version == "1.0.1")
    assert prior.released_on == date(2026, 11, 9)
    assert any(
        "Added the ability to save scenario maps" in item
        for item in prior.player_summary
    )
    previous = next(release for release in releases if release.version == "1.0.0")
    assert previous.released_on == date(2026, 11, 7)
    assert any("Expanded the N5.3 reference" in item for item in previous.player_summary)

    release_0101 = next(release for release in releases if release.version == "0.10.1")
    assert release_0101.released_on == date(2026, 10, 10)
    assert any("scenarios" in item for item in release_0101.player_summary)
    assert [section.heading for section in previous.detail_sections] == [
        "Added",
        "Changed",
        "Fixed",
        "Upgrade notes",
    ]
    assert all(release.sections[0].heading == "Player summary" for release in releases)

    release_091 = next(release for release in releases if release.version == "0.9.1")
    assert release_091.released_on == date(2026, 9, 30)
    assert [section.heading for section in release_091.detail_sections] == [
        "Changed",
        "Fixed",
        "Upgrade notes",
    ]


@pytest.mark.parametrize("heading", ["## Unreleased", "## [Unreleased]"])
def test_release_notes_accepts_both_unreleased_headings(heading: str) -> None:
    releases = parse_release_notes(
        f"# Changelog\n\n{heading}\n\n### Player summary\n\n- Upcoming change.\n"
    )
    assert len(releases) == 1
    assert releases[0].version is None
    assert releases[0].player_summary == ("Upcoming change.",)


def test_named_pending_release_retains_version_and_finalizes_without_changing_content() -> None:
    markdown = (
        "# Changelog\n\n## [1.0.1] - Unreleased\n\n"
        "### Player summary\n\n- Added saveable scenario maps.\n\n"
        "### Fixed\n\n- Restored local builds.\n\n"
        "## [1.0.0] - 2026-11-07\n\n### Player summary\n\n- Earlier release.\n"
    )
    pending, previous = parse_release_notes(markdown)
    assert pending.version == pending.label == "1.0.1"
    assert pending.released_on is None
    assert previous.released_on == date(2026, 11, 7)
    rendered = render_release_notes_html((pending,))
    assert 'id="changes-1-0-1"' in rendered
    assert '<h2 class="detail-heading">Version 1.0.1</h2>' in rendered
    assert '<span class="detail-source changes-release-date">Unreleased</span>' in rendered
    assert (
        'class="surface surface--clipped changes-release '
        'surface--highlighted changes-release--unreleased"'
        in rendered
    )
    assert "<time" not in rendered

    finalized, unchanged_previous = parse_release_notes(
        markdown.replace("[1.0.1] - Unreleased", "[1.0.1] - 2026-11-10")
    )
    assert finalized.sections == pending.sections
    assert finalized.version == pending.version
    assert finalized.released_on == date(2026, 11, 10)
    assert unchanged_previous == previous
    finalized_html = render_release_notes_html((finalized,))
    assert 'id="changes-1-0-1"' in finalized_html
    assert 'datetime="2026-11-10"' in finalized_html
    assert "changes-release--unreleased" not in finalized_html


@pytest.mark.parametrize(
    "first, second",
    [
        ("## [1.0.0] - 2026-11-07", "## [1.0.1] - Unreleased"),
        ("## [Unreleased]", "## [1.0.1] - Unreleased"),
        ("## [1.0.1] - Unreleased", "## [1.0.2] - Unreleased"),
        ("## [1.0.1] - Unreleased", "## [Unreleased]"),
    ],
)
def test_pending_release_is_the_only_pending_heading_and_comes_first(
    first: str, second: str,
) -> None:
    with pytest.raises(ReleaseNotesError, match="must be the first release heading"):
        parse_release_notes(
            f"# Changelog\n\n{first}\n\n### Player summary\n\n- First change.\n\n"
            f"{second}\n\n### Player summary\n\n- Second change.\n"
        )


@pytest.mark.parametrize("heading", ["## [Unreleased]", "## [1.0.1] - Unreleased"])
def test_pending_operator_changes_remain_visible(heading: str) -> None:
    releases = parse_release_notes(
        f"# Changelog\n\n{heading}\n\n"
        "### Player summary\n\n- No player-facing changes.\n\n"
        "### Changed\n\n- **Deployment:** Updated operator instructions.\n"
    )
    assert len(releases) == 1
    assert "Updated operator instructions." in render_release_notes_html(releases)


@pytest.mark.parametrize(
    "heading", ["## Unreleased", "## [Unreleased]", "## [1.0.1] - Unreleased"],
)
@pytest.mark.parametrize(
    "empty_content",
    ["", "\n### Player summary\n", "\n### Player summary\n\n- No player-facing changes.\n"],
)
def test_empty_unreleased_is_omitted_from_release_history(
    heading: str, empty_content: str,
) -> None:
    releases = parse_release_notes(
        "# Changelog\n\n"
        f"{heading}\n{empty_content}\n"
        "## [0.10.1] - 2026-10-10\n\n"
        "### Player summary\n\n- Historical update.\n"
    )
    assert len(releases) == 1
    assert releases[0].version == "0.10.1"
    rendered = render_release_notes_html(releases)
    assert 'id="changes-unreleased"' not in rendered
    assert 'id="changes-0-10-1"' in rendered
    assert "Historical update." in rendered


@pytest.mark.parametrize(
    "heading", ["## Unreleased", "## [Unreleased]", "## [1.0.1] - Unreleased"],
)
def test_changelog_with_only_empty_unreleased_has_no_rendered_releases(
    heading: str,
) -> None:
    releases = parse_release_notes(f"# Changelog\n\n{heading}\n")
    assert releases == ()
    assert render_release_notes_html(releases) == ""


def test_changelog_still_requires_a_release_heading() -> None:
    with pytest.raises(ReleaseNotesError, match="no release headings"):
        parse_release_notes("# Changelog\n\nNo releases yet.\n")


def test_unreleased_operator_changes_remain_visible_with_no_player_changes() -> None:
    releases = parse_release_notes(
        "# Changelog\n\n## [Unreleased]\n\n"
        "### Player summary\n\n- No player-facing changes.\n\n"
        "### Changed\n\n- **Deployment:** Updated operator instructions.\n\n"
        "## [0.10.1] - 2026-10-10\n\n"
        "### Player summary\n\n- Historical update.\n"
    )
    assert len(releases) == 2
    assert releases[0].version is None
    rendered = render_release_notes_html(releases)
    assert 'id="changes-unreleased"' in rendered
    assert "Updated operator instructions." in rendered


def test_published_releases_still_require_content() -> None:
    with pytest.raises(ReleaseNotesError, match="no release-note sections"):
        parse_release_notes("# Changelog\n\n## [0.10.1] - 2026-10-10\n")


def test_release_notes_renderer_escapes_text_and_preserves_supported_inline_markup() -> None:
    releases = parse_release_notes(
        """# Changelog

## Unreleased

### Player summary

- Render `safe-code` and escape <script>alert(1)</script>.

### Added

- **Web frontend:** Detailed note.

## [1.2.3] - 2026-10-05

### Player summary

- Historical summary.

### Fixed

- Historical note.
"""
    )

    rendered = render_release_notes_html(releases)

    assert (
        '<article class="surface surface--clipped changes-release '
        'surface--highlighted changes-release--unreleased"'
        in rendered
    )
    assert (
        '<section class="surface-body surface-body--inset '
        'surface-body--flow changes-player-summary">' in rendered
    )
    assert "<h3>For players</h3>" not in rendered
    assert "<code>safe-code</code>" in rendered
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in rendered
    assert "<script>alert(1)</script>" not in rendered
    assert '<details class="changes-details">' in rendered
    assert "<strong>Web frontend:</strong> Detailed note." in rendered
    assert 'datetime="2026-10-05">October 5, 2026</time>' in rendered


def test_release_notes_support_one_level_of_nested_bullets() -> None:
    releases = parse_release_notes(
        "# Changelog\n\n## [Unreleased]\n\n"
        "### Player summary\n\n"
        "- New feature.\n"
        "- **Performance improvements:**\n"
        "  - Faster search.\n"
        "  - Faster `catalog` loading.\n"
        "    Escaped <detail>.\n"
        "- Fixed a bug.\n\n"
        "### Changed\n\n"
        "- **Performance improvements:**\n"
        "  - **Web backend:** Prebuilt indexes.\n"
    )
    summary = releases[0].sections[0]
    assert summary.items == ("New feature.", "**Performance improvements:**", "Fixed a bug.")
    assert summary.children == (
        (), ("Faster search.", "Faster `catalog` loading. Escaped <detail>."), (),
    )
    rendered = render_release_notes_html(releases)
    assert (
        "<li><strong>Performance improvements:</strong><ul>"
        "<li>Faster search.</li>"
        "<li>Faster <code>catalog</code> loading. Escaped &lt;detail&gt;.</li>"
        "</ul></li><li>Fixed a bug.</li>"
    ) in rendered
    assert (
        "<li><strong>Performance improvements:</strong><ul>"
        "<li><strong>Web backend:</strong> Prebuilt indexes.</li></ul></li>"
    ) in rendered


@pytest.mark.parametrize("items", [
    "  - Orphaned child.",
    "- Parent.\n  - Child.\n    - Unsupported deeper list.",
])
def test_release_notes_parser_rejects_unsupported_nested_bullets(items: str) -> None:
    with pytest.raises(ReleaseNotesError, match="Unsupported changelog structure"):
        parse_release_notes(
            f"# Changelog\n\n## [Unreleased]\n\n### Player summary\n\n{items}\n"
        )


def test_release_notes_parser_rejects_duplicate_nested_bullets() -> None:
    with pytest.raises(ReleaseNotesError, match="contains duplicate items"):
        parse_release_notes(
            "# Changelog\n\n## [Unreleased]\n\n### Player summary\n\n"
            "- Parent.\n  - Same child.\n  - Same child.\n"
        )


def test_release_notes_parser_requires_player_summary_first() -> None:
    with pytest.raises(ReleaseNotesError, match="must begin with a Player summary"):
        parse_release_notes(
            """# Changelog

## Unreleased

### Added

- Detailed note.
"""
        )


def test_release_notes_parser_rejects_duplicate_items_within_a_section() -> None:
    with pytest.raises(ReleaseNotesError, match="contains duplicate items"):
        parse_release_notes(
            """# Changelog

## Unreleased

### Player summary

- Visible summary.

### Added

- Added the same thing.
- Added the same thing.
"""
        )


def test_release_notes_parser_rejects_unsupported_structure_inside_a_release() -> None:
    with pytest.raises(ReleaseNotesError, match="Unsupported changelog structure"):
        parse_release_notes(
            """# Changelog

## Unreleased

### Player summary

- Visible summary.

This paragraph would otherwise disappear from the browser page.
"""
        )
