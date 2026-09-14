import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "site_config"
INVITATION = SITE / "invitations/venue/publication_metadata/invitation/invitation.json"
EDGE = SITE / "invitations/venue/publication_metadata/edge/edge.json"


def test_metadata_payload_is_private_venue_written_and_not_a_forum_note():
    invitation = json.loads(INVITATION.read_text(encoding="utf-8"))
    edge = json.loads(EDGE.read_text(encoding="utf-8"))
    private = ["JMLR/Editors_In_Chief", "JMLR/Production_Editors"]

    assert invitation == {
        "id": "JMLR/-/Publication_Metadata",
        "readers": private,
        "writers": ["JMLR"],
        "invitees": ["JMLR"],
        "signatures": ["JMLR"],
    }
    assert edge["readers"] == private
    assert edge["writers"] == ["JMLR"]
    assert edge["signatures"] == ["JMLR"]
    assert edge["head"]["param"]["withInvitation"] == "JMLR/-/Submission"
    assert edge["tail"] == {"param": {"type": "group", "const": "JMLR"}}
    assert edge["label"] == {"param": {"regex": "^.+$"}}
    assert "forum" not in edge and "replyto" not in edge
