"""Execute Journal's real notifier through the configured JMLR process hook."""

import json
from pathlib import Path
from types import SimpleNamespace

import openreview
import pytest


ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
SITE_CONFIG = ROOT / "site_config"
PROCESS = SITE_CONFIG / "python_scripts/invitations/venue/official_comment/process.py"
EICS = "JMLR/Editors_In_Chief"
AES = "JMLR/Paper42/Action_Editors"
AUTHORS = "JMLR/Paper42/Authors"
REVIEWERS = "JMLR/Paper42/Reviewers"
ANON_REVIEWER = "JMLR/Paper42/Reviewer_1"
ALL_READERS = [EICS, AES, AUTHORS, REVIEWERS]


class RecordingClient:
    """Record native requests and model group/ignoreRecipients expansion locally.

    This proves the notifier's request contract, not server or SMTP delivery.
    """

    def __init__(self, note):
        self.note = note
        self.messages = []
        self.groups = {
            EICS: ["~EIC1", "~Overlap1"],
            AES: ["~AE1", "~Overlap1"],
            AUTHORS: ["~Author1", "~Author2"],
            REVIEWERS: [ANON_REVIEWER, "JMLR/Paper42/Reviewer_2"],
            ANON_REVIEWER: ["~Reviewer1"],
            "JMLR/Paper42/Reviewer_2": ["~Reviewer2"],
        }

    def get_note(self, identifier):
        if identifier == "comment":
            return self.note
        assert identifier == "forum"
        return SimpleNamespace(
            id="forum", number=42, content={"title": {"value": "Paper"}},
        )

    def expand(self, recipients):
        members = set()
        for recipient in recipients:
            if recipient in self.groups:
                members.update(self.expand(self.groups[recipient]))
            else:
                members.add(recipient)
        return members

    def post_message(self, **kwargs):
        self.messages.append(kwargs)

    def deliveries(self, message):
        return self.expand(message["recipients"]) - self.expand(
            message.get("ignoreRecipients", [])
        )


def test_routine_eic_submission_and_decision_fyi_optouts_stay_off():
    settings = json.loads((SITE_CONFIG / "openreview.json").read_text())["defaults"]["request_form"]
    assert settings.get("eic_submission_notification", False) is False
    assert settings.get("eic_decision_notification", False) is False


def run_comment(monkeypatch, *, readers=ALL_READERS, sender="~Author1",
                signature=AUTHORS, action="posted", nonreaders=None):
    note = SimpleNamespace(
        id="comment", forum="forum", ddate=3 if action == "deleted" else None,
        tcdate=1, tmdate=2 if action == "edited" else 1,
        readers=list(readers), nonreaders=nonreaders, signatures=[signature],
        content={"title": {"value": "Question"}, "comment": {"value": "Details"}},
    )
    client = RecordingClient(note)
    # Use real Journal methods; replace only the remote configuration lookup.
    journal = openreview.journal.Journal(
        client, "JMLR", "test-key", "contact@example.test", "JMLR", "JMLR",
        settings={"submission_public": False},
    )
    lookups = []

    def configured_journal(actual_client, venue):
        assert actual_client is client
        lookups.append(venue)
        return journal

    monkeypatch.setattr(openreview.journal.JournalRequest, "get_journal", configured_journal)
    namespace = {"openreview": openreview}
    exec(compile(PROCESS.read_text().replace("{{PROD_JOURNAL_ID}}", "JMLR"),
                 str(PROCESS), "exec"), namespace)
    namespace["process"](client, SimpleNamespace(
        note=SimpleNamespace(id="comment"), tauthor=sender,
        invitation="JMLR/Paper42/-/Official_Comment",
    ), None)
    assert lookups == ["JMLR"]
    return client


def test_official_comment_is_documented_with_only_a_notification_process_hook():
    text = (DOCS / "workflow/actions/official-comment.md").read_text()
    assert "paper Authors and\n  paper Action Editors" in text
    assert "should not select Reviewers" in text
    assert "confirmation" in text
    assert "nonreaders" in text
    assert not (DOCS / "workflow/actions/contact-action-editor.md").exists()
    invitation = json.loads((
        SITE_CONFIG / "invitations/venue/official_comment/invitation/invitation.json"
    ).read_text())
    assert set(invitation) == {"content"}
    assert set(invitation["content"]) == {"process_script"}
    assert invitation["content"]["process_script"]["value"].endswith(
        "invitations/venue/official_comment/process.py}}"
    )
    source = PROCESS.read_text()
    assert "JournalRequest.get_journal" in source
    assert "journal.notify_readers(" in source
    assert "notify_eics=False" in source
    assert "client.post_message" not in source
    assert "EMAIL_TEMPLATE_JSON" not in source
    assert not list((SITE_CONFIG / "email_templates/official_comment").glob("*.txt"))


@pytest.mark.parametrize("sender,signature", [
    ("~Author1", AUTHORS), ("~Reviewer1", "~Reviewer1"),
    ("~Reviewer1", ANON_REVIEWER), ("~AE1", AES),
    ("~EIC1", EICS), ("~EIC1", "~EIC1"),
])
@pytest.mark.parametrize("action", ["posted", "edited", "deleted"])
def test_native_confirmation_sender_exclusion_and_comment_lifecycle(
    monkeypatch, sender, signature, action,
):
    client = run_comment(monkeypatch, sender=sender, signature=signature, action=action)
    if action == "deleted":
        assert client.messages == []
        return
    confirmation = action == "posted" and signature != EICS
    assert len(client.messages) == 3 + int(confirmation)
    if confirmation:
        message = client.messages[0]
        assert message["recipients"] == [sender]
        assert "Your official comment" in message["message"]
        assert "ignoreRecipients" not in message
    reader_messages = client.messages[int(confirmation):]
    assert [item["recipients"] for item in reader_messages] == [
        [AUTHORS], [REVIEWERS], [AES],
    ]
    for message in reader_messages:
        assert message["ignoreRecipients"] == [sender]
        assert sender not in client.deliveries(message)
    for message in client.messages:
        assert message["subject"] == f"[JMLR] Official Comment {action} on submission 42: Paper"
        assert "Submission: Paper\nTitle: Question\nComment: Details\n" in message["message"]
        assert "https://openreview.net/forum?id=forum&noteId=comment" in message["message"]
        assert "~" not in message["message"]  # No profile identity in content.
        assert message["replyTo"] == "contact@example.test"
        assert message["signature"] == "JMLR"
        assert message["sender"]["fromName"] == "JMLR"


@pytest.mark.parametrize("readers,expected_groups", [
    ([EICS, AES, AUTHORS], [AUTHORS, AES]),
    ([EICS, AES], [AES, EICS]),
    ([EICS, AES, ANON_REVIEWER], [ANON_REVIEWER, AES]),
    ([EICS, REVIEWERS], [REVIEWERS, EICS]),
    ([AUTHORS, AES], [AUTHORS, AES]),  # notify_eics does not grant EIC access.
    ([EICS], []),
    ([EICS, AUTHORS], [AUTHORS, EICS]),  # Native private-to-EIC route.
])
def test_native_notifier_respects_selected_groups_and_anonymous_reviewers(
    monkeypatch, readers, expected_groups,
):
    client = run_comment(monkeypatch, readers=readers, action="edited")
    assert [message["recipients"] for message in client.messages] == [
        [group] for group in expected_groups
    ]
    assert client.note.readers == readers  # Notification policy never rewrites access.
    allowed = client.expand(expected_groups) - {"~Author1"}
    delivered = set().union(*(client.deliveries(message) for message in client.messages))
    assert delivered == allowed
    assert not delivered & {"~UnrelatedAE1", "~ProductionEditor1", "~UnrelatedUser1"}
    if ANON_REVIEWER in readers:
        assert "~Reviewer1" in delivered
        assert "~Reviewer2" not in delivered


@pytest.mark.parametrize("nonreaders", [["~Overlap1"], [AUTHORS], [ANON_REVIEWER]])
def test_native_reader_requests_exclude_nonreaders(monkeypatch, nonreaders):
    client = run_comment(monkeypatch, nonreaders=nonreaders, action="edited")
    for message in client.messages:
        assert message["ignoreRecipients"] == ["~Author1", *nonreaders]
        assert not client.deliveries(message) & client.expand(nonreaders)


def test_native_overlapping_roles_receive_separate_role_messages(monkeypatch):
    client = run_comment(monkeypatch, readers=[EICS, AES], action="edited")
    assert sum("~Overlap1" in client.deliveries(message) for message in client.messages) == 2
    assert "for which you are an Action Editor" in client.messages[0]["message"]
    assert "serving as Editor-In-Chief" in client.messages[1]["message"]
