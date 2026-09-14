"""JMLR invitation overlays must preserve editorial confidentiality."""
import json
from pathlib import Path

SITE = Path(__file__).resolve().parents[2] / "site_config/invitations"


def definition(name):
    return json.loads((SITE / name / "invitation/invitation.json").read_text())



def test_release_readers_are_paper_scoped_and_retractions_stay_private():
    for kind in ("retraction",):
        readers = definition(f"venue/{kind}_release")["edit"]["invitation"]["edit"]["note"]["readers"]
        expected = ["JMLR/Editors_In_Chief", "JMLR/Paper${5/content/noteNumber/value}/Action_Editors"]
        expected.append("JMLR/Paper${5/content/noteNumber/value}/Authors")
        assert readers == expected
        assert "everyone" not in readers
        assert "JMLR/Action_Editors" not in readers


def test_decision_release_uses_native_visibility_setting():
    assert not (SITE / 'venue/decision_release/invitation/invitation.json').exists()


def test_accepted_edit_history_is_paper_scoped():
    readers = definition("venue/accepted")["edit"]["readers"]
    assert readers == [
        "{{PROD_JOURNAL_ID}}",
        "{{PROD_JOURNAL_ID}}/Paper${{2/note/id}/number}/Action_Editors",
        "{{PROD_JOURNAL_ID}}/Paper${{2/note/id}/number}/Reviewers",
        "{{PROD_JOURNAL_ID}}/Paper${{2/note/id}/number}/Authors",
    ]
