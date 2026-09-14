"""The durable JMLR camera-ready design reflects the approved workflow."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/workflow/actions/camera-ready-revision.md"


def test_camera_ready_design_owns_the_reduced_author_material_contract():
    design = DOC.read_text(encoding="utf-8")
    lowered = design.lower()
    compact = " ".join(design.split())

    assert "Final PDF | Required" in design
    assert "Supplementary material | Optional" in design
    assert "contains only the two material fields above" in design
    assert "All tracks, including OSS, use this same form" in compact
    assert "optional ZIP supplement for software; a software upload is not required" in compact
    assert "submission metadata, not a third camera-ready material field" in compact
    assert "final publication author list" not in lowered
    assert "reorder" not in lowered


def test_camera_ready_design_uses_official_comments_for_minor_revision():
    design = DOC.read_text(encoding="utf-8")

    assert "Accept with minor revision" in design
    assert "revision-summary Official Comment" in design
    assert "The author does not select Reviewers\nor public readers" in design
    assert "the Action Editor does not approve it" in design
    assert "Reviewers do not re-review the paper" in design


def test_messages_link_to_forms_that_own_exact_paper_metadata():
    design = DOC.read_text(encoding="utf-8")
    compact = " ".join(design.split())

    assert "jmlr_or.sty" in design
    assert "sample_or.tex" in design
    assert "\\jmlropenreviewdates{...}" in design
    assert "same JMLR format\ninstructions and configured Author Guidelines given to the author" in design
    assert "https://www.jmlr.org/format/authors-guide.html" in design
    assert "describe the general formatting rules for authors and Action Editors" in compact
    assert "https://raw.githubusercontent.com/JmlrOrg/jmlr-style-file/master/jmlr_or.sty" in design
    assert "https://raw.githubusercontent.com/JmlrOrg/jmlr-style-file/master/sample_or.tex" in design
    assert (
        "Camera Ready Revision form. It links the Guide, canonical style, "
        "and canonical sample"
    ) in compact
    assert "Camera Ready Verification form repeats the exact dates" in compact
    assert "accepted-decision email, author upload form, Action Editor email" not in compact
    assert (
        "Where the general page differs from the paper-specific OpenReview "
        "instructions, the paper form governs"
        in compact
    )
    assert "does not render an Editor line" in design
    assert "displays these values" in design
    assert "paper-specific JMLR\n  URL" in design
    assert (
        "does not ask the Action Editor to compare or approve a separate author list"
        in " ".join(design.split())
    )
