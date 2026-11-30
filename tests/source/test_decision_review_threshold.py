"""JMLR opens Journal's Decision action after one active review."""

from __future__ import annotations

import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PROCESS = (
    ROOT
    / "site_config"
    / "invitations"
    / "venue"
    / "review"
    / "content_process_functions"
    / "process.py"
)
def source() -> str:
    return PROCESS.read_text(encoding="utf-8")


def integer_constants() -> dict[str, int]:
    tree = ast.parse(source())
    constants: dict[str, int] = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        if isinstance(target, ast.Name) and isinstance(node.value, ast.Constant):
            if isinstance(node.value.value, int):
                constants[target.id] = node.value.value
    return constants


def test_one_review_threshold_is_unified_for_every_submission():
    constants = integer_constants()
    assert "DECISION_MINIMUM_REVIEWS" not in constants
    assert "FIRST_SUBMISSION_DECISION_MINIMUM_REVIEWS" not in constants
    assert "RESUBMISSION_DECISION_MINIMUM_REVIEWS" not in constants


def test_threshold_is_track_and_round_independent():
    text = source()
    assert "if not reviews:" in text
    assert "previous_JMLR_submission_url" not in text
    assert "track_id" not in text


def test_journal_reviewer_target_and_decision_builder_are_reused():
    text = source()
    assert "_native_review_process(client, edit, invitation)" in text
    assert "NATIVE_JOURNAL_CALLBACK:process/review_process.py" in text
    assert "journal.invitation_builder.set_note_decision_invitation(" in text
    assert "journal.get_decision_period_length()" in text


def test_existing_decision_and_review_edits_do_not_repeat_threshold_effects():
    text = source()
    assert "if edit.id != review_edits[0].id:" in text
    assert "client.get_invitation(decision_id)" in text
    assert "details.get('name') != 'NotFoundError'" in text


def test_adapter_preserves_native_review_side_effects_without_owning_load():
    text = source()
    for contract in ("start_expected_review_workflow(client, journal, submission, reviews",
                     "NATIVE_JOURNAL_CALLBACK:process/review_process.py"):
        assert contract in text
    assert "journal.get_reviewer_pending_review_id()" not in text
    assert "pending_edges[0].weight += 1" not in text
    assert not (PROCESS.parents[1] / "content_post_process_functions/process.py").exists()
