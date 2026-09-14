"""Keep approval orchestration, settlement, and post-acceptance code separate."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PYTHON = ROOT / "site_config/python_scripts/invitations/venue"
DECISION = PYTHON / "decision/process.py"
REVIEW_APPROVAL = PYTHON / "review_approval/process.py"
SETTLEMENT = PYTHON / "desk_rejection_settlement.py"
GUIDANCE = PYTHON / "post_acceptance/camera_ready_guidance.py"
DECISION_APPROVAL = PYTHON / "decision_approval/postprocess.py"
AUTOMATIC_APPROVAL = PYTHON / "automatic_eic_approval.py"


def test_review_approval_entrypoint_delegates_settlement():
    source = REVIEW_APPROVAL.read_text(encoding="utf-8")

    assert "def require_desk_rejection_settled" not in source
    assert "{{PYTHON_SCRIPT_FILE:invitations/venue/desk_rejection_settlement.py}}" in source
    assert "NATIVE_JOURNAL_CALLBACK:process/review_approval_process.py" in source
    assert "NATIVE_JOURNAL_CALLBACK:process/desk_rejection_approval_process.py" not in source
    assert len(source.splitlines()) <= 70


def test_post_acceptance_guidance_has_no_automatic_approval_policy():
    source = GUIDANCE.read_text(encoding="utf-8")

    assert "def apply_camera_ready_guidance" in source
    assert "post_standard_eic_approval" not in source
    assert "AUTOMATIC_DECISION_APPROVAL" not in source
    assert not (PYTHON / "decision/camera_ready_guidance.py").exists()


def test_decision_approval_postprocess_is_the_only_guidance_trigger():
    automatic_source = DECISION.read_text(encoding="utf-8")
    approval_source = DECISION_APPROVAL.read_text(encoding="utf-8")

    assert "post_acceptance/camera_ready_guidance.py" not in automatic_source
    assert "post_acceptance/camera_ready_guidance.py" in approval_source
    assert "PYTHON_SCRIPT_JSON" not in approval_source
    assert "NATIVE_JOURNAL_CALLBACK:process/submission_decision_process.py" in automatic_source
    assert "openreview.journal.Journal = lambda" not in automatic_source


def test_automatic_approval_entrypoints_directly_include_the_shared_helper():
    marker = "{{PYTHON_SCRIPT_FILE:invitations/venue/automatic_eic_approval.py}}"

    assert AUTOMATIC_APPROVAL.is_file()
    for path in (DECISION, REVIEW_APPROVAL):
        source = path.read_text(encoding="utf-8")
        assert marker in source
        assert "helper_namespace" not in source
        assert "PYTHON_SCRIPT_JSON:invitations/venue/automatic_eic_approval.py" not in source


def test_settlement_has_one_job_and_runtime_mutation_helper_is_absent():
    settlement = SETTLEMENT.read_text(encoding="utf-8")

    assert "def require_desk_rejection_settled" in settlement
    assert "AUTOMATIC_DESK_REJECTION_APPROVAL" not in settlement
    assert "post_standard_eic_approval" not in settlement
    assert not (PYTHON / "native_journal_process.py").exists()
    assert "openreview.journal.Journal =" not in settlement
    assert "setattr(" not in settlement
    assert "delattr(" not in settlement
    assert "_native_desk_rejection_approval_process" not in settlement
    assert "_native_review_approval_process" not in settlement
    assert "retry_edit" not in settlement
    assert "type(" not in settlement
