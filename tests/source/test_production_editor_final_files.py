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
        id="forum", number=3,
        readers=list(readers if readers is not None
                     else ["JMLR", "JMLR/Paper3/Action_Editors", "JMLR/Paper3/Authors"]),
        content=content,
    )


def test_the_record_and_both_files_gain_the_production_editors_group():
    client = Client()
    load_helper()(client, Journal(), submission())
    assert len(client.edits) == 1
    note = client.edits[0]["note"]
    required = {"JMLR", "JMLR/Editors_In_Chief", "JMLR/Paper3/Action_Editors",
                "JMLR/Paper3/Authors", "JMLR/Production_Editors"}
    assert set(note.readers) == required
    assert set(note.content) == {"pdf", "supplementary_material"}
    for field in note.content.values():
        assert set(field["readers"]) == required
        assert field["value"]
    assert client.edits[0]["signatures"] == ["JMLR"]
    assert client.edits[0]["invitation"] == "JMLR/-/Edit"


def test_a_public_record_is_refused_before_mutation():
    client = Client()
    with pytest.raises(RuntimeError, match="must remain private"):
        load_helper()(client, Journal(), submission(readers=["everyone"], pdf=None, supplement=None))
    assert client.edits == []


def test_running_twice_does_not_re_grant():
    client = Client()
    granted = submission(
        readers=["JMLR", "JMLR/Editors_In_Chief", "JMLR/Paper3/Action_Editors",
                 "JMLR/Paper3/Authors", "JMLR/Production_Editors"], pdf=None, supplement=None
    )
    load_helper()(client, Journal(), granted)
    assert client.edits == []


def test_a_missing_file_field_is_skipped():
    client = Client()
    load_helper()(client, Journal(), submission(supplement=None))
    note = client.edits[0]["note"]
    assert set(note.content) == {"pdf"}


def test_file_without_explicit_readers_preserves_inherited_root_access():
    client = Client()
    paper = submission(supplement=None)
    paper.content['pdf'].pop('readers')
    load_helper()(client, Journal(), paper)
    assert client.edits[0]['note'].content['pdf']['readers'] == [
        *paper.readers, 'JMLR/Editors_In_Chief', 'JMLR/Production_Editors',
    ]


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
        "JMLR/Editors_In_Chief",
    ]
    for key in ("pdf", "supplementary_material"):
        expected.edit["note"]["content"][key]["readers"] = [
            "JMLR", "JMLR/Paper3/Action_Editors", "JMLR/Paper3/Authors", "JMLR/Production_Editors",
            "JMLR/Editors_In_Chief",
        ]
    expected.edit['note']['content']['supplementary_material']['readers'] = [
        'JMLR/Paper3/Authors', 'JMLR', 'JMLR/Editors_In_Chief',
        'JMLR/Paper3/Action_Editors', 'JMLR/Production_Editors',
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
        assert field["readers"] == ["JMLR", "JMLR/Editors_In_Chief", "JMLR/Paper3/Action_Editors",
                                    "JMLR/Paper3/Authors", "JMLR/Production_Editors"]


@pytest.mark.parametrize("readers", [None, "JMLR", {"param": {"type": "group[]"}}])
def test_eic_revision_file_schema_rejects_nonexplicit_readers_before_mutating(readers):
    revision = SimpleNamespace(edit={"note": {"content": {"pdf": {"value": {}}}}})
    if readers is not None:
        revision.edit["readers"] = readers
    expected = deepcopy(revision)
    with pytest.raises(RuntimeError, match="EIC Revision file readers"):
        load_helper("preserve_production_editor_revision_file_readers")(Journal(), revision)
    assert vars(revision) == vars(expected)


@pytest.mark.parametrize('empty', ['', None])
def test_present_empty_supplement_receives_all_required_readers_without_changing_metadata(empty):
    paper=submission(supplement='')
    paper.content['supplementary_material']={'value':empty,'readers':['JMLR/Production_Editors'],
                                            'custom_metadata':'retained'}
    original=deepcopy(paper)
    client=Client();helper=load_helper()
    helper(client,Journal(),paper)
    note=client.edits[0]['note']
    field=note.content['supplementary_material']
    assert field['value'] is empty and field['custom_metadata']=='retained'
    assert set(field['readers'])=={'JMLR','JMLR/Editors_In_Chief','JMLR/Paper3/Action_Editors',
                                  'JMLR/Paper3/Authors','JMLR/Production_Editors'}
    assert vars(paper)==vars(original)
    paper.readers=note.readers;paper.content.update(note.content)
    helper(client,Journal(),paper)
    assert len(client.edits)==1


def test_acceptance_scopes_existing_native_role_readers_without_adding_global_or_unrelated_groups():
    native=['JMLR','JMLR/Action_Editors','JMLR/Authors','JMLR/Reviewers']
    paper=submission(readers=native)
    paper.content['pdf']['readers']=list(native)
    client=Client();load_helper()(client,Journal(),paper)
    note=client.edits[0]['note']
    for readers in (note.readers,note.content['pdf']['readers']):
        assert 'JMLR/Paper3/Reviewers' in readers
        assert not {'JMLR/Action_Editors','JMLR/Authors','JMLR/Reviewers','JMLR/Paper99/Reviewers'} & set(readers)


def test_public_file_readers_abort_before_any_root_or_file_edit():
    paper=submission();paper.content['supplementary_material']['readers']=['everyone']
    client=Client()
    with pytest.raises(RuntimeError,match='must remain private'):load_helper()(client,Journal(),paper)
    assert client.edits==[]


def test_eic_revision_and_acceptance_have_same_required_roles_and_preserve_optional_scoped_reviewers():
    paper=submission(supplement='')
    client=Client();load_helper()(client,Journal(),paper)
    accepted=client.edits[0]['note']
    revision=SimpleNamespace(id='JMLR/Paper3/-/EIC_Revision',edit={
        'readers':['JMLR','JMLR/Action_Editors','JMLR/Authors','JMLR/Reviewers'],
        'note':{'content':{'pdf':{'value':{'param':{'type':'file'}}},
                           'supplementary_material':{'value':{'param':{'optional':True}}}}}})
    load_helper('preserve_production_editor_revision_file_readers')(Journal(),revision)
    for name in ('pdf','supplementary_material'):
        readers=revision.edit['note']['content'][name]['readers']
        assert set(accepted.content[name]['readers'])<=set(readers)
        assert set(readers)-set(accepted.content[name]['readers'])=={'JMLR/Paper3/Reviewers'}
        assert 'JMLR/Reviewers' not in readers


def test_eic_revision_public_file_readers_fail_before_mutating_any_field():
    revision=SimpleNamespace(id='JMLR/Paper3/-/EIC_Revision',edit={'readers':['JMLR'],
        'note':{'content':{'pdf':{'value':{}},'supplementary_material':{'value':{},'readers':['everyone']}}}})
    expected=deepcopy(revision)
    with pytest.raises(RuntimeError,match='must remain private'):
        load_helper('preserve_production_editor_revision_file_readers')(Journal(),revision)
    assert vars(revision)==vars(expected)


def test_native_generated_eic_revision_scopes_supplement_number_template():
    # Shape read back from a fresh native EIC Revision: edit readers are already
    # concrete, but supplementary_material retains Journal's note-number template.
    revision = SimpleNamespace(id='JMLR/Paper3/-/EIC_Revision', edit={
        'readers': ['JMLR', 'JMLR/Paper3/Action_Editors',
                    'JMLR/Paper3/Reviewers', 'JMLR/Paper3/Authors'],
        'note': {'content': {
            'pdf': {'value': {'param': {'type': 'file', 'extensions': ['pdf'], 'maxSize': 50}}},
            'supplementary_material': {
                'value': {'param': {'type': 'file', 'extensions': ['zip', 'pdf'],
                                    'maxSize': 10, 'optional': True, 'deletable': True}},
                'readers': ['JMLR', 'JMLR/Paper${4/number}/Action_Editors',
                            'JMLR/Paper${4/number}/Reviewers', 'JMLR/Paper${4/number}/Authors']},
        }}})
    before = deepcopy(revision)
    helper = load_helper('preserve_production_editor_revision_file_readers')
    helper(Journal(), revision)
    required = {'JMLR', 'JMLR/Editors_In_Chief', 'JMLR/Paper3/Action_Editors',
                'JMLR/Paper3/Authors', 'JMLR/Production_Editors'}
    for name, field in revision.edit['note']['content'].items():
        assert set(field['readers']) == required | {'JMLR/Paper3/Reviewers'}
        assert field['value'] == before.edit['note']['content'][name]['value']
    assert set(revision.edit['readers']) == required | {'JMLR/Paper3/Reviewers'}
    normalized = deepcopy(revision)
    helper(Journal(), revision)
    assert vars(revision) == vars(normalized)


@pytest.mark.parametrize('reader', [
    'JMLR/Paper${3/number}/Authors', 'JMLR/Paper${4/id}/Authors',
    'Other/Paper${4/number}/Authors', 'JMLR/Paper${4/number}/Editors_In_Chief',
])
def test_unknown_revision_file_templates_still_abort_atomically(reader):
    revision = SimpleNamespace(id='JMLR/Paper3/-/EIC_Revision', edit={
        'readers': ['JMLR'], 'note': {'content': {
            'pdf': {'value': {}}, 'supplementary_material': {'value': {}, 'readers': [reader]}}}})
    before = deepcopy(revision)
    with pytest.raises(RuntimeError, match='required paper-scoped roles'):
        load_helper('preserve_production_editor_revision_file_readers')(Journal(), revision)
    assert vars(revision) == vars(before)


def test_revision_number_template_is_not_allowed_in_actual_root_file_readers():
    paper = submission()
    paper.content['supplementary_material']['readers'] = ['JMLR/Paper${4/number}/Authors']
    client = Client()
    with pytest.raises(RuntimeError, match='required paper-scoped roles'):
        load_helper()(client, Journal(), paper)
    assert client.edits == []


@pytest.mark.parametrize('reader',['~Unrelated1','JMLR/Paper99/Reviewers','JMLR/Paper99/Authors',
                                  'JMLR/Paper3/Reviewer_a'])
@pytest.mark.parametrize('location',['root','file','revision_edit','revision_file'])
def test_unrecognized_or_wrong_paper_readers_abort_atomically(reader,location):
    helper=load_helper('preserve_production_editor_revision_file_readers')
    if location in ('root','file'):
        paper=submission()
        if location=='root':paper.readers.append(reader)
        else:paper.content['supplementary_material']['readers'].append(reader)
        expected=deepcopy(paper);client=Client()
        with pytest.raises(RuntimeError,match='required paper-scoped roles'):
            load_helper()(client,Journal(),paper)
        assert client.edits==[] and vars(paper)==vars(expected)
    else:
        revision=SimpleNamespace(id='JMLR/Paper3/-/EIC_Revision',edit={'readers':['JMLR'],
            'note':{'content':{'pdf':{'value':{}},'supplementary_material':{'value':{}}}}})
        if location=='revision_edit':revision.edit['readers'].append(reader)
        else:revision.edit['note']['content']['supplementary_material']['readers']=[reader]
        expected=deepcopy(revision)
        with pytest.raises(RuntimeError,match='required paper-scoped roles'):
            helper(Journal(),revision)
        assert vars(revision)==vars(expected)
