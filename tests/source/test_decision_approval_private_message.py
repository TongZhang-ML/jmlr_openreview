from pathlib import Path
from types import SimpleNamespace
import json

import pytest


ROOT = Path(__file__).resolve().parents[2]
SITE_CONFIG = ROOT / "site_config"
SOURCE = ROOT / "site_config/python_scripts/invitations/venue/decision_approval/process.py"
OVERLAY = ROOT / "site_config/invitations/venue/decision_approval/invitation/invitation.json"


class Client:
    delegated = "delegated"

    def __init__(self):
        self.messages = []

    def post_message(self, *args, **kwargs):
        self.messages.append((args, kwargs))
        return "posted"


def load_source(native=None):
    source = SOURCE.read_text(encoding="utf-8").replace(
        "# {{NATIVE_JOURNAL_CALLBACK:process/submission_decision_approval_process.py:process:_native_submission_decision_approval_process}}",
        "",
    ).replace("{{PROD_JOURNAL_ID}}", "request")
    source = source.replace(
        '"{{EMAIL_TEMPLATE_JSON:ae/decision_approved_visibility.txt}}"',
        json.dumps((SITE_CONFIG / "email_templates/ae/decision_approved_visibility.txt").read_text()),
    )
    journal = SimpleNamespace(short_name="JMLR")
    namespace = {
        "openreview": SimpleNamespace(
            OpenReviewException=RuntimeError,
            journal=SimpleNamespace(JournalRequest=SimpleNamespace(
                get_journal=lambda _client, request_id: journal if request_id == "request" else None,
            )),
        ),
        "_native_submission_decision_approval_process": native,
    }
    exec(compile(source, str(SOURCE), "exec"), namespace)
    return namespace, journal


def test_overlay_owns_the_generated_decision_approval_process():
    overlay = json.loads(OVERLAY.read_text(encoding="utf-8"))
    assert overlay["content"]["process_script"]["value"] == (
        "{{PYTHON_SCRIPT_JSON:invitations/venue/decision_approval/process.py}}"
    )


def test_private_notice_wording_is_owned_by_a_template():
    source = SOURCE.read_text(encoding="utf-8")
    assert "{{EMAIL_TEMPLATE_JSON:ae/decision_approved_visibility.txt}}" in source
    assert "available to the paper's authors and assigned reviewers" not in source


def test_private_notice_proxy_replaces_only_the_native_public_sentence():
    namespace, journal = load_source()
    client = Client()
    proxy = namespace["PrivateDecisionApprovalMessageClient"](client, journal)
    assert proxy.delegated == "delegated"
    assert proxy.post_message(
        subject="[JMLR] Decision approved for submission 7: Paper",
        recipients=["JMLR/Paper7/Action_Editors"],
        message="Approved. The decision is now public. Open the paper.",
    ) == "posted"
    message = client.messages[0][1]["message"]
    assert "decision is now public" not in message
    assert "available to the paper's authors and assigned reviewers" in message


def test_private_notice_proxy_fails_closed_on_native_wording_drift():
    namespace, journal = load_source()
    proxy = namespace["PrivateDecisionApprovalMessageClient"](Client(), journal)
    with pytest.raises(RuntimeError, match="wording changed"):
        proxy.post_message(
            subject="[JMLR] Decision approved for submission 7: Paper",
            recipients=["JMLR/Paper7/Action_Editors"],
            message="An unreviewed upstream sentence.",
        )


def test_process_delegates_native_callback_through_the_proxy():
    seen = []

    def native(client, edit, invitation):
        seen.append((client, edit, invitation))
        return "native-result"

    namespace, _journal = load_source(native)
    client, edit, invitation = Client(), object(), object()
    assert namespace["process"](client, edit, invitation) == "native-result"
    assert seen[0][0].client is client
    assert seen[0][1:] == (edit, invitation)
