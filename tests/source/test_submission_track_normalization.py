"""Executable contract for normalizing the Previous track sentinel."""

from pathlib import Path
from types import SimpleNamespace

import pytest


ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "site_config"
SOURCE = SITE / "python_scripts/invitations/venue/submission/process.py"
NATIVE = ROOT.parent / "journal/process/author_submission_process.py"


class OpenReviewException(Exception):
    pass


def record(**values):
    return SimpleNamespace(**values)


class Journal:
    venue_id = "JMLR"

    def get_meta_invitation_id(self):
        return "JMLR/-/Edit"

    def get_author_submission_id(self):
        return "JMLR/-/Submission"


class Client:
    def __init__(self, track="Previous track", *, stale_readback=False):
        self.journal = Journal()
        self.events = []
        self.stale_readback = stale_readback
        self.current = record(
            id="new", domain="JMLR", invitations=["JMLR/-/Submission"],
            content={
                "track_id": {"value": track},
                "previous_JMLR_submission_url": {
                    "value": "https://dev.openreview.net/forum?id=previous"
                },
            },
        )
        self.previous = record(
            id="previous", domain="JMLR", invitations=["JMLR/-/Submission"],
            content={"track_id": {"value": "Closed"}},
        )

    def get_note(self, note_id):
        return self.previous if note_id == "previous" else self.current

    def post_note_edit(self, *, invitation, signatures, note, await_process):
        self.events.append(("write", invitation, tuple(signatures), await_process))
        if not self.stale_readback:
            self.current.content.update(note.content)


def load_process(client, *, native_fails=False):
    rendered = SOURCE.read_text(encoding="utf-8")
    marker = "# {{PYTHON_SCRIPT_FILE:"
    while marker in rendered:
        prefix, remainder = rendered.split(marker, 1)
        include, suffix = remainder.split("}}", 1)
        rendered = prefix + (SITE / "python_scripts" / include).read_text(encoding="utf-8") + suffix
    native_marker = (
        "# {{NATIVE_JOURNAL_CALLBACK:process/author_submission_process.py:"
        "process:_native_author_submission_process}}"
    )
    native = (
        "def _native_author_submission_process(client, edit, invitation):\n"
        "    client.events.append('native')\n"
        + ("    raise RuntimeError('native failed')\n" if native_fails else "")
    )
    rendered = rendered.replace(native_marker, native)
    openreview = record(
        OpenReviewException=OpenReviewException,
        api=record(Note=lambda **values: record(**values)),
        journal=record(
            JournalRequest=record(get_journal=lambda *_args: client.journal)
        ),
    )
    namespace = {"openreview": openreview}
    exec(compile(rendered, str(SOURCE), "exec"), namespace)
    return namespace["process"]


def run(client, *, native_fails=False):
    edit = record(note=record(id="new", content=dict(client.current.content)))
    load_process(client, native_fails=native_fails)(client, edit, record())


def test_native_setup_runs_once_before_closed_track_normalization():
    client = Client()
    run(client)

    assert client.events == [
        "native", ("write", "JMLR/-/Edit", ("JMLR",), True)
    ]
    assert client.current.content["track_id"] == {"value": "Closed"}


def test_ordinary_submission_delegates_without_normalization_write():
    client = Client(track="Regular")
    run(client)

    assert client.events == ["native"]
    assert client.current.content["track_id"] == {"value": "Regular"}


def test_native_failure_prevents_normalization():
    client = Client()
    with pytest.raises(RuntimeError, match="native failed"):
        run(client, native_fails=True)

    assert client.events == ["native"]
    assert client.current.content["track_id"] == {"value": "Previous track"}


def test_failed_normalization_readback_stops_before_continuity():
    client = Client(stale_readback=True)
    with pytest.raises(OpenReviewException, match="normalization readback failed"):
        run(client)

    assert client.events[0] == "native"
    assert client.current.content["track_id"] == {"value": "Previous track"}


def test_pinned_native_process_does_not_consume_jmlr_track():
    assert "track_id" not in NATIVE.read_text(encoding="utf-8")
