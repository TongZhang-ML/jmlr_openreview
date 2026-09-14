from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "site_config"
JOURNAL = ROOT.parent / "journal"


def test_obsolete_automatic_production_change_notice_sources_are_absent():
    forbidden = (
        "python_scripts/invitations/venue/production_change_notification/postprocess.py",
        "email_templates/production_editor/production_change.txt",
        "email_templates/production_editor/production_change_subject.txt",
        "invitations/venue/eic_revision/invitation/invitation.json",
        "invitations/venue/retraction_approval/invitation/invitation.json",
    )
    for relative in forbidden:
        assert not (SITE / relative).exists(), f"obsolete JMLR owner returned: {relative}"


def test_journal_remains_the_sole_owner_of_native_post_acceptance_actions():
    invitation_source = (JOURNAL / "invitation.py").read_text(encoding="utf-8")
    accepted_process = (
        JOURNAL / "process/accepted_submission_process.py"
    ).read_text(encoding="utf-8")
    retraction_process = (
        JOURNAL / "process/retraction_approval_process.py"
    ).read_text(encoding="utf-8")
    revision_process = (
        JOURNAL / "process/eic_revision_process.py"
    ).read_text(encoding="utf-8")

    for expected in (
        "def set_eic_revision_invitation(self):",
        "process/eic_revision_process.py",
        "def set_retraction_approval_invitation(self):",
        "process/retraction_approval_process.py",
        "'enum': ['Yes', 'No']",
    ):
        assert expected in invitation_source
    assert "set_note_retraction_invitation(note)" in accepted_process
    assert "set_note_eic_revision_invitation(note)" in accepted_process
    assert "client.post_message(" in retraction_process
    assert "get_authors_id" in retraction_process
    assert "client.post_note_edit(" in revision_process


def test_public_contract_requires_manual_eic_contact_without_a_new_pe_state():
    retraction = (ROOT / "docs/workflow/actions/retraction.md").read_text(
        encoding="utf-8"
    )
    publication = (ROOT / "docs/workflow/actions/publication.md").read_text(
        encoding="utf-8"
    )
    policies = (ROOT / "docs/workflow/editorial-policies.md").read_text(
        encoding="utf-8"
    )
    pe_console = (
        ROOT / "docs/workflow/consoles/production-editor.md"
    ).read_text(encoding="utf-8")

    for text in (retraction, publication, policies, pe_console):
        prose = " ".join(text.split())
        assert "responsible EIC" in prose
        assert "no automatic Production Editor" in prose
    assert "Retraction Approval = Yes" in policies
    assert "Retraction Approval = No" in policies
    assert "OpenReview sends no initial handoff email" in " ".join(policies.split())
    assert "no new row, control, task, acknowledgement, or state" in pe_console
