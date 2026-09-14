"""Executable revision-field contract for both assembled follow-up callbacks."""

from copy import deepcopy
from pathlib import Path
import re
from types import SimpleNamespace as Record

import pytest


SCRIPTS = Path(__file__).resolve().parents[2] / "site_config/python_scripts"
PROTECTED = ("track_id", "previous_JMLR_submission_url")


def assemble(path):
    return re.sub(
        r"# \{\{PYTHON_SCRIPT_FILE:([^}]+)\}\}",
        lambda match: assemble(SCRIPTS / match[1]), path.read_text(),
    )


@pytest.fixture(params=["submission", "accepted"])
def callback(request):
    kind = request.param
    revision_id = "JMLR/Paper7/-/" + ("Revision" if kind == "submission" else "EIC_Revision")
    events = []
    note = Record(id="paper", number=7, content={})
    revision = Record(
        id=revision_id, readers=["JMLR"], writers=["JMLR"],
        edit={"signatures": ["JMLR"], "note": {"readers": ["everyone"], "content": {
            "title": {"value": {"param": {"type": "string"}}},
            **{key: {"value": {"param": {"type": "string"}}} for key in PROTECTED},
        }}},
    )
    journal = Record(
        venue_id="JMLR", get_meta_invitation_id=lambda: "JMLR/-/Edit",
        get_accepted_id=lambda: "JMLR/-/Accepted",
        get_revision_id=lambda number: revision_id,
        get_eic_revision_id=lambda number: revision_id,
        get_review_id=lambda number: f"JMLR/Paper{number}/-/Review",
    )
    state = Record(
        revision=revision, stored=None, posts=[], reads=0, first=True,
        missing=0, read_failure=None, readback_failure=None, write_failure=None, survivor=None,
    )

    def get_invitation(invitation_id):
        assert invitation_id == revision_id
        events.append("get_invitation")
        state.reads += 1
        if state.missing:
            state.missing -= 1
            raise Missing()
        if state.stored is not None and state.readback_failure:
            raise state.readback_failure
        if state.read_failure and (not state.posts or state.stored is not None):
            raise state.read_failure
        return deepcopy(state.stored) if state.stored is not None else revision

    def post_invitation_edit(**kwargs):
        events.append("post_invitation_edit")
        state.posts.append(kwargs)
        if state.write_failure:
            raise state.write_failure
        state.stored = deepcopy(kwargs["invitation"])
        if state.survivor:
            state.stored.edit["note"]["content"][state.survivor] = {}

    def get_note_edits(**kwargs):
        events.append("get_note_edits")
        assert kwargs == dict(note_id="paper", sort="tcdate:asc", **(
            {"invitation": "JMLR/-/Accepted"} if kind == "accepted" else {}
        ))
        return [Record(id="first" if state.first else "earlier")]

    def get_edges(**kwargs):
        events.append("get_edges")
        # Existing valid metadata/state avoids unrelated publication setup.
        return [Record(label="Ready")]

    client = Record(
        get_note=lambda _id: note, get_invitation=get_invitation,
        post_invitation_edit=post_invitation_edit,
        get_note_edits=get_note_edits, get_edges=get_edges,
        get_notes=lambda **_kwargs: [],
    )
    path = SCRIPTS / f"invitations/venue/{kind}/postprocess.py"
    source = assemble(path)
    assert source.startswith("def process(")
    assert "PYTHON_SCRIPT_FILE:" not in source
    namespace = {"openreview": Record(
        journal=Record(JournalRequest=Record(get_journal=lambda *_args: journal)),
        OpenReviewException=RuntimeError,
    )}
    exec(compile(source, str(path), "exec"), namespace)
    namespace["grant_production_editor_final_file_access"] = lambda *_args: events.append("grant_access")
    state.run = lambda: namespace["process"](client, Record(id="first", note=note), Record())
    state.events = events
    state.kind = kind
    return state


class Missing(Exception):
    status_code = 404


@pytest.mark.parametrize("present", [(), PROTECTED[:1], PROTECTED[1:], PROTECTED])
def test_exact_replacement_preserves_other_fields_and_attributes(callback, present):
    content = callback.revision.edit["note"]["content"]
    for key in PROTECTED:
        if key not in present:
            content.pop(key)
    expected = deepcopy(callback.revision)
    for key in PROTECTED:
        expected.edit["note"]["content"].pop(key, None)
    assert callback.run() is None
    assert vars(callback.stored) == vars(expected)
    assert callback.posts == [dict(
        invitations="JMLR/-/Edit", signatures=["JMLR"],
        invitation=callback.revision, replacement=True, await_process=True,
    )]
    assert callback.reads == 2
    prefix = ["get_invitation", "post_invitation_edit", "get_invitation"]
    if callback.kind == "accepted":
        assert callback.events == ["get_note_edits", *prefix, "get_edges", "get_edges", "grant_access"]
    else:
        assert callback.events == [*prefix, "get_note_edits"]


@pytest.mark.parametrize("edit_schema", [{}, {"note": {}}, {"note": {"content": {}}}])
def test_absent_nested_content_still_writes_and_reads_without_normalizing(callback, edit_schema):
    callback.revision.edit = deepcopy(edit_schema)
    callback.run()
    assert callback.stored.edit == edit_schema
    assert len(callback.posts) == 1
    assert callback.reads == 2


@pytest.mark.parametrize("survivor", PROTECTED)
def test_fresh_readback_rejects_either_surviving_field(callback, survivor):
    callback.survivor = survivor
    label = "EIC Revision" if callback.kind == "accepted" else "Revision"
    with pytest.raises(RuntimeError) as caught:
        callback.run()
    assert str(caught.value) == f"JMLR {label} field removal readback failed."
    assert "get_edges" not in callback.events
    assert callback.events[-1] == "get_invitation"


def test_update_failure_propagates_without_readback_or_followup(callback):
    callback.write_failure = RuntimeError("write failed")
    with pytest.raises(RuntimeError) as caught:
        callback.run()
    assert caught.value is callback.write_failure
    assert callback.reads == 1
    assert callback.events[-1] == "post_invitation_edit"


def test_readback_failure_propagates_without_followup(callback):
    failure = RuntimeError("readback failed")
    callback.readback_failure = failure
    with pytest.raises(RuntimeError) as caught:
        callback.run()
    assert caught.value is failure
    assert callback.reads == 2
    assert callback.events[-1] == "get_invitation"


def test_replay_retains_callers_different_guard_positions(callback):
    callback.first = False
    callback.run()
    assert len(callback.posts) == (1 if callback.kind == "submission" else 0)
    assert "get_edges" not in callback.events


def test_setup_missing_resource_is_retried(callback, monkeypatch):
    monkeypatch.setattr("time.sleep", lambda _: None)
    callback.missing = 1
    callback.run()
    assert callback.reads == 3
    assert len(callback.posts) == 1


def test_setup_authorization_failure_is_not_retried(callback):
    failure = Exception({"name": "ForbiddenError", "status": 403})
    callback.read_failure = failure
    with pytest.raises(Exception) as caught:
        callback.run()
    assert caught.value is failure
    assert callback.reads == 1
    assert callback.posts == []


def test_setup_wait_retains_bounded_caller_specific_timeout(callback, monkeypatch):
    times = iter([0, 31])
    monkeypatch.setattr("time.monotonic", lambda: next(times))
    callback.missing = 1
    label = "Accepted" if callback.kind == "accepted" else "Submitted"
    with pytest.raises(RuntimeError) as caught:
        callback.run()
    assert str(caught.value) == f"{label} JMLR paper setup did not become ready."
    assert callback.reads == 1
    assert callback.posts == []
