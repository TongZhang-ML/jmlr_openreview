from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest


ROOT = Path(__file__).resolve().parents[2]
SITE_CONFIG = ROOT / "site_config"
PROCESS = SITE_CONFIG / "python_scripts/invitations/venue/review_approval/process.py"
HELPER = SITE_CONFIG / "python_scripts/invitations/venue/automatic_eic_approval.py"
NATIVE_WAIT = SITE_CONFIG / "python_scripts/invitations/venue/native_setup_wait.py"
SETTLEMENT = SITE_CONFIG / "python_scripts/invitations/venue/desk_rejection_settlement.py"
ADAPTER = SITE_CONFIG / "invitations/venue/review_approval/invitation/invitation.json"
APPROVAL = "I approve the AE's decision."


class FakeOpenReviewException(Exception):
    pass


class FakeJournal:
    desk_rejected_venue_id = "JMLR/Desk_Rejected"
    under_review_venue_id = "JMLR/Under_Review"
    short_name = "JMLR"

    def __init__(self):
        self.expire_calls = []
        self.invitation_builder = SimpleNamespace(
            expire_paper_invitations=lambda submission: self.expire_calls.append(submission.id)
        )

    def get_action_editors_id(self, *, number, anon=False):
        return f"JMLR/Paper{number}/Action_Editor_" if anon else f"JMLR/Paper{number}/Action_Editors"

    def get_desk_rejection_approval_id(self, *, number):
        return f"JMLR/Paper{number}/-/Desk_Rejection_Approval"

    def get_editors_in_chief_id(self):
        return "JMLR/Editors_In_Chief"

    def get_authors_id(self, number=None):
        return f"JMLR/Paper{number}/Authors" if number else "JMLR/Authors"

    def get_review_approval_id(self, number=None):
        return f"JMLR/Paper{number}/-/Review_Approval"

    def get_reviewer_assignment_id(self, number=None):
        return f"JMLR/Paper{number}/Reviewers/-/Assignment"


class FakeClient:
    def __init__(
        self,
        *,
        signature="JMLR/Paper7/Action_Editor_1",
        selection="Desk Reject",
        existing=(),
        invitation_error=None,
        persist=True,
        reviewer_assignment_misses=0,
        reviewer_assignment_always_missing=False,
        reviewer_assignment_available_without_root=False,
        settle_root_when_reviewer_assignment_ready=False,
    ):
        self.events = []
        self.review_approval = SimpleNamespace(
            id="review-approval-7", forum="forum-7", signatures=[signature],
            readers=["JMLR/Editors_In_Chief", "JMLR/Paper7/Action_Editors"],
            content={"under_review": {"value": selection}},
        )
        self.submission = SimpleNamespace(
            id="forum-7", number=7,
            content={
                "venueid": {"value": "JMLR/Submitted"},
                "title": {"value": "Desk fixture"},
            },
        )
        self.approvals = list(existing)
        self.continued = []
        self.invitation_error = invitation_error
        self.persist = persist
        self.posts = []
        self.messages = []
        self.reviewer_assignment_misses = reviewer_assignment_misses
        self.reviewer_assignment_always_missing = reviewer_assignment_always_missing
        self.reviewer_assignment_available_without_root = (
            reviewer_assignment_available_without_root
        )
        self.settle_root_when_reviewer_assignment_ready = (
            settle_root_when_reviewer_assignment_ready
        )

    def get_note(self, note_id):
        self.events.append(f"get_note:{note_id}")
        notes = {"review-approval-7": self.review_approval, "forum-7": self.submission}
        notes.update({note.id: note for note in self.continued})
        return notes[note_id]

    def get_invitation(self, invitation_id):
        if invitation_id == "JMLR/Paper7/Reviewers/-/Assignment":
            self.events.append("reviewer_assignment_readback")
            if self.reviewer_assignment_always_missing:
                raise FakeOpenReviewException(
                    {"status": 404, "name": "NotFoundError"}
                )
            if self.reviewer_assignment_misses:
                self.reviewer_assignment_misses -= 1
                raise FakeOpenReviewException(
                    {"status": 404, "name": "NotFoundError"}
                )
            if self.settle_root_when_reviewer_assignment_ready:
                self.submission.content["venueid"]["value"] = "JMLR/Under_Review"
            if (
                self.submission.content["venueid"]["value"] != "JMLR/Under_Review"
                and not self.reviewer_assignment_available_without_root
            ):
                raise FakeOpenReviewException(
                    {"status": 404, "name": "NotFoundError"}
                )
            return SimpleNamespace(id=invitation_id)
        self.events.append("native_invitation_readback")
        assert invitation_id == "JMLR/Paper7/-/Desk_Rejection_Approval"
        if self.invitation_error:
            raise self.invitation_error
        return SimpleNamespace(id=invitation_id)

    def get_notes(self, *, forum, invitation):
        assert forum == "forum-7"
        if invitation == "JMLR/Paper7/-/Review_Approval":
            return list(self.continued)
        assert invitation == "JMLR/Paper7/-/Desk_Rejection_Approval"
        self.events.append("approval_readback")
        return list(self.approvals)

    def post_note_edit(self, **kwargs):
        self.events.append("post_approval")
        self.posts.append(kwargs)
        if self.persist:
            approval = kwargs["note"].content["approval"]["value"]
            self.approvals.append(SimpleNamespace(
                forum=kwargs["note"].forum,
                replyto=kwargs["note"].replyto,
                signatures=kwargs["signatures"],
                invitations=[kwargs["invitation"]],
                content=kwargs["note"].content,
            ))
            if approval == APPROVAL:
                self.submission.content["venueid"]["value"] = "JMLR/Desk_Rejected"
                self.review_approval.readers.append("JMLR/Paper7/Authors")
                self.messages.append({"subject": "decision"})
            else:
                self.continued.append(SimpleNamespace(
                    id="continued-7", forum="forum-7",
                    content={"under_review": {"value": "Appropriate for Review"}}
                ))

    def get_messages(self, *, subject):
        assert subject == "[JMLR] Decision for your JMLR submission 7: Desk fixture"
        return list(self.messages)


def load_adapter(
    monkeypatch, *, enabled=True, native_failure=None, settlement_timeout=None
):
    journal = FakeJournal()
    original_constructor = lambda: "original"
    journal_module = SimpleNamespace(Journal=original_constructor)
    journal_module.JournalRequest = SimpleNamespace(get_journal=lambda _client, _id: journal)
    openreview = SimpleNamespace(
        api=SimpleNamespace(Note=lambda **kwargs: SimpleNamespace(**kwargs)),
        OpenReviewException=FakeOpenReviewException,
        journal=journal_module,
    )

    def native_process(client, edit, _invitation):
        client.events.append("native_review_approval")
        if native_failure:
            raise native_failure

    source = PROCESS.read_text(encoding="utf-8")
    source = source.replace(
        "# {{PYTHON_SCRIPT_FILE:invitations/venue/automatic_eic_approval.py}}",
        HELPER.read_text(encoding="utf-8"),
    )
    source = source.replace(
        "# {{PYTHON_SCRIPT_FILE:invitations/venue/native_setup_wait.py}}",
        NATIVE_WAIT.read_text(encoding="utf-8"),
    )
    source = source.replace(
        "# {{PYTHON_SCRIPT_FILE:invitations/venue/desk_rejection_settlement.py}}",
        SETTLEMENT.read_text(encoding="utf-8"),
    )
    source = source.replace(
        "# {{NATIVE_JOURNAL_CALLBACK:process/review_approval_process.py:process:_native_review_approval_process}}",
        "",
    )
    source = source.replace("{{PROD_JOURNAL_ID}}", "journal-request")
    source = source.replace(
        "{{AUTOMATIC_DESK_REJECTION_APPROVAL_JSON}}", "true" if enabled else "false"
    )
    namespace = {
        "openreview": openreview,
        "_native_review_approval_process": native_process,
    }
    exec(compile(source, str(PROCESS), "exec"), namespace)
    if settlement_timeout is not None:
        wait_for_invitation = namespace["wait_for_native_invitation"]
        namespace["wait_for_native_invitation"] = (
            lambda client, invitation_id, message: wait_for_invitation(
                client,
                invitation_id,
                message,
                timeout=settlement_timeout,
                poll_interval=0,
            )
        )
    return namespace["process"], journal_module, original_constructor


def invoke(process, client):
    process(client, SimpleNamespace(note=client.review_approval), SimpleNamespace())


def test_enabled_ae_desk_reject_runs_native_before_exact_standard_approval(monkeypatch):
    process, module, original = load_adapter(monkeypatch)
    journal = module.JournalRequest.get_journal(None, None)
    client = FakeClient()

    invoke(process, client)

    assert client.events.index("native_review_approval") < client.events.index("native_invitation_readback") < client.events.index("post_approval")
    post = client.posts[0]
    assert post["invitation"] == "JMLR/Paper7/-/Desk_Rejection_Approval"
    assert post["signatures"] == ["JMLR/Editors_In_Chief"]
    assert post["await_process"] is True
    assert post["note"].content["approval"]["value"] == APPROVAL
    assert post["note"].content["comment"]["value"]
    assert journal.expire_calls == []
    assert module.Journal is original


def test_disabled_policy_preserves_native_pending_task_without_approval(monkeypatch):
    process, _module, _original = load_adapter(monkeypatch, enabled=False)
    client = FakeClient()

    invoke(process, client)

    assert client.events == ["native_review_approval"]
    assert client.posts == []


@pytest.mark.parametrize("selection", ["Appropriate for Review"])
def test_non_desk_selection_never_enters_automatic_approval(monkeypatch, selection):
    process, _module, _original = load_adapter(monkeypatch)
    client = FakeClient(selection=selection)

    invoke(process, client)

    assert client.events == ["native_review_approval", "get_note:review-approval-7"]
    assert client.posts == []


def test_non_ae_signature_never_enters_automatic_approval(monkeypatch):
    process, _module, _original = load_adapter(monkeypatch)
    client = FakeClient(signature="JMLR/Editors_In_Chief")

    invoke(process, client)

    assert "native_review_approval" in client.events
    assert "native_invitation_readback" not in client.events
    assert client.posts == []


def test_native_failure_posts_nothing_and_restores_journal_constructor(monkeypatch):
    process, module, original = load_adapter(monkeypatch, native_failure=RuntimeError("native failed"))
    client = FakeClient()

    with pytest.raises(RuntimeError, match="native failed"):
        invoke(process, client)

    assert client.posts == []
    assert module.Journal is original


def test_missing_native_invitation_never_synthesizes_approval(monkeypatch):
    process, _module, _original = load_adapter(monkeypatch)
    client = FakeClient(invitation_error=RuntimeError("native invitation failed"))

    with pytest.raises(RuntimeError, match="native invitation failed"):
        invoke(process, client)
    assert client.posts == []


def test_reinvocation_is_idempotent_for_same_review_approval(monkeypatch):
    process, module, _original = load_adapter(monkeypatch)
    journal = module.JournalRequest.get_journal(None, None)
    client = FakeClient(existing=[SimpleNamespace(
        forum="forum-7", replyto="review-approval-7",
        signatures=["JMLR/Editors_In_Chief"],
        invitations=["JMLR/Paper7/-/Desk_Rejection_Approval"],
        content={"approval": {"value": APPROVAL},
                 "comment": {"value": "Automatically approved per JMLR desk-rejection policy."}},
    )])
    client.submission.content["venueid"]["value"] = "JMLR/Desk_Rejected"
    client.review_approval.readers.append("JMLR/Paper7/Authors")
    client.messages.append({"subject": "decision"})

    invoke(process, client)

    assert client.events[0] == "native_review_approval"
    assert client.posts == []
    assert len(client.messages) == 1
    assert journal.expire_calls == []


def test_duplicate_author_notification_is_rejected_without_reprocessing(monkeypatch):
    process, module, _original = load_adapter(monkeypatch)
    journal = module.JournalRequest.get_journal(None, None)
    existing = SimpleNamespace(
        forum="forum-7", replyto="review-approval-7",
        signatures=["JMLR/Editors_In_Chief"],
        invitations=["JMLR/Paper7/-/Desk_Rejection_Approval"],
        content={"approval": {"value": APPROVAL},
                 "comment": {"value": "Automatically approved per JMLR desk-rejection policy."}},
    )
    client = FakeClient(existing=[existing])
    client.submission.content["venueid"]["value"] = "JMLR/Desk_Rejected"
    client.review_approval.readers.append("JMLR/Paper7/Authors")
    client.messages.extend([{"subject": "decision"}, {"subject": "decision"}])

    with pytest.raises(FakeOpenReviewException, match="notification duplicated"):
        invoke(process, client)
    assert journal.expire_calls == []


def test_existing_manual_decline_is_authoritative_and_requires_continued_state(monkeypatch):
    process, module, _original = load_adapter(monkeypatch)
    journal = module.JournalRequest.get_journal(None, None)
    decline = "I don't approve the AE's decision. Submission should be appropriate for review."
    existing = SimpleNamespace(
        forum="forum-7", replyto="review-approval-7",
        signatures=["JMLR/Editors_In_Chief"],
        invitations=["JMLR/Paper7/-/Desk_Rejection_Approval"],
        content={"approval": {"value": decline}, "comment": {"value": "Manual review."}},
    )
    client = FakeClient(existing=[existing])
    client.continued.append(SimpleNamespace(
        id="continued-7", forum="forum-7",
        content={"under_review": {"value": "Appropriate for Review"}}
    ))
    client.submission.content["venueid"]["value"] = "JMLR/Under_Review"

    invoke(process, client)

    assert client.posts == []
    assert client.submission.content["venueid"]["value"] == "JMLR/Under_Review"
    assert journal.expire_calls == []


def test_existing_decline_observes_delayed_native_settlement(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda _seconds: None)
    process, module, _original = load_adapter(monkeypatch)
    journal = module.JournalRequest.get_journal(None, None)
    decline = "I don't approve the AE's decision. Submission should be appropriate for review."
    existing = SimpleNamespace(
        forum="forum-7", replyto="review-approval-7",
        signatures=["JMLR/Editors_In_Chief"],
        invitations=["JMLR/Paper7/-/Desk_Rejection_Approval"],
        content={"approval": {"value": decline},
                 "comment": {"value": "Manual review."}},
    )
    client = FakeClient(
        existing=[existing],
        reviewer_assignment_misses=1,
        settle_root_when_reviewer_assignment_ready=True,
    )
    client.continued.append(SimpleNamespace(
        id="continued-7", forum="forum-7",
        content={"under_review": {"value": "Appropriate for Review"}},
    ))

    invoke(process, client)

    assert client.posts == []
    assert client.submission.content["venueid"]["value"] == "JMLR/Under_Review"
    assert client.events.count("reviewer_assignment_readback") == 2
    assert journal.expire_calls == []


@pytest.mark.parametrize("missing_effect", ["root", "readers", "message"])
def test_approved_note_without_every_native_effect_fails_closed(
    monkeypatch, missing_effect
):
    process, module, _original = load_adapter(monkeypatch)
    journal = module.JournalRequest.get_journal(None, None)
    existing = SimpleNamespace(
        forum="forum-7", replyto="review-approval-7",
        signatures=["JMLR/Editors_In_Chief"],
        invitations=["JMLR/Paper7/-/Desk_Rejection_Approval"],
        content={"approval": {"value": APPROVAL},
                 "comment": {"value": "Automatically approved per JMLR desk-rejection policy."}},
    )
    client = FakeClient(existing=[existing])
    client.submission.content["venueid"]["value"] = "JMLR/Desk_Rejected"
    client.review_approval.readers.append("JMLR/Paper7/Authors")
    client.messages.append({"subject": "decision"})
    if missing_effect == "root":
        client.submission.content["venueid"]["value"] = "JMLR/Submitted"
    elif missing_effect == "readers":
        client.review_approval.readers.remove("JMLR/Paper7/Authors")
    else:
        client.messages.clear()

    with pytest.raises(
        FakeOpenReviewException,
        match="desk-rejection approval outcome did not settle",
    ):
        invoke(process, client)

    assert client.posts == []
    assert journal.expire_calls == []


def test_decline_missing_continuation_fails_without_settlement_write(monkeypatch):
    process, module, _original = load_adapter(monkeypatch)
    journal = module.JournalRequest.get_journal(None, None)
    decline = "I don't approve the AE's decision. Submission should be appropriate for review."
    existing = SimpleNamespace(
        forum="forum-7", replyto="review-approval-7",
        signatures=["JMLR/Editors_In_Chief"],
        invitations=["JMLR/Paper7/-/Desk_Rejection_Approval"],
        content={"approval": {"value": decline}, "comment": {"value": "Manual review."}},
    )
    client = FakeClient(existing=[existing])

    with pytest.raises(FakeOpenReviewException, match="continuation is missing"):
        invoke(process, client)

    assert client.posts == []
    assert journal.expire_calls == []


def test_decline_duplicate_continuation_fails_without_settlement_write(monkeypatch):
    process, module, _original = load_adapter(monkeypatch)
    journal = module.JournalRequest.get_journal(None, None)
    decline = "I don't approve the AE's decision. Submission should be appropriate for review."
    existing = SimpleNamespace(
        forum="forum-7", replyto="review-approval-7",
        signatures=["JMLR/Editors_In_Chief"],
        invitations=["JMLR/Paper7/-/Desk_Rejection_Approval"],
        content={"approval": {"value": decline}, "comment": {"value": "Manual review."}},
    )
    client = FakeClient(existing=[existing])
    client.continued.extend([
        SimpleNamespace(
            id="continued-7", forum="forum-7",
            content={"under_review": {"value": "Appropriate for Review"}},
        ),
        SimpleNamespace(
            id="continued-8", forum="forum-7",
            content={"under_review": {"value": "Appropriate for Review"}},
        ),
    ])

    with pytest.raises(
        FakeOpenReviewException,
        match="continuation duplicated: continued-7, continued-8",
    ):
        invoke(process, client)

    assert client.posts == []
    assert journal.expire_calls == []


def test_decline_reviewer_assignment_timeout_names_continuation_and_does_not_write(
    monkeypatch,
):
    process, module, _original = load_adapter(monkeypatch, settlement_timeout=0)
    journal = module.JournalRequest.get_journal(None, None)
    decline = "I don't approve the AE's decision. Submission should be appropriate for review."
    existing = SimpleNamespace(
        forum="forum-7", replyto="review-approval-7",
        signatures=["JMLR/Editors_In_Chief"],
        invitations=["JMLR/Paper7/-/Desk_Rejection_Approval"],
        content={"approval": {"value": decline}, "comment": {"value": "Manual review."}},
    )
    client = FakeClient(
        existing=[existing], reviewer_assignment_always_missing=True
    )
    client.continued.append(SimpleNamespace(
        id="continued-7", forum="forum-7",
        content={"under_review": {"value": "Appropriate for Review"}},
    ))

    with pytest.raises(
        FakeOpenReviewException,
        match="reviewer assignment for continuation continued-7 did not settle",
    ):
        invoke(process, client)

    assert client.posts == []
    assert journal.expire_calls == []


def test_decline_mismatched_root_names_continuation_and_does_not_write(monkeypatch):
    process, module, _original = load_adapter(monkeypatch)
    journal = module.JournalRequest.get_journal(None, None)
    decline = "I don't approve the AE's decision. Submission should be appropriate for review."
    existing = SimpleNamespace(
        forum="forum-7", replyto="review-approval-7",
        signatures=["JMLR/Editors_In_Chief"],
        invitations=["JMLR/Paper7/-/Desk_Rejection_Approval"],
        content={"approval": {"value": decline}, "comment": {"value": "Manual review."}},
    )
    client = FakeClient(
        existing=[existing], reviewer_assignment_available_without_root=True
    )
    client.continued.append(SimpleNamespace(
        id="continued-7", forum="forum-7",
        content={"under_review": {"value": "Appropriate for Review"}},
    ))

    with pytest.raises(
        FakeOpenReviewException,
        match="continuation continued-7 left submission outside Under Review",
    ):
        invoke(process, client)

    assert client.posts == []
    assert journal.expire_calls == []


def test_missing_approval_readback_fails_after_one_post(monkeypatch):
    process, _module, _original = load_adapter(monkeypatch)
    client = FakeClient(persist=False)

    with pytest.raises(FakeOpenReviewException, match="desk-rejection approval readback failed"):
        invoke(process, client)
    assert len(client.posts) == 1


def test_static_wiring_is_narrow_and_setting_defaults_enabled():
    overlay = json.loads(ADAPTER.read_text(encoding="utf-8"))
    source = PROCESS.read_text(encoding="utf-8")
    settlement = SETTLEMENT.read_text(encoding="utf-8")
    settings = json.loads((SITE_CONFIG / "openreview.json").read_text(encoding="utf-8"))

    assert overlay == {
        "content": {"process_script": {"value": "{{PYTHON_SCRIPT_JSON:invitations/venue/review_approval/process.py}}"}},
        "postprocesses": [],
        "edit": {"invitation": {"edit": {"note": {"content": {"under_review": {
            "description": "Determine whether this submission is appropriate for review at JMLR or should be desk rejected. "
                           "Consider JMLR's submission requirements and the paper's scope and suitability for review."
        }}}}}},
    }
    assert "NATIVE_JOURNAL_CALLBACK:process/review_approval_process.py" in source
    assert source.index("_native_review_approval_process(") < source.index(
        "post_standard_eic_approval"
    )
    assert "run_native_journal_process" not in source
    assert "wait_for_native_invitation(" in source
    assert "'Native desk-rejection approval invitation did not become ready.'" in source
    assert "automatic_eic_approval.py" in source
    assert "desk_rejection_approval_process" not in settlement
    assert "_native_desk_rejection_approval_process" not in settlement
    assert "_native_review_approval_process" not in settlement
    assert "retry_edit" not in settlement
    assert "type(" not in settlement
    assert "expire_paper_invitations(submission)" not in settlement
    assert "get_messages(subject=subject)" in settlement
    assert settings["defaults"]["request_form"]["automatic_desk_rejection_approval"] is True
    for forbidden in ("post_message", "get_desk_rejected_id"):
        assert forbidden not in source
        assert forbidden not in settlement
