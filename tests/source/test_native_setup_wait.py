"""Shared bounded waits for resources created by native Journal callbacks."""

from pathlib import Path
from types import SimpleNamespace

import pytest


ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "site_config"
HELPER = SITE / "python_scripts/invitations/venue/native_setup_wait.py"
CALLERS = (
    SITE / "python_scripts/invitations/venue/accepted/postprocess.py",
    SITE / "python_scripts/invitations/venue/camera_ready_revision/postprocess.py",
    SITE / "python_scripts/invitations/venue/post_acceptance/camera_ready_guidance.py",
    SITE / "python_scripts/invitations/venue/review_approval/process.py",
    SITE / "python_scripts/invitations/venue/submission/postprocess.py",
)
MARKER = "{{PYTHON_SCRIPT_FILE:invitations/venue/native_setup_wait.py}}"


class Missing(Exception):
    status_code = 404


class StructuredMissing(Exception):
    def __init__(self):
        super().__init__({"name": "NotFoundError", "status": 404})


def load_helper():
    namespace = {"openreview": SimpleNamespace(OpenReviewException=RuntimeError)}
    exec(compile(HELPER.read_text(encoding="utf-8"), str(HELPER), "exec"), namespace)
    return namespace


def test_one_shared_helper_owns_all_native_setup_polling():
    assert HELPER.is_file()
    assert len(CALLERS) == 5
    for caller in CALLERS:
        source = caller.read_text(encoding="utf-8")
        assert MARKER in source
        assert "def wait_for_native_invitation" not in source
        assert "def wait_for_native_groups" not in source


@pytest.mark.parametrize("missing", [Missing(), StructuredMissing()])
def test_invitation_wait_retries_only_not_found_and_returns_resource(monkeypatch, missing):
    expected = object()
    values = iter([missing, expected])

    def get_invitation(_resource_id):
        value = next(values)
        if isinstance(value, Exception):
            raise value
        return value

    monkeypatch.setattr("time.sleep", lambda _seconds: None)
    wait = load_helper()["wait_for_native_invitation"]
    assert wait(
        SimpleNamespace(get_invitation=get_invitation),
        "invitation",
        "invitation timeout",
    ) is expected


def test_group_wait_shares_one_deadline_and_preserves_input_order(monkeypatch):
    calls = []
    remaining = {"authors": 2, "editors": 1}

    def get_group(group_id):
        calls.append(group_id)
        if remaining[group_id]:
            remaining[group_id] -= 1
            raise Missing()
        return SimpleNamespace(id=group_id)

    monkeypatch.setattr("time.sleep", lambda _seconds: None)
    wait = load_helper()["wait_for_native_groups"]
    groups = wait(
        SimpleNamespace(get_group=get_group),
        ["authors", "editors"],
        "group timeout",
    )
    assert [group.id for group in groups] == ["authors", "editors"]
    assert calls == ["authors", "editors", "authors", "editors", "authors"]


@pytest.mark.parametrize("getter_name", ["get_invitation", "get_group"])
def test_wait_does_not_hide_authorization_or_transport_errors(getter_name):
    wait_name = (
        "wait_for_native_invitation"
        if getter_name == "get_invitation"
        else "wait_for_native_groups"
    )
    resource = "invitation" if getter_name == "get_invitation" else ["group"]
    wait = load_helper()[wait_name]
    forbidden = Exception({"name": "ForbiddenError", "status": 403})
    client = SimpleNamespace(**{
        getter_name: lambda _id: (_ for _ in ()).throw(forbidden)
    })
    with pytest.raises(Exception) as caught:
        wait(client, resource, "timeout")
    assert caught.value is forbidden


def test_wait_has_bounded_caller_specific_timeout(monkeypatch):
    times = iter([0, 0, 2])
    monkeypatch.setattr("time.monotonic", lambda: next(times))
    monkeypatch.setattr("time.sleep", lambda _seconds: None)
    client = SimpleNamespace(
        get_invitation=lambda _id: (_ for _ in ()).throw(Missing())
    )
    with pytest.raises(RuntimeError, match="exact caller timeout"):
        load_helper()["wait_for_native_invitation"](
            client, "invitation", "exact caller timeout", timeout=1
        )
