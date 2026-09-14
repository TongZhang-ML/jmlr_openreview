"""JMLR keeps each submission's records on its own Action Editor group."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest


ROOT = Path(__file__).resolve().parents[2]
HELPER = (
    ROOT / "site_config/python_scripts/invitations/venue/paper_scoped_action_editor_readers.py"
)
REVIEW_PROCESS = ROOT / "site_config/invitations/venue/review/content_process_functions/process.py"
DECISION_APPROVAL = ROOT / "site_config/python_scripts/invitations/venue/decision_approval/postprocess.py"
UNDER_REVIEW = ROOT / "site_config/invitations/venue/under_review/invitation/invitation.json"
UNDER_REVIEW_PROCESS = ROOT / "site_config/python_scripts/invitations/venue/under_review/process.py"
INCLUDE = "# {{PYTHON_SCRIPT_FILE:invitations/venue/paper_scoped_action_editor_readers.py}}"


class Journal:
    venue_id = "JMLR"

    def get_meta_invitation_id(self):
        return "JMLR/-/Edit"

    def get_action_editors_id(self, number=None):
        return "JMLR/Action_Editors" if number is None else f"JMLR/Paper{number}/Action_Editors"

    def get_review_id(self, number=None):
        return f"JMLR/Paper{number}/-/Review"

    def get_revision_id(self, number=None):
        return f"JMLR/Paper{number}/-/Revision"

    def get_ae_decision_id(self, number=None):
        return f"JMLR/Paper{number}/-/Decision"

    def get_withdrawal_id(self, number=None):
        return f"JMLR/Paper{number}/-/Withdrawal"


def load_helper(namespace_extra=None):
    namespace = {"openreview": FakeOpenReview()}
    namespace.update(namespace_extra or {})
    exec(compile(HELPER.read_text(encoding="utf-8"), str(HELPER), "exec"), namespace)
    return namespace["narrow_action_editor_readers"], namespace["openreview"]


class FakeOpenReview:
    def __init__(self):
        self.OpenReviewException = OpenReviewException
        self.api = SimpleNamespace(
            Note=lambda **kwargs: SimpleNamespace(**kwargs),
            Invitation=lambda **kwargs: SimpleNamespace(**kwargs),
        )
        self.tools = SimpleNamespace(get_invitation=lambda client, invitation_id: client.invitations.get(invitation_id))


def note(note_id, readers, invitation="JMLR/-/Submission"):
    return SimpleNamespace(id=note_id, readers=list(readers), invitations=[invitation])


class Client:
    def __init__(self, notes, invitations=None, history=None):
        self.notes = notes
        self.invitations = invitations or {}
        self.history = history or []
        self.note_edits = []
        self.invitation_edits = []
        self.posted_edits = []

    def get_all_notes(self, forum):
        return self.notes

    def get_invitation(self, id):
        invitation = self.invitations.get(id)
        if invitation is None:
            raise OpenReviewException({"name": "NotFoundError", "status": 404})
        return invitation

    def get_invitations(self, replyForum):
        assert replyForum == "forum"
        return [item for item in self.invitations.values() if item is not None]

    def get_note_edits(self, **kwargs):
        assert kwargs == {"note_id": "forum", "sort": "tmdate:asc"}
        return self.history

    def post_note_edit(self, **kwargs):
        self.note_edits.append(kwargs)

    def post_invitation_edit(self, **kwargs):
        self.invitation_edits.append(kwargs)

    def post_edit(self, edit):
        self.posted_edits.append(edit)


def submission(number=7):
    return SimpleNamespace(id="forum", number=number)


def test_venue_wide_action_editors_becomes_the_paper_group():
    client = Client([
        note("submission", ["JMLR", "JMLR/Action_Editors", "JMLR/Paper7/Authors"]),
        note("review", ["JMLR/Editors_In_Chief", "JMLR/Action_Editors", "JMLR/Paper7/Reviewers"]),
    ])
    narrow, _ = load_helper()
    narrow(client, Journal(), submission())
    assert [edit["note"].readers for edit in client.note_edits] == [
        ["JMLR", "JMLR/Paper7/Action_Editors", "JMLR/Paper7/Authors"],
        ["JMLR/Editors_In_Chief", "JMLR/Paper7/Action_Editors", "JMLR/Paper7/Reviewers"],
    ]
    assert all(edit["signatures"] == ["JMLR"] for edit in client.note_edits)


def test_records_without_the_venue_group_are_left_alone():
    client = Client([
        note("already-scoped", ["JMLR", "JMLR/Paper7/Action_Editors"]),
        note("published", ["everyone"]),
    ])
    narrow, _ = load_helper()
    narrow(client, Journal(), submission())
    assert client.note_edits == []


def test_invitation_reader_schema_without_venue_ae_is_left_byte_for_byte_alone():
    readers = {"param": {"items": [
        {"value": "JMLR/Editors_In_Chief", "optional": True},
        {"value": "JMLR/Editors_In_Chief", "optional": True},
        {"value": "JMLR/Paper7/Action_Editors", "optional": True},
    ]}}
    invitation = SimpleNamespace(
        id="JMLR/Paper7/-/Official_Comment", edit={"note": {"readers": readers}}
    )
    client = Client([], {invitation.id: invitation})
    narrow, _ = load_helper()
    narrow(client, Journal(), submission())
    assert client.invitation_edits == []
    assert invitation.edit["note"]["readers"] == readers


def test_a_published_record_is_never_narrowed():
    client = Client([note("public", ["everyone", "JMLR/Action_Editors"])])
    narrow, _ = load_helper()
    narrow(client, Journal(), submission())
    assert client.note_edits == []


def test_paper_invitations_are_rescoped_for_later_releases():
    invitations = {
        "JMLR/Paper7/-/Revision": SimpleNamespace(
            id="JMLR/Paper7/-/Revision",
            edit={"readers": ["JMLR", "JMLR/Action_Editors"]}),
        "JMLR/Paper7/-/Review": SimpleNamespace(
            id="JMLR/Paper7/-/Review",
            edit={"note": {"readers": ["JMLR/Editors_In_Chief", "JMLR/Action_Editors"]}}),
        "JMLR/Paper7/-/Decision": SimpleNamespace(
            id="JMLR/Paper7/-/Decision",
            edit={"note": {"readers": ["JMLR/Paper7/Action_Editors"]}}),
        "JMLR/Paper7/-/Official_Comment": SimpleNamespace(
            id="JMLR/Paper7/-/Official_Comment",
            edit={"note": {"readers": {"param": {"items": [
                {"value": "JMLR/Editors_In_Chief", "optional": True},
                {"value": "JMLR/Action_Editors", "optional": True},
                {"value": "JMLR/Paper7/Action_Editors", "optional": True},
                {"value": "JMLR/Paper7/Authors", "optional": True},
            ]}}}}),
        "JMLR/Paper7/-/Withdrawal": None,
        "JMLR/Paper7/Reviewer_abcd/-/Rating": SimpleNamespace(
            id="JMLR/Paper7/Reviewer_abcd/-/Rating",
            edit={"note": {"readers": ["JMLR/Editors_In_Chief", "JMLR/Action_Editors"]}}),
    }
    client = Client([], invitations)
    narrow, _ = load_helper()
    narrow(client, Journal(), submission())
    assert [edit["invitation"].id for edit in client.invitation_edits] == [
        "JMLR/Paper7/-/Revision",
        "JMLR/Paper7/-/Review",
        "JMLR/Paper7/-/Official_Comment",
        "JMLR/Paper7/Reviewer_abcd/-/Rating",
    ]
    assert client.invitation_edits[0]["invitation"].edit == {
        "readers": ["JMLR", "JMLR/Paper7/Action_Editors"]
    }
    assert client.invitation_edits[1]["invitation"].edit == {
        "note": {"readers": ["JMLR/Editors_In_Chief", "JMLR/Paper7/Action_Editors"]}
    }
    assert client.invitation_edits[2]["invitation"].edit == {
        "note": {"readers": {"param": {"items": [
            {"value": "JMLR/Editors_In_Chief", "optional": True},
            {"value": "JMLR/Paper7/Action_Editors", "optional": True},
            {"value": "JMLR/Paper7/Authors", "optional": True},
        ]}}}
    }
    assert client.invitation_edits[3]["invitation"].edit == {
        "note": {"readers": ["JMLR/Editors_In_Chief", "JMLR/Paper7/Action_Editors"]}
    }


def test_submission_edit_history_is_rescoped_in_place():
    history = [SimpleNamespace(
        id="edit-1",
        readers=["JMLR", "JMLR/Action_Editors", "JMLR/Paper7/Authors"],
        invitation="JMLR/-/Under_Review",
        signatures=["JMLR/Paper7/Authors"],
        note=SimpleNamespace(mdate=1, cdate=2, forum="forum"),
    )]
    client = Client([], history=history)
    narrow, _ = load_helper()
    narrow(client, Journal(), submission())
    assert client.posted_edits == history
    assert history[0].readers == [
        "JMLR", "JMLR/Paper7/Action_Editors", "JMLR/Paper7/Authors"
    ]
    assert (history[0].note.mdate, history[0].note.cdate, history[0].note.forum) == (
        None, None, None
    )
    assert history[0].invitation == "JMLR/-/Edit"
    assert history[0].signatures == ["JMLR"]


class OpenReviewException(Exception):
    pass


def test_one_failing_record_fails_the_privacy_rewrite():
    class Failing(Client):
        def post_note_edit(self, **kwargs):
            if kwargs["note"].id == "first":
                raise RuntimeError("denied")
            super().post_note_edit(**kwargs)

    client = Failing([
        note("first", ["JMLR/Action_Editors"]),
        note("second", ["JMLR/Action_Editors"]),
    ])
    narrow, _ = load_helper()
    with pytest.raises(RuntimeError, match="denied"):
        narrow(client, Journal(), submission())
    assert client.note_edits == []


def test_a_numberless_submission_is_skipped():
    client = Client([note("submission", ["JMLR/Action_Editors"])])
    narrow, _ = load_helper()
    narrow(client, Journal(), SimpleNamespace(id="forum", number=None))
    assert client.note_edits == []


def test_release_owners_run_the_narrowing():
    for path in (UNDER_REVIEW_PROCESS, REVIEW_PROCESS, DECISION_APPROVAL):
        source = path.read_text(encoding="utf-8")
        assert INCLUDE in source
        assert "narrow_action_editor_readers(" in source


def test_under_review_delegates_to_native_before_narrowing():
    events = []
    paper = SimpleNamespace(id="forum", number=7)
    journal = Journal()
    client = SimpleNamespace(get_note=lambda note_id: paper if note_id == "forum" else None)
    namespace = {
        "openreview": SimpleNamespace(journal=SimpleNamespace(
            JournalRequest=SimpleNamespace(
                get_journal=lambda candidate, request_id: journal
                if candidate is client and request_id == "{{PROD_JOURNAL_ID}}" else None
            )
        )),
        "_native_under_review_process": lambda candidate, edit, invitation: events.append(
            ("native", candidate, edit, invitation)
        ),
        "narrow_action_editor_readers": lambda candidate, owner, submission: events.append(
            ("narrow", candidate, owner, submission)
        ),
    }
    exec(UNDER_REVIEW_PROCESS.read_text(encoding="utf-8"), namespace)
    edit = SimpleNamespace(note=SimpleNamespace(id="forum"))
    invitation = SimpleNamespace(id="JMLR/-/Under_Review")

    namespace["process"](client, edit, invitation)

    assert events == [
        ("native", client, edit, invitation),
        ("narrow", client, journal, paper),
    ]


def test_under_review_scopes_the_submission_to_its_own_action_editor():
    import json

    edit = json.loads(UNDER_REVIEW.read_text(encoding="utf-8"))["edit"]
    assert edit["readers"] == [
        "JMLR",
        "JMLR/Action_Editors",
        "JMLR/Paper${2/note/number}/Reviewers",
        "JMLR/Paper${2/note/number}/Authors",
    ]
    readers = edit["note"]["readers"]
    assert "JMLR/Action_Editors" not in readers
    assert "JMLR/Paper${2/number}/Action_Editors" in readers
