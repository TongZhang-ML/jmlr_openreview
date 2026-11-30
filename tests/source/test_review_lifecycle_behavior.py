"""Characterize review callback outcomes while native Journal owns the baseline."""

import os
from pathlib import Path
import sys
from types import SimpleNamespace
from types import ModuleType
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
OPENREVIEW_PY = Path(os.environ.get("JMLR_OPENREVIEW_PY_ROOT", ROOT.parent / "openreview-py")).resolve()
JOURNAL_ROOT = OPENREVIEW_PY / "openreview" / "journal"
PROCESS = ROOT / "site_config/invitations/venue/review/content_process_functions/process.py"
TARGET = ROOT / "site_config/python_scripts/invitations/venue/reviewer_target/common.py"


class NotFound(Exception):
    pass


class FakeBuilder:
    def __init__(self):
        self.expired = []
        self.decisions = []

    def expire_invitation(self, invitation_id):
        self.expired.append(invitation_id)

    def set_note_decision_invitation(self, submission, cdate, duedate):
        self.decisions.append(submission.id)


class FakeJournal:
    def __init__(self):
        self.venue_id = "JMLR"
        self.under_review_venue_id = "JMLR/Under_Review"
        self.invitation_builder = FakeBuilder()
        self.notifications = 0
        self.releases = []

    def notify_readers(self, edit):
        self.notifications += 1

    def get_reviewer_pending_review_id(self):
        return "JMLR/Reviewers/-/Pending_Reviews"

    def get_reviewer_assignment_id(self, number=None):
        return f"JMLR/Paper{number}/Reviewers/-/Assignment" if number else "JMLR/Reviewers/-/Assignment"

    def get_reviewer_assignment_acknowledgement_id(self, number, reviewer_id):
        return f"JMLR/Paper{number}/Reviewer/{reviewer_id}/Acknowledgement"

    def get_release_review_id(self, number):
        return f"JMLR/Paper{number}/-/Release_Review"

    def get_review_id(self, number):
        return f"JMLR/Paper{number}/-/Review"

    def get_number_of_reviewers(self):
        return 3

    def release_reviews_process(self, submission):
        self.releases.append(submission.id)

    def get_ae_decision_id(self, number):
        return f"JMLR/Paper{number}/-/Decision"

    def get_due_date(self, weeks):
        return weeks

    def get_decision_period_length(self):
        return 2

    def get_meta_invitation_id(self):
        return "meta"


class FakeClient:
    def __init__(self, *, first_edit=True, deleted=False, review_count=1):
        self.review = SimpleNamespace(
            id="review-1", tcdate=review_count, forum="forum-1", signatures=["anon-reviewer"],
            invitations=[], ddate=1 if deleted else None,
        )
        self.submission = SimpleNamespace(
            id="forum-1", forum="forum-1", number=1, domain="JMLR", ddate=None,
            content={"venueid": {"value": "JMLR/Under_Review"}},
        )
        self.first_edit = SimpleNamespace(id="edit-1")
        self.current_edit = self.first_edit if first_edit else SimpleNamespace(id="edit-2")
        self.pending = SimpleNamespace(weight=7)
        self.assignments = [
            SimpleNamespace(head="forum-1", tail="~Reviewer1", ddate=None),
            SimpleNamespace(head="forum-2", tail="~Reviewer1", ddate=None),
        ]
        self.groups = {
            "anon-reviewer": SimpleNamespace(members=["~Reviewer1"]),
        }
        self.reviews = {
            "forum-1": [] if deleted else [self.review],
            "forum-2": [],
        }
        if review_count == 3:
            self.reviews["forum-1"] = [
                self.review,
                SimpleNamespace(id="review-2", tcdate=1, ddate=None, signatures=["anon-reviewer-2"]),
                SimpleNamespace(id="review-3", tcdate=2, ddate=None, signatures=["anon-reviewer-3"]),
            ]
            self.groups["anon-reviewer-2"] = SimpleNamespace(members=["~Reviewer2"])
            self.groups["anon-reviewer-3"] = SimpleNamespace(members=["~Reviewer3"])
        self.posted_weights = []
        self.release_requests = []
        self.release_task = None

    def get_note(self, note_id):
        return self.review if note_id == self.review.id else self.submission

    def get_group(self, id):
        return self.groups[id]

    def get_edges(self, invitation, tail=None):
        if invitation.endswith("Pending_Reviews"):
            return [self.pending]
        return self.assignments

    def get_notes(self, forum=None, invitation=None, limit=None):
        if invitation and invitation.endswith(('/Number_of_Expected_Reviewers', '/Decision')):
            return []
        return list(self.reviews.get(forum, []))

    def get_note_edits(self, **_kwargs):
        return [self.first_edit]

    def post_edge(self, edge):
        self.posted_weights.append(edge.weight)

    def get_invitation(self, invitation_id):
        if self.release_task and self.release_task.id == invitation_id:
            return self.release_task
        raise NotFound({"name": "NotFoundError", "status": 404})

    def post_invitation_edit(self, **kwargs):
        self.release_task = kwargs["invitation"]

    def post_note_edit(self, **kwargs):
        assert kwargs["invitation"] == self.release_task.id
        self.release_requests.append(kwargs["note"].forum)


def load_process(journal, native_calls, narrow_calls=None):
    def native_process(client, edit, _invitation):
        native_calls.append(True)
        journal.notify_readers(edit)
        review = client.get_note(edit.note.id)
        pending = client.get_edges(
            invitation=journal.get_reviewer_pending_review_id(),
            tail="~Reviewer1",
        )[0]
        if review.ddate and pending.weight > 0:
            pending.weight += 1
            client.post_edge(pending)
        if edit.id != client.get_note_edits(note_id=review.id)[0].id:
            return
        journal.invitation_builder.expire_invitation(
            journal.get_reviewer_assignment_acknowledgement_id(1, "~Reviewer1")
        )

    fake_openreview = SimpleNamespace(
        api=SimpleNamespace(Invitation=SimpleNamespace, Note=SimpleNamespace),
        journal=SimpleNamespace(
            JournalRequest=SimpleNamespace(get_journal=lambda *_args: journal)
        ),
        tools=SimpleNamespace(get_profile=lambda *_args: SimpleNamespace(id="~Reviewer1")),
        OpenReviewException=NotFound,
    )
    namespace = {
        "openreview": fake_openreview,
        "_native_review_process": native_process,
        "narrow_action_editor_readers": lambda _client, _journal, submission: (
            narrow_calls.append(submission) if narrow_calls is not None else None
        ),
    }
    exec(TARGET.read_text(encoding="utf-8"), namespace)
    exec(TARGET.with_name("review_workflow.py").read_text(encoding="utf-8"), namespace)
    exec(PROCESS.read_text(encoding="utf-8"), namespace)
    return namespace["process"]


def run_case(*, first_edit=True, deleted=False, review_count=1):
    journal = FakeJournal()
    native_calls = []
    narrow_calls = []
    client = FakeClient(
        first_edit=first_edit, deleted=deleted, review_count=review_count
    )
    process = load_process(journal, native_calls, narrow_calls)
    edit = SimpleNamespace(
        id=client.current_edit.id,
        note=SimpleNamespace(id=client.review.id),
        invitation="JMLR/Paper1/-/Review",
    )
    package = ModuleType("openreview")
    journal_package = ModuleType("openreview.journal")
    process_package = ModuleType("openreview.journal.process")
    process_package.review_process = SimpleNamespace(process=lambda *_args: None)
    with patch.dict(sys.modules, {
        "openreview": package,
        "openreview.journal": journal_package,
        "openreview.journal.process": process_package,
    }):
        process(client, edit, SimpleNamespace())
    return journal, client, native_calls, narrow_calls


def test_first_review_preserves_native_side_effects_and_opens_decision():
    journal, client, native_calls, narrow_calls = run_case()
    assert native_calls == [True]
    assert narrow_calls == []
    assert journal.notifications == 1
    assert client.posted_weights == []
    assert len(journal.invitation_builder.expired) == 1
    assert journal.invitation_builder.decisions == ["forum-1"]
    assert journal.releases == []


def test_edit_or_delete_keeps_native_counter_behavior():
    for deleted, expected_weights in ((False, []), (True, [8])):
        journal, client, _native_calls, _narrow = run_case(first_edit=False, deleted=deleted)
        assert journal.notifications == 1
        assert client.posted_weights == expected_weights
        assert journal.invitation_builder.expired == []
        assert journal.invitation_builder.decisions == []
        assert journal.releases == []


def test_third_review_preserves_native_peer_release():
    journal, client, _native_calls, narrow_calls = run_case(review_count=3)
    assert client.release_requests == ["forum-1"]
    assert client.release_task.maxReplies == 1
    assert journal.releases == []
    assert journal.invitation_builder.decisions == ["forum-1"]


def test_jmlr_review_source_has_no_second_counter_owner():
    source = PROCESS.read_text(encoding="utf-8")
    assert "Pending_Reviews" not in source
    assert "get_reviewer_pending_review_id" not in source
    assert "post_edge" not in source
    assert not (ROOT / "site_config/invitations/venue/review/content_post_process_functions/process.py").exists()
    assert not (ROOT / "site_config/python_scripts/invitations/venue/review/pending_count.py").exists()


def test_unchanged_pinned_journal_postprocess_is_the_single_first_review_decrement():
    invitation = (JOURNAL_ROOT / "invitation.py").read_text(encoding="utf-8")
    postprocess = (
        JOURNAL_ROOT / "process/review_post_process.py"
    ).read_text(encoding="utf-8")

    assert "get_process_content('process/review_post_process.py')" in invitation
    assert "if edit.id != review_edits[0].id" in postprocess
    assert "if not review_note.ddate" in postprocess
    assert "pending_review_edge.weight -= 1" in postprocess
    assert "client.post_edge(pending_review_edge)" in postprocess
