"""Accepted handoff waits for Journal and preserves its retry contract."""

from pathlib import Path
from types import SimpleNamespace
from copy import deepcopy

import pytest


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "site_config/python_scripts/invitations/venue/accepted/postprocess.py"
HELPER = ROOT / "site_config/python_scripts/invitations/venue/native_setup_wait.py"
PE_FILES = ROOT / "site_config/python_scripts/invitations/venue/production_editor_final_files.py"
REVIEW_READERS = ROOT / "site_config/python_scripts/invitations/venue/accepted_review_readers.py"
METADATA = ROOT / "site_config/python_scripts/invitations/venue/camera_ready_template_fields.py"


class Missing(Exception):
    status_code = 404


class StructuredMissing(Exception):
    def __init__(self):
        super().__init__({"name": "NotFoundError", "message": "hostile", "status": 404})


def load_waiter():
    namespace = {
        "openreview": SimpleNamespace(OpenReviewException=RuntimeError),
    }
    exec(compile(HELPER.read_text(encoding="utf-8"), str(HELPER), "exec"), namespace)
    wait = namespace["wait_for_native_invitation"]
    return lambda client, invitation_id, timeout=30, poll_interval=1: wait(
        client, invitation_id, "Accepted JMLR paper setup did not become ready.",
        timeout, poll_interval,
    )


@pytest.mark.parametrize("missing", [Missing(), StructuredMissing()])
def test_waiter_retries_only_not_found_and_returns_native_invitation(monkeypatch, missing):
    expected = object()
    values = iter([missing, missing, expected])
    client = SimpleNamespace(get_invitation=lambda _id: (
        (_ for _ in ()).throw(value) if isinstance((value := next(values)), Exception) else value
    ))
    monkeypatch.setattr("time.sleep", lambda _seconds: None)
    assert load_waiter()(client, "JMLR/Paper1/-/EIC_Revision") is expected


def test_waiter_does_not_hide_transport_or_authorization_errors():
    class Transport(Exception):
        pass
    client = SimpleNamespace(get_invitation=lambda _id: (_ for _ in ()).throw(Transport()))
    with pytest.raises(Transport):
        load_waiter()(client, "JMLR/Paper1/-/EIC_Revision")

    unauthorized = Exception({"name": "ForbiddenError", "message": "hostile", "status": 403})
    client = SimpleNamespace(get_invitation=lambda _id: (_ for _ in ()).throw(unauthorized))
    with pytest.raises(Exception) as caught:
        load_waiter()(client, "JMLR/Paper1/-/EIC_Revision")
    assert caught.value is unauthorized


def test_waiter_has_bounded_generic_timeout(monkeypatch):
    times = iter([0, 0, 2])
    monkeypatch.setattr("time.monotonic", lambda: next(times))
    monkeypatch.setattr("time.sleep", lambda _seconds: None)
    client = SimpleNamespace(get_invitation=lambda _id: (_ for _ in ()).throw(Missing()))
    with pytest.raises(RuntimeError, match="setup did not become ready"):
        load_waiter()(client, "JMLR/Paper1/-/EIC_Revision", timeout=1)


def test_accepted_callback_repairs_native_invitation_creates_metadata_then_grants_access():
    source = SOURCE.read_text(encoding="utf-8")
    assert "remove_resubmission_revision_fields(" in source
    assert "grant_production_editor_final_file_access" in source
    assert "post_note_edit(" in PE_FILES.read_text(encoding="utf-8")
    assert "Publication_Status" not in source
    assert "Publication_State" in source
    assert "Publication_Metadata" in source
    assert "get_jmlr_publication_metadata" in source
    assert "publication_handoff" not in source
    assert "post_message(" not in source
    assert "openreview.api.Invitation" not in source
    assert "Download_Publication_Files" not in source


class Record:
    forum = None
    replyto = None
    content = None

    def __init__(self, **values):
        self.__dict__.update(values)


class FakeClient:
    def __init__(self):
        self.invitation_posts = []
        self.note_posts = []
        self.messages = []
        self.edges = []
        self.next_edge_id = 1
        self.submission = Record(
            id="forum-7", number=7, cdate=1_700_000_000_000,
            tcdate=1_700_000_000_000,
            content={
                "title": {"value": "A paper"}, "abstract": {"value": "Abstract"},
                "authors": {"value": ["Author"]}, "authorids": {"value": ["~Author1"]},
                "pdf": {"value": "/pdf"},
                "supplementary_material": {"value": "/supplement"},
            },
        )
        self.decision = Record(
            cdate=1_710_000_000_000, tcdate=1_710_000_000_000,
            content={"recommendation": {"value": "Accept as is"}},
        )
        self.access_grants = []

    def get_note(self, _note_id):
        return self.submission

    def get_note_edits(self, **_kwargs):
        return [Record(id="accepted-1")]

    def get_notes(self, **kwargs):
        if kwargs.get("invitation") == "JMLR/Paper7/-/Review":
            return []
        return [self.decision]

    def get_edges(self, **kwargs):
        return [edge for edge in self.edges if all(
            getattr(edge, key, None) == expected
            for key, expected in kwargs.items() if key in ("invitation", "head", "tail")
        )]

    def post_edge(self, edge):
        edge.id = f"edge-{self.next_edge_id}"
        self.next_edge_id += 1
        self.edges.append(edge)
        return edge

    def post_invitation_edit(self, **kwargs):
        invitation = kwargs["invitation"]
        assert kwargs["invitations"] == "JMLR/-/Edit"
        assert kwargs["signatures"] == ["JMLR"]
        assert kwargs["replacement"] is True and kwargs["await_process"] is True
        self.invitation_posts.append(deepcopy(invitation))

    def get_invitation(self, invitation_id):
        assert invitation_id == "JMLR/Paper7/-/EIC_Revision"
        return self.eic_revision

    def post_note_edit(self, **kwargs):
        note = kwargs["note"]
        self.note_posts.append(note)
        self.access_grants.append(note)

def load_accepted_process(client):
    source = SOURCE.read_text(encoding="utf-8")
    source = source.replace("{{PROD_JOURNAL_ID}}", "JMLR")
    source = source.replace(
        "# {{PYTHON_SCRIPT_FILE:invitations/venue/camera_ready_template_fields.py}}",
        METADATA.read_text(encoding="utf-8"),
    ).replace(
        "# {{PYTHON_SCRIPT_FILE:invitations/venue/accepted_review_readers.py}}",
        REVIEW_READERS.read_text(encoding="utf-8"),
    ).replace(
        "# {{PYTHON_SCRIPT_FILE:invitations/venue/production_editor_final_files.py}}",
        PE_FILES.read_text(encoding="utf-8"),
    ).replace(
        "# {{PYTHON_SCRIPT_FILE:invitations/venue/native_setup_wait.py}}", ""
    ).replace(
        "# {{PYTHON_SCRIPT_FILE:invitations/venue/revision_fields.py}}",
        (HELPER.parent / "revision_fields.py").read_text(encoding="utf-8"),
    )
    journal = Record(
        venue_id="JMLR", short_name="JMLR", contact_info="contact@example.com",
        get_accepted_id=lambda: "JMLR/-/Accepted",
        get_eic_revision_id=lambda number: f"JMLR/Paper{number}/-/EIC_Revision",
        get_meta_invitation_id=lambda: "JMLR/-/Edit",
        get_review_id=lambda number: f"JMLR/Paper{number}/-/Review",
        get_ae_decision_id=lambda number: f"JMLR/Paper{number}/-/Decision",
        get_editors_in_chief_id=lambda: "JMLR/Editors_In_Chief",
        get_message_sender=lambda: "JMLR <noreply@openreview.net>",
    )
    openreview = Record(
        journal=Record(JournalRequest=Record(get_journal=lambda *_args: journal)),
        api=Record(Note=Record, Edge=Record),
        OpenReviewException=RuntimeError,
    )
    namespace = {"openreview": openreview}
    exec(compile(source, str(SOURCE), "exec"), namespace)
    eic_revision = Record(
        id="JMLR/Paper7/-/EIC_Revision",
        edit={"readers": ["JMLR", "JMLR/Paper7/Authors"], "note": {"content": {
            "track_id": {"value": "Regular"},
            "previous_JMLR_submission_url": {"value": "previous"},
            "pdf": {"value": {"param": {"type": "file"}}},
            "supplementary_material": {"value": {"param": {"type": "file", "optional": True}}},
        }}},
    )
    client.eic_revision = eic_revision
    namespace["wait_for_native_invitation"] = lambda *_args: eic_revision
    return namespace["process"], eic_revision


def run_accepted(client, *, edit_id="accepted-1"):
    process, eic_revision = load_accepted_process(client)
    process(client, Record(id=edit_id, note=Record(id="forum-7")), Record())
    return eic_revision


def test_nonfirst_accepted_edit_has_no_orchestration_side_effects():
    client = FakeClient()
    run_accepted(client, edit_id="accepted-2")
    assert client.invitation_posts == []
    assert client.note_posts == []
    assert client.messages == []
    assert client.edges == []


def test_invalid_eic_file_readers_abort_before_invitation_write_and_handoff():
    client = FakeClient()
    process, revision = load_accepted_process(client)
    revision.edit.pop("readers")
    with pytest.raises(RuntimeError, match="EIC Revision file readers"):
        process(client, Record(id="accepted-1", note=Record(id="forum-7")), Record())
    assert client.invitation_posts == []
    assert client.note_posts == []
    assert client.edges == []
    assert "track_id" in revision.edit["note"]["content"]


def test_fresh_acceptance_creates_metadata_and_exactly_one_ready_state():
    client = FakeClient()
    eic_revision = run_accepted(client)

    assert "track_id" not in eic_revision.edit["note"]["content"]
    assert "previous_JMLR_submission_url" not in eic_revision.edit["note"]["content"]
    assert len(client.invitation_posts) == 1  # retained native EIC Revision update
    for key in ("pdf", "supplementary_material"):
        assert client.invitation_posts[0].edit["note"]["content"][key]["readers"] == [
            "JMLR", "JMLR/Paper7/Authors", "JMLR/Production_Editors",
        ]
    assert len(client.access_grants) == 1
    assert len(client.edges) == 2
    edge = client.edges[0]
    assert edge.invitation == "JMLR/-/Publication_Metadata"
    assert edge.head == "forum-7" and edge.tail == "JMLR"
    assert edge.readers == ["JMLR/Editors_In_Chief", "JMLR/Production_Editors"]
    assert edge.writers == ["JMLR"]
    assert '"id":"24-00007"' in edge.label
    assert '"public_urls":{"abstract":"https://www.jmlr.org/papers/v25/24-00007.html"}' in edge.label
    state = client.edges[1]
    assert state.invitation == "JMLR/-/Publication_State"
    assert state.head == "forum-7" and state.tail == "JMLR"
    assert state.label == "Ready"
    assert state.signatures == ["JMLR"]
    assert all(getattr(note, "forum", None) is None for note in client.note_posts)
    assert client.messages == []


def test_retry_reapplies_only_idempotent_native_repair_and_access_grant():
    client = FakeClient()
    run_accepted(client)
    run_accepted(client)
    assert len(client.invitation_posts) == 2
    assert len(client.note_posts) == 2
    assert len(client.access_grants) == 2
    assert len(client.edges) == 2
    assert [edge.label for edge in client.edges if edge.invitation.endswith("Publication_State")] == ["Ready"]
    assert len(client.messages) == 0


def test_concurrent_ready_creation_converges_after_ambiguous_write_error():
    class RacingClient(FakeClient):
        def post_edge(self, edge):
            posted = super().post_edge(edge)
            if edge.invitation.endswith("Publication_State"):
                raise RuntimeError("ambiguous transport result")
            return posted

    client = RacingClient()
    run_accepted(client)
    states = [edge for edge in client.edges if edge.invitation.endswith("Publication_State")]
    assert len(states) == 1 and states[0].label == "Ready"


def test_ready_creation_rejects_nonexact_readback():
    class WrongReadbackClient(FakeClient):
        def post_edge(self, edge):
            posted = super().post_edge(edge)
            if edge.invitation.endswith("Publication_State"):
                edge.id = "different-readback-id"
                return Record(id="posted-id")
            return posted

    with pytest.raises(RuntimeError, match="exact readback"):
        run_accepted(WrongReadbackClient())
