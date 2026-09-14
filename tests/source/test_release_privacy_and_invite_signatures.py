"""JMLR invitation overlays must preserve editorial confidentiality."""
import json
from pathlib import Path

SITE = Path(__file__).resolve().parents[2] / "site_config/invitations"


def definition(name):
    return json.loads((SITE / name / "invitation/invitation.json").read_text())


def test_external_invitation_signatures_use_paper_scoped_v2_lookup():
    # Regex lookup in the native browser queries API v1 and misses newer v2
    # groups. Match native Assignment's v2 value/prefix contract instead.
    param = definition("reviewers/invite_assignment")["edge"]["signatures"]["param"]
    assert param == {"items": [
        {"value": "JMLR", "optional": True},
        {"value": "JMLR/Editors_In_Chief", "optional": True},
        {"prefix": "JMLR/Paper${{3/head}/number}/Action_Editor_", "optional": True},
    ]}


def test_release_readers_are_paper_scoped_and_retractions_stay_private():
    for kind in ("decision", "retraction"):
        readers = definition(f"venue/{kind}_release")["edit"]["invitation"]["edit"]["note"]["readers"]
        expected = ["JMLR/Editors_In_Chief", "JMLR/Paper${5/content/noteNumber/value}/Action_Editors"]
        if kind == "decision":
            expected.append("JMLR/Paper${5/content/noteNumber/value}/Reviewers")
        expected.append("JMLR/Paper${5/content/noteNumber/value}/Authors")
        assert readers == expected
        assert "everyone" not in readers
        assert "JMLR/Action_Editors" not in readers


def test_accepted_edit_history_is_paper_scoped():
    readers = definition("venue/accepted")["edit"]["readers"]
    assert readers == [
        "{{PROD_JOURNAL_ID}}",
        "{{PROD_JOURNAL_ID}}/Paper${{2/note/id}/number}/Action_Editors",
        "{{PROD_JOURNAL_ID}}/Paper${{2/note/id}/number}/Reviewers",
        "{{PROD_JOURNAL_ID}}/Paper${{2/note/id}/number}/Authors",
    ]


def test_management_definition_explicitly_owns_active_state():
    source = definition("venue/manage_action_editors")
    assert "ddate" in source and source["ddate"] is None
    assert "expdate" in source and source["expdate"] is None
    assert source["readers"] == source["invitees"] == ["JMLR/Editors_In_Chief"]
