"""Contracts and transition tests for the private publication-state edge."""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest


ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "site_config"
INVITATION = SITE / "invitations/venue/publication_state/invitation/invitation.json"
EDGE = SITE / "invitations/venue/publication_state/edge/edge.json"
PREPROCESS = SITE / "python_scripts/invitations/venue/publication_state/preprocess.py"


def test_private_state_schema_allows_venue_ready_and_editor_transition():
    invitation = json.loads(INVITATION.read_text())
    edge = json.loads(EDGE.read_text())
    assert invitation["id"] == "JMLR/-/Publication_State"
    assert invitation["invitees"] == [
        "JMLR", "JMLR/Editors_In_Chief", "JMLR/Production_Editors"
    ]
    assert edge["label"] == {"param": {"enum": ["Ready", "Published"]}}
    assert edge["readers"] == ["JMLR/Editors_In_Chief", "JMLR/Production_Editors"]
    assert edge["head"]["param"]["withInvitation"] == "JMLR/-/Submission"
    assert edge["tail"] == {"param": {"type": "group", "const": "JMLR"}}


class Record(SimpleNamespace):
    pass


def load_process(existing=()):
    source = PREPROCESS.read_text().replace("{{PROD_JOURNAL_ID}}", "JMLR")
    journal = Record(
        venue_id="JMLR", accepted_venue_id="JMLR",
        get_editors_in_chief_id=lambda: "JMLR/Editors_In_Chief",
    )
    openreview = Record(
        OpenReviewException=RuntimeError,
        journal=Record(JournalRequest=Record(get_journal=lambda *_: journal)),
    )
    edges = list(existing)
    client = Record(
        get_note=lambda _id: Record(content={"venueid": {"value": "JMLR"}}),
        get_edges=lambda **_: edges,
        get_edge=lambda edge_id: next(edge for edge in edges if edge.id == edge_id),
    )
    namespace = {"openreview": openreview}
    exec(compile(source, str(PREPROCESS), "exec"), namespace)
    return namespace["process"], client, Record(id="JMLR/-/Publication_State")


def state(**values):
    defaults = dict(
        invitation="JMLR/-/Publication_State", head="paper", tail="JMLR",
        label="Ready", signatures=["JMLR"], id=None,
    )
    defaults.update(values)
    return Record(**defaults)


def test_venue_can_create_ready_and_duplicate_creation_is_rejected():
    process, client, invitation = load_process()
    process(client, state(), invitation)
    existing = state(id="state-1")
    process, client, invitation = load_process([existing])
    with pytest.raises(RuntimeError, match="initial Ready"):
        process(client, state(), invitation)


def test_server_assigned_id_before_create_is_still_treated_as_creation():
    process, client, invitation = load_process()
    process(client, state(id="server-assigned-id"), invitation)


def test_editor_cannot_create_initial_ready():
    process, client, invitation = load_process()
    with pytest.raises(RuntimeError, match="Only the journal"):
        process(client, state(signatures=["JMLR/Editors_In_Chief"]), invitation)


def test_duplicate_existing_states_fail_closed():
    process, client, invitation = load_process([state(id="one"), state(id="two")])
    with pytest.raises(RuntimeError, match="More than one"):
        process(client, state(id="one", label="Published", signatures=["JMLR/Production_Editors"]), invitation)


def test_update_must_match_existing_edge_identity_and_head_tail():
    existing = state(id="state-1")
    process, client, invitation = load_process([existing])
    with pytest.raises(RuntimeError, match="target the existing"):
        process(client, state(id="state-1", head="other", label="Published", signatures=["JMLR/Production_Editors"]), invitation)


def test_nonaccepted_root_is_rejected():
    process, client, invitation = load_process()
    client.get_note = lambda _id: Record(content={"venueid": {"value": "JMLR/Retracted_Acceptance"}})
    with pytest.raises(RuntimeError, match="accepted paper"):
        process(client, state(), invitation)


def test_editor_updates_same_edge_ready_to_published():
    existing = state(id="state-1")
    process, client, invitation = load_process([existing])
    process(client, state(id="state-1", label="Published", signatures=["JMLR/Production_Editors"]), invitation)


@pytest.mark.parametrize("old,new", [("Published", "Ready"), ("Published", "Published"), ("Ready", "Ready")])
def test_reverse_or_nontransition_updates_are_rejected(old, new):
    existing = state(id="state-1", label=old)
    process, client, invitation = load_process([existing])
    with pytest.raises(RuntimeError, match="only publication state transition"):
        process(client, state(id="state-1", label=new, signatures=["JMLR/Editors_In_Chief"]), invitation)


def test_obsolete_completion_source_is_absent():
    assert not (SITE / "invitations/venue/publication_completed").exists()
    assert not (SITE / "python_scripts/invitations/venue/publication_completed").exists()
