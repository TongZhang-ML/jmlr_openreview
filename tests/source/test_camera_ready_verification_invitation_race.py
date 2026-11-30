"""Camera Ready upload waits for the native Verification invitation."""

from pathlib import Path
from types import SimpleNamespace

import pytest


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "site_config/python_scripts/invitations/venue/camera_ready_revision/postprocess.py"
HELPER = ROOT / "site_config/python_scripts/invitations/venue/native_setup_wait.py"


class Missing(Exception):
    status_code = 404


def load_waiter():
    namespace = {"openreview": SimpleNamespace(OpenReviewException=RuntimeError)}
    exec(compile(HELPER.read_text(encoding="utf-8"), str(HELPER), "exec"), namespace)
    wait = namespace["wait_for_native_invitation"]
    return lambda client, invitation_id, timeout=30, poll_interval=1: wait(
        client, invitation_id,
        "Camera-ready verification setup did not become ready.",
        timeout, poll_interval,
    )


def test_waiter_retries_only_not_found_and_returns_verification(monkeypatch):
    expected = object()
    values = iter([Missing(), expected])

    def get_invitation(_invitation_id):
        value = next(values)
        if isinstance(value, Exception):
            raise value
        return value

    monkeypatch.setattr("time.sleep", lambda _seconds: None)
    assert load_waiter()(SimpleNamespace(get_invitation=get_invitation), "verification") is expected


def test_waiter_propagates_non_not_found_and_has_bounded_timeout(monkeypatch):
    forbidden = Exception({"name": "ForbiddenError", "status": 403})
    with pytest.raises(Exception) as caught:
        load_waiter()(
            SimpleNamespace(get_invitation=lambda _id: (_ for _ in ()).throw(forbidden)),
            "verification",
        )
    assert caught.value is forbidden

    times = iter([0, 0, 2])
    monkeypatch.setattr("time.monotonic", lambda: next(times))
    monkeypatch.setattr("time.sleep", lambda _seconds: None)
    with pytest.raises(RuntimeError, match="verification setup did not become ready"):
        load_waiter()(
            SimpleNamespace(get_invitation=lambda _id: (_ for _ in ()).throw(Missing())),
            "verification",
            timeout=1,
        )


def test_callback_uses_bounded_wait_instead_of_immediate_optional_lookup():
    source = SOURCE.read_text(encoding="utf-8")
    assert "verification = wait_for_native_invitation(" in source
    assert "'Camera-ready verification setup did not become ready.'" in source
    assert "openreview.tools.get_invitation" not in source


def load_callback(**overrides):
    source = SOURCE.read_text(encoding="utf-8").replace(
        '"{{MESSAGE_TEMPLATE_JSON:ae/camera_ready_verification_checklist.txt}}"',
        repr("Check the latest upload for {title}."),
    )
    namespace = {
        "openreview": SimpleNamespace(OpenReviewException=RuntimeError),
        **overrides,
    }
    exec(compile(source, str(SOURCE), "exec"), namespace)
    return namespace


def test_reupload_decorates_the_form_recreated_by_this_native_process(monkeypatch):
    events = []
    invitation_id = "JMLR/Paper1/-/Camera_Ready_Revision"
    base = dict(id="new-upload", invitation=invitation_id)
    native_log = dict(base, processIndex=0)
    log_reads = iter([
        [dict(native_log, id="older-upload", status="ok"),
         dict(base, processIndex=1, status="running")],
        [dict(native_log, status="running")],
        [dict(native_log, status="ok")],
    ])
    fresh = SimpleNamespace(edit={"note": {"content": {"verification": {"description": "Native"}}}})

    def get_logs(*, id):
        assert id == "new-upload"
        events.append("read logs")
        return next(log_reads)

    def read_verification(_client, _invitation, _message):
        assert events == ["read logs"] * 3
        events.append("read new form")
        return fresh

    journal = SimpleNamespace(
        venue_id="JMLR",
        get_website_url=lambda _: "https://www.jmlr.org/format/authors-guide.html",
        get_camera_ready_verification_id=lambda **_: "verification",
        get_meta_invitation_id=lambda: "JMLR/-/Edit",
    )
    review_fields = {
        f"camera_ready_{field}": "fixture"
        for field in ("volume", "publication_id", "dates_block", "editor", "publication_year",
                      "submitted", "revised", "published", "public_url")
    }
    callbacks = load_callback(
        openreview=SimpleNamespace(
            OpenReviewException=RuntimeError,
            journal=SimpleNamespace(JournalRequest=SimpleNamespace(get_journal=lambda *_: journal)),
        ),
        get_latest_accepted_decision=lambda *_: SimpleNamespace(content={"recommendation": {"value": "Accept"}}),
        get_camera_ready_template_fields=lambda *_: review_fields,
        wait_for_native_invitation=read_verification,
    )
    monkeypatch.setattr("time.sleep", lambda _: None)
    writes = []
    client = SimpleNamespace(
        get_process_logs=get_logs,
        get_note=lambda _: SimpleNamespace(number=1, content={"title": {"value": "Fixture"}}),
        post_invitation_edit=lambda **kwargs: writes.append(kwargs),
    )
    callbacks["process"](client, SimpleNamespace(id="new-upload", note=SimpleNamespace(id="paper")),
                         SimpleNamespace(id=invitation_id))
    assert events == ["read logs"] * 3 + ["read new form"]
    assert len(writes) == 1 and writes[0]["invitation"] is fresh
    assert fresh.edit["note"]["content"]["verification"]["description"] == "Check the latest upload for Fixture."


@pytest.mark.parametrize(("logs", "problem"), [
    ([], "before the checklist deadline"),
    ([{"id": "upload", "invitation": "revision", "processIndex": 0, "status": "error"}],
     "did not complete successfully"),
])
def test_missing_or_failed_native_upload_stops_before_the_checklist_write(logs, problem):
    wait = load_callback()["wait_for_camera_ready_revision_process"]
    client = SimpleNamespace(get_process_logs=lambda **_: logs)
    with pytest.raises(RuntimeError, match=problem):
        wait(client, "upload", "revision", timeout=0)
