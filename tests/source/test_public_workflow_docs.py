"""Keep public workflow guidance aligned with the supported Journal boundary."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"


def read(relative):
    return (DOCS / relative).read_text(encoding="utf-8")


def words(relative):
    return " ".join(read(relative).split())


def test_external_acceptance_membership_exception_is_documented_consistently():
    owner = words("workflow/actions/reviewer-assignment.md")
    summaries = words("roles/reviewers.md") + " " + words("roles/action-editors.md")
    assert "does not require membership in that base group" in owner
    assert "without requiring current JMLR Reviewer membership" in summaries
    assert "current Reviewer membership, duplicate assignment" not in owner


def test_retired_reviewer_assignment_ui_contracts_are_absent():
    owner = read("workflow/actions/reviewer-assignment.md")
    assert "paper-specific reviewer-count editor" in owner
    assert "JMLR adds no custom multi-reviewer batch status" in owner
    for retired in ("## Multi-reviewer Assignment Batches", "Record that reviewer as `Verified`",
                    "report the batch as", "integer from 1 to 5"):
        assert retired not in owner


def test_author_action_distinctions_are_reachable_from_role_and_inventory():
    lifecycle = words("workflow/lifecycle.md")
    authors = words("roles/authors.md")
    inventory = words("workflow/action-inventory.md")
    for action in ("revision", "withdrawal", "resubmission", "retraction"):
        assert action in lifecycle.lower() and action in authors.lower() and action in inventory.lower()
    assert "A rejected Regular paper" not in lifecycle
    assert "shared track-aware batch" in lifecycle
    assert "Authors are not required to recommend Action Editors" in lifecycle


def test_recruitment_and_contributor_navigation_match_current_surfaces():
    recruitment = words("workflow/role-recruitment.md")
    assert "Recruitment tab" in recruitment
    assert "focused EIC Action Editor manager separately supports direct base-role additions" in recruitment
    for relative in ("workflow/checks.md", "workflow/contributing.md"):
        assert "cd openreview/journal_classical" in read(relative)
