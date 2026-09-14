"""Production Editors reach the accepted record and its two final files."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from copy import deepcopy

import pytest


ROOT = Path(__file__).resolve().parents[2]
HELPER = (
    ROOT / "site_config/python_scripts/invitations/venue/production_editor_final_files.py"
)
REVIEW_HELPER = (
    ROOT / "site_config/python_scripts/invitations/venue/accepted_review_readers.py"
)
ACCEPTED = ROOT / "site_config/python_scripts/invitations/venue/accepted/postprocess.py"
INCLUDE = "# {{PYTHON_SCRIPT_FILE:invitations/venue/production_editor_final_files.py}}"
REVIEW_INCLUDE = "# {{PYTHON_SCRIPT_FILE:invitations/venue/accepted_review_readers.py}}"


class Journal:
    venue_id = "JMLR"

    def get_meta_invitation_id(self):
        return "JMLR/-/Edit"

    def get_review_id(self, number=None):
        return f"JMLR/Paper{number}/-/Review"


def load_helper(name="grant_production_editor_final_file_access"):
    namespace = {"openreview": SimpleNamespace(
        api=SimpleNamespace(Note=lambda **kwargs: SimpleNamespace(**kwargs)),
        OpenReviewException=RuntimeError,
    )}
    source = REVIEW_HELPER if name == "grant_accepted_peer_review_access" else HELPER
    exec(compile(source.read_text(encoding="utf-8"), str(source), "exec"), namespace)
    return namespace[name]


class Client:
    def __init__(self, reviews=None):
        self.edits = []
        self.reviews = reviews or []

    def post_note_edit(self, **kwargs):
        self.edits.append(kwargs)

    def get_notes(self, **kwargs):
        assert kwargs == {"forum": "forum", "invitation": "JMLR/Paper3/-/Review"}
        return self.reviews


def submission(readers=None, *, pdf="/pdf/a.pdf", supplement="/attachment/b.pdf"):
    content = {}
    if pdf is not None:
        content["pdf"] = {"value": pdf, "readers": ["JMLR", "JMLR/Editors_In_Chief"]}
    if supplement is not None:
        content["supplementary_material"] = {
            "value": supplement, "readers": ["JMLR", "JMLR/Editors_In_Chief"]
        }
    return SimpleNamespace(
        id="forum",
        readers=list(readers if readers is not None
                     else ["JMLR", "JMLR/Paper3/Action_Editors", "JMLR/Paper3/Authors"]),
        content=content,
    )


def test_the_record_and_both_files_gain_the_production_editors_group():
    client = Client()
    load_helper()(client, Journal(), submission())
    assert len(client.edits) == 1
    note = client.edits[0]["note"]
    assert note.readers == [
        "JMLR", "JMLR/Paper3/Action_Editors", "JMLR/Paper3/Authors", "JMLR/Production_Editors",
    ]
    assert set(note.content) == {"pdf", "supplementary_material"}
    for field in note.content.values():
        assert field["readers"][-1] == "JMLR/Production_Editors"
        assert field["value"]
    assert client.edits[0]["signatures"] == ["JMLR"]
    assert client.edits[0]["invitation"] == "JMLR/-/Edit"


def test_a_public_record_is_left_alone():
    client = Client()
    load_helper()(client, Journal(), submission(readers=["everyone"], pdf=None, supplement=None))
    assert client.edits == []


def test_running_twice_does_not_re_grant():
    client = Client()
    granted = submission(
        readers=["JMLR", "JMLR/Paper3/Authors", "JMLR/Production_Editors"], pdf=None, supplement=None
    )
    load_helper()(client, Journal(), granted)
    assert client.edits == []


def test_a_missing_file_field_is_skipped():
    client = Client()
    load_helper()(client, Journal(), submission(supplement=None))
    note = client.edits[0]["note"]
    assert set(note.content) == {"pdf"}


def test_acceptance_owns_the_grant():
    source = ACCEPTED.read_text(encoding="utf-8")
    assert INCLUDE in source
    assert REVIEW_INCLUDE in source
    assert "grant_production_editor_final_file_access(client, journal, submission)" in source
    assert "grant_accepted_peer_review_access(client, journal, submission)" in source


def test_acceptance_releases_review_content_to_paper_reviewers_without_identity_changes():
    reviews = [
        SimpleNamespace(id="review-1", readers=["JMLR/Editors_In_Chief", "JMLR/Paper3/Action_Editors", "JMLR/Paper3/Reviewer_a", "JMLR/Paper3/Authors"]),
        SimpleNamespace(id="review-2", readers=["JMLR/Editors_In_Chief", "JMLR/Paper3/Action_Editors", "JMLR/Paper3/Reviewer_b", "JMLR/Paper3/Reviewers", "JMLR/Paper3/Authors"]),
    ]
    client = Client(reviews)
    load_helper("grant_accepted_peer_review_access")(client, Journal(), SimpleNamespace(id="forum", number=3))
    assert len(client.edits) == 1
    assert client.edits[0]["note"].id == "review-1"
    assert client.edits[0]["note"].readers == [
        "JMLR/Editors_In_Chief", "JMLR/Paper3/Action_Editors", "JMLR/Paper3/Reviewer_a",
        "JMLR/Paper3/Authors", "JMLR/Paper3/Reviewers",
    ]
    assert client.edits[0]["signatures"] == ["JMLR"]


def test_eic_revision_file_schema_preserves_access_without_changing_other_fields():
    fields = {
        "pdf": {"value": {"param": {"type": "file", "extensions": ["pdf"]}}},
        "supplementary_material": {
            "value": {"param": {"type": "file", "optional": True, "deletable": True}},
            "readers": ["JMLR/Paper3/Authors"],
        },
        "abstract": {"value": {"param": {"type": "string"}}, "readers": ["JMLR"]},
    }
    revision = SimpleNamespace(
        id="JMLR/Paper3/-/EIC_Revision", readers=["JMLR"],
        edit={"readers": ["JMLR", "JMLR/Action_Editors", "JMLR/Paper3/Authors", "JMLR/Production_Editors"],
              "writers": ["JMLR"], "note": {"content": fields}},
    )
    expected = deepcopy(revision)
    expected.edit["readers"] = [
        "JMLR", "JMLR/Paper3/Action_Editors", "JMLR/Paper3/Authors", "JMLR/Production_Editors",
    ]
    for key in ("pdf", "supplementary_material"):
        expected.edit["note"]["content"][key]["readers"] = [
            "JMLR", "JMLR/Paper3/Action_Editors", "JMLR/Paper3/Authors", "JMLR/Production_Editors",
        ]
    helper = load_helper("preserve_production_editor_revision_file_readers")
    assert helper(Journal(), revision) is None
    assert vars(revision) == vars(expected)
    helper(Journal(), revision)
    assert vars(revision) == vars(expected)


@pytest.mark.parametrize("fields", [{}, {"pdf": {"value": {}}}, {"supplementary_material": {"value": {}}}])
def test_eic_revision_schema_skips_absent_file_without_adding_it(fields):
    revision = SimpleNamespace(
        id="JMLR/Paper3/-/EIC_Revision",
        edit={"readers": ["JMLR"], "note": {"content": deepcopy(fields)}},
    )
    load_helper("preserve_production_editor_revision_file_readers")(Journal(), revision)
    assert set(revision.edit["note"]["content"]) == set(fields)
    for field in revision.edit["note"]["content"].values():
        assert field["readers"] == ["JMLR", "JMLR/Production_Editors"]


@pytest.mark.parametrize("readers", [None, "JMLR", {"param": {"type": "group[]"}}])
def test_eic_revision_file_schema_rejects_nonexplicit_readers_before_mutating(readers):
    revision = SimpleNamespace(edit={"note": {"content": {"pdf": {"value": {}}}}})
    if readers is not None:
        revision.edit["readers"] = readers
    expected = deepcopy(revision)
    with pytest.raises(RuntimeError, match="EIC Revision file readers"):
        load_helper("preserve_production_editor_revision_file_readers")(Journal(), revision)
    assert vars(revision) == vars(expected)
