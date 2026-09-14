"""What ``openreview.json`` is allowed to contain.

JMLR-owned settings must be intentional; other request settings must be read by
the pinned Journal implementation. AE and reviewer quotas inherit native
defaults rather than introducing environment-specific load policies.
"""

import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SETTINGS = json.loads((ROOT / "site_config" / "openreview.json").read_text(encoding="utf-8"))
OPENREVIEW_PY = Path(os.environ.get("JMLR_OPENREVIEW_PY_ROOT", ROOT.parent / "openreview-py")).resolve()
JOURNAL_DIR = OPENREVIEW_PY / "openreview" / "journal"

QUOTA_KEYS = ("action_editors_max_papers", "reviewers_max_papers")

# Keys JMLR's own pipeline consumes, which Journal has no concept of.
JMLR_OWNED_SETTINGS = {
    "automatic_decision_approval",
    "automatic_desk_rejection_approval",
}

# Removed by explicit decision. Listed by name because a silent reappearance is
# indistinguishable from a setting that was never dropped.
RETIRED_SETTINGS = {
    "conflict_" + "of_interests": "Journal/OpenReview conflict computation is authoritative",
    "action_editor_new_assignment_cooldown_days": "assignment cooldown removed",
    "reviewer_new_assignment_cooldown_days": "reviewer assignment cooldown removed in favor of Journal policy",
    "assignment_delay": "journal takes this as a setup parameter, not a setting",
    "submission_name": "journal takes this as a constructor parameter, not a setting",
    "publication_mode": "the current Production Editor workflow uses explicit source objects, not this setting",
    "publication_export_enabled": "the current private handoff has no request-setting switch",
    "openreview_publication_enabled": "Journal owns OpenReview publication independently of the JMLR worklist",
    "oss_action_editors_enabled": "managed tracks are registry records, not feature flags",
    "oss_action_editors_max_papers": "all Action Editors use Journal's shared load ceiling",
    "open_source_software": "replaced by native track",
    "action_editor_paper_visibility": "replaced by native submission_visibility",
}


def test_production_editor_is_a_handoff_role_not_a_console_mode():
    groups = SETTINGS["defaults"]["role_groups"]
    assert groups["production_editor"] == "JMLR/Production_Editors"
    assert groups["pe"] == groups["production_editor"]


def test_tracks_use_native_journal_settings():
    defaults = SETTINGS["defaults"]
    assert "tracks" not in defaults
    request = defaults["request_form"]
    assert request["tracks"] == ["Regular", "OSS", "Award"]
    assert request["submission_visibility"] == "assigned_action_editor"
    assert request["skip_ac_recommendation"] is False
    assert "track_id" not in request["submission_additional_fields"]


def settings_blocks() -> dict[str, dict]:
    blocks = {"defaults": SETTINGS.get("defaults", {})}
    for env, override in SETTINGS.get("environments", {}).items():
        blocks[env] = override
    return blocks


def journal_setting_keys() -> set[str]:
    keys: set[str] = set()
    for path in JOURNAL_DIR.rglob("*.py"):
        text = path.read_text(encoding="utf-8", errors="ignore")
        # Journal is not consistent about case: AE_anonymity sits beside
        # number_of_reviewers, so a lowercase-only pattern silently reports a
        # real setting as inert.
        keys.update(re.findall(r"settings\.get\(\s*'([A-Za-z0-9_]+)'", text))
        keys.update(re.findall(r'settings\.get\(\s*"([A-Za-z0-9_]+)"', text))
        keys.update(re.findall(r"settings\[\s*'([A-Za-z0-9_]+)'\s*\]", text))
    return keys


def test_journal_settings_are_discoverable():
    """Guard the guard: if this drops to nothing, the checks below pass vacuously."""
    assert len(journal_setting_keys()) > 30


def test_every_request_form_setting_is_read_by_journal_or_owned_by_jmlr():
    known = journal_setting_keys() | JMLR_OWNED_SETTINGS
    inert = {
        f"{scope}.{key}"
        for scope, block in settings_blocks().items()
        for key in block.get("request_form", {})
        if key not in known
    }
    assert not inert, f"settings nothing reads: {sorted(inert)}"


def test_ae_and_reviewer_quotas_inherit_native_defaults_in_every_environment():
    for block in settings_blocks().values():
        for key in QUOTA_KEYS:
            assert key not in block.get("request_form", {})


def test_ae_active_undecided_gate_is_four_in_every_environment():
    assert SETTINGS["defaults"]["request_form"]["ae_max_active_submissions"] == 4
    for block in SETTINGS["environments"].values():
        assert "ae_max_active_submissions" not in block.get("request_form", {})


def test_reviewer_assignment_policy_has_no_jmlr_cooldown_setting():
    defaults = SETTINGS["defaults"]
    dev = SETTINGS["environments"]["dev"]
    prod = SETTINGS["environments"]["prod"]

    assert "reviewer_new_assignment_cooldown_days" not in defaults.get("invitations", {})
    assert "reviewer_new_assignment_cooldown_days" not in dev.get("invitations", {})
    retired_fixture = "dev_ignore_" + "openreview_computed_conflicts"
    assert retired_fixture not in defaults["request_form"]
    assert retired_fixture not in dev["request_form"]
    assert retired_fixture not in prod.get("request_form", {})


def test_jmlr_automatic_decision_approval_defaults_to_enabled():
    defaults = SETTINGS["defaults"]["request_form"]

    assert defaults["automatic_decision_approval"] is True


def test_jmlr_automatic_desk_rejection_approval_defaults_to_enabled():
    defaults = SETTINGS["defaults"]["request_form"]

    assert defaults["automatic_desk_rejection_approval"] is True


def test_camera_ready_author_guidelines_url_is_inherited_by_every_environment():
    defaults = SETTINGS["defaults"]["request_form"]["website_urls"]

    assert defaults["camera_ready_author_guidelines"] == (
        "https://www.jmlr.org/format/authors-guide.html"
    )
    for environment in ("dev", "prod"):
        overrides = (
            SETTINGS["environments"][environment]
            .get("request_form", {})
            .get("website_urls", {})
        )
        assert "camera_ready_author_guidelines" not in overrides


def test_lean_journal_request_baseline_stays_explicit():
    settings = SETTINGS["defaults"]["request_form"]

    assert settings["submission_public"] is False
    assert settings["author_anonymity"] is False
    assert settings["AE_anonymity"] is True
    assert settings["reviewer_to_reviewer_anonymity"] is True
    assert settings["submission_license"] == "CC BY-SA 4.0"
    assert settings["number_of_reviewers"] == 3
    assert settings["ae_recommendation_period"] == 1
    assert settings["reviewer_assignment_period"] == 1
    assert settings["review_period"] == 8
    assert settings["discussion_period"] == 2
    assert settings["recommendation_period"] == 2
    assert settings["decision_period"] == 1
    assert settings["camera_ready_period"] == 4
    assert settings["camera_ready_verification_period"] == 1
    assert settings["archived_action_editors"] is True
    assert settings["archived_reviewers"] is True
    assert settings["expert_reviewers"] is True
    assert settings["external_reviewers"] is True
    assert settings["expertise_model"] == "specter+mfr"


def test_retired_settings_stay_retired():
    for scope, block in settings_blocks().items():
        for area in ("request_form", "invitations"):
            for key in block.get(area, {}):
                assert key not in RETIRED_SETTINGS, (
                    f"{scope}.{area}.{key} is back: {RETIRED_SETTINGS.get(key)}"
                )
