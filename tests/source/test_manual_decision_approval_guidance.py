from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest


ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "site_config"
SOURCE = SITE / "python_scripts/invitations/venue/decision_approval/postprocess.py"
GUIDANCE = SITE / "python_scripts/invitations/venue/post_acceptance/camera_ready_guidance.py"
FIELDS = SITE / "python_scripts/invitations/venue/camera_ready_template_fields.py"
NATIVE_WAIT = SITE / "python_scripts/invitations/venue/native_setup_wait.py"
MESSAGE = SITE / "message_templates/author/camera_ready_guidance.txt"
OVERLAY = SITE / "invitations/venue/decision_approval/invitation/invitation.json"


class Journal:
    venue_id = "JMLR"
    short_name = "JMLR"

    def get_camera_ready_revision_id(self, *, number):
        return f"JMLR/Paper{number}/-/Camera_Ready_Revision"

    def get_website_url(self, _key):
        return "https://www.jmlr.org/author-info.html"

    def get_meta_invitation_id(self):
        return "JMLR/-/Edit"

    def get_action_editors_id(self, number=None):
        return "JMLR/Action_Editors" if number is None else f"JMLR/Paper{number}/Action_Editors"

    def get_review_id(self, number=None):
        return f"JMLR/Paper{number}/-/Review"

    def get_ae_decision_id(self, number=None):
        return f"JMLR/Paper{number}/-/Decision"

    def get_withdrawal_id(self, number=None):
        return f"JMLR/Paper{number}/-/Withdrawal"


class Client:
    def __init__(self, *, approval="I approve the AE's decision.", recommendation="Accept as is", updated=False):
        self.approval = SimpleNamespace(
            id="approval", replyto="decision", tcdate=1, tmdate=2 if updated else 1,
            content={"approval": {"value": approval}},
        )
        self.decision = SimpleNamespace(
            id="decision", forum="forum", tcdate=1786838400000,
            content={"recommendation": {"value": recommendation}},
        )
        self.submission = SimpleNamespace(
            id="forum", number=7, tcdate=1784246400000,
            content={
                "title": {"value": "Paper"},
                "authors": {"value": ["Author"]},
                "authorids": {"value": ["~Author1"]},
            },
        )
        self.camera = SimpleNamespace(
            id="JMLR/Paper7/-/Camera_Ready_Revision",
            edit={"note": {"content": {
                "pdf": {"description": "Base camera-ready description"},

            }}},
        )
        self.posts = []
        self.posted_edits = []

    def get_group(self, group_id):
        assert group_id == "JMLR/Paper7/Action_Editors"
        return SimpleNamespace(members=["~Handling_Editor1"])

    def get_profile(self, profile_id):
        assert profile_id == "~Handling_Editor1"
        return SimpleNamespace(content={"names": [{"fullname": "Handling Editor"}]})

    def get_invitations(self, **_kwargs):
        return []

    def get_note(self, note_id):
        return {
            "approval": self.approval,
            "decision": self.decision,
            "forum": self.submission,
        }[note_id]

    def get_all_notes(self, forum):
        assert forum == self.submission.id
        return []

    def get_note_edits(self, **kwargs):
        assert kwargs == {"note_id": self.submission.id, "sort": "tmdate:asc"}
        return []

    def get_invitation(self, invitation_id=None, id=None):
        invitation_id = invitation_id or id
        if invitation_id == self.camera.id:
            return self.camera
        raise RuntimeError({"name": "NotFoundError", "status": 404})

    def post_invitation_edit(self, **kwargs):
        self.posts.append(kwargs)

    def post_edit(self, edit):
        self.posted_edits.append(edit)




def load_process():
    fields = FIELDS.read_text(encoding="utf-8")
    guidance = GUIDANCE.read_text(encoding="utf-8").replace(
        "# {{PYTHON_SCRIPT_FILE:invitations/venue/camera_ready_template_fields.py}}",
        fields,
    ).replace(
        '"{{MESSAGE_TEMPLATE_JSON:author/camera_ready_guidance.txt}}"',
        repr(MESSAGE.read_text(encoding="utf-8")),
    )
    guidance = guidance.replace(
        "# {{PYTHON_SCRIPT_FILE:invitations/venue/native_setup_wait.py}}",
        NATIVE_WAIT.read_text(encoding="utf-8"),
    )
    source = SOURCE.read_text(encoding="utf-8").replace(
        "# {{PYTHON_SCRIPT_FILE:invitations/venue/post_acceptance/camera_ready_guidance.py}}",
        guidance,
    ).replace("{{PROD_JOURNAL_ID}}", "request")
    journal = Journal()
    openreview = SimpleNamespace(
        journal=SimpleNamespace(JournalRequest=SimpleNamespace(
            get_journal=lambda _client, request_id: journal if request_id == "request" else None,
        )),
        OpenReviewException=RuntimeError,
    )
    namespace = {"openreview": openreview}
    exec(compile(source, str(SOURCE), "exec"), namespace)
    return namespace["process"]


def invoke(client):
    load_process()(
        client,
        SimpleNamespace(note=SimpleNamespace(id="approval")),
        SimpleNamespace(id="JMLR/Paper7/-/Decision_Approval"),
    )


@pytest.mark.parametrize("recommendation", ("Accept as is", "Accept with minor revision"))
@pytest.mark.parametrize("old_guidance", ("", "\n\nOfficial JMLR Author Guidelines:\nPrevious guidance."))
def test_manual_acceptance_applies_jmlr_guidance_once(recommendation, old_guidance):
    client = Client(recommendation=recommendation)
    pdf = client.camera.edit["note"]["content"]["pdf"]
    pdf["description"] = pdf.get("description", "") + old_guidance

    invoke(client)
    invoke(client)

    assert len(client.posts) == 1
    content = client.camera.edit["note"]["content"]
    assert "track_id" not in content
    assert r"\editor{Handling Editor}" in content["pdf"]["description"]
    assert "**Prepare your PDF**" in content["pdf"]["description"]
    assert "Official JMLR Author Guidelines" in content["pdf"]["description"]
    assert "Previous guidance." not in content["pdf"]["description"]


@pytest.mark.parametrize(
    "client",
    (
        Client(approval="I don't approve the AE's decision. The AE needs to revise their decision."),
        Client(recommendation="Reject"),
        Client(updated=True),
    ),
)
def test_decline_rejection_and_updated_approval_do_not_touch_camera_guidance(client):
    invoke(client)

    assert client.posts == []


def test_generated_paper_scoped_approval_invitation_owns_the_callback():
    overlay = json.loads(OVERLAY.read_text(encoding="utf-8"))

    assert overlay["postprocesses"] == []
    postprocesses = overlay["edit"]["invitation"]["postprocesses"]
    assert len(postprocesses) == 1
    assert "decision_approval/postprocess.py" in postprocesses[0]["script"]
