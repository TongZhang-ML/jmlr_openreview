"""Exercise merged Journal builders and sharing with public JMLR settings.

API calls are recorded locally; these checks do not qualify remote permissions.
"""

from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace

import openreview
import pytest


ROOT = Path(__file__).resolve().parents[2]
SETTINGS = json.loads((ROOT / 'site_config/openreview.json').read_text())['defaults']['request_form']


@pytest.fixture
def journal():
    journal = openreview.journal.Journal(
        SimpleNamespace(get_invitation=lambda **_kwargs: None),
        'JMLR', 'local-test-seed', 'editors@example.invalid',
        'Journal of Machine Learning Research', 'JMLR', settings=deepcopy(SETTINGS),
    )
    journal.request_form_id = 'local-test-request'
    return journal


def test_native_visibility_uses_paper_ae_and_retains_editorial_oversight(journal):
    assert journal.get_submission_visibility() == 'assigned_action_editor'
    assert not journal.is_submission_public()
    assert journal.get_release_decision_readers(7) == [
        'JMLR/Editors_In_Chief', 'JMLR/Paper7/Action_Editors',
        'JMLR/Paper7/Reviewers', 'JMLR/Paper7/Authors',
    ]
    assert 'JMLR/Action_Editors' not in journal.get_official_comment_readers(7)
    assert not journal.should_skip_ac_recommendation()


def test_native_submission_builder_accepts_string_tracks_and_public_fields(journal):
    saved = []
    journal.invitation_builder.save_invitation = saved.append
    journal.invitation_builder.set_submission_invitation()
    assert len(saved) == 1
    fields = saved[0].edit['note']['content']
    track = fields['track']['value']['param']
    assert track['enum'] == ['Regular', 'OSS', 'Award']
    assert track['default'] == 'Regular'
    assert not track.get('optional', False)
    assert 'track_id' not in fields
    assert {'previous_JMLR_submission_url', 'pdf', 'code', 'cover_letter'} <= fields.keys()
    assert 'share_previous_submission_with_action_editors' not in saved[0].process


def test_native_track_invitations_use_the_same_string_labels(journal):
    saved = []
    journal.invitation_builder.save_invitation = saved.append
    journal.invitation_builder.set_ae_track_invitations()
    invitations = {invitation.id: invitation for invitation in saved}
    assert set(invitations) == {journal.get_ae_track_id(), journal.get_ae_track_score_id()}
    track = invitations[journal.get_ae_track_id()]
    assert track.edit['label']['param']['enum'] == SETTINGS['tracks']
    assert 'JMLR/Editors_In_Chief' in track.invitees


def test_native_decision_builder_supplies_readers_without_jmlr_override(journal):
    saved = []
    journal.invitation_builder.save_invitation = saved.append
    journal.invitation_builder.set_decision_release_invitation()
    readers = saved[0].edit['invitation']['edit']['note']['readers']
    assert readers == journal.get_release_decision_readers('${5/content/noteNumber/value}')
    assert 'JMLR/Action_Editors' not in readers


def test_native_previous_url_parser_accepts_copied_links(journal):
    submission = openreview.api.Note(content={'previous_JMLR_submission_url': {
        'value': 'https://dev.openreview.net/forum?noteId=reply&id=previous',
    }})
    assert journal.get_previous_submission_id(submission) == 'previous'


@pytest.mark.parametrize('shared_author', [True, False])
def test_native_resubmission_sharing_targets_manuscript_reviews_and_decision(journal, shared_author):
    old = openreview.api.Note(id='old', number=1, domain='JMLR',
        invitations=['JMLR/-/Submission'], readers=['JMLR'],
        content={'authorids': {'value': ['~Original_Author1']}})
    new = openreview.api.Note(id='new', number=2, domain='JMLR', content={
        'authorids': {'value': ['~Original_Author1' if shared_author else '~Other_Author1']},
        'previous_JMLR_submission_url': {'value': 'https://openreview.net/forum?id=old'},
    })
    replies = [openreview.api.Note(id=name, invitations=[invitation], readers=['JMLR'])
               for name, invitation in [('review', journal.get_review_id(1)),
                                         ('decision', journal.get_ae_decision_id(1)),
                                         ('rating', 'JMLR/Paper1/Reviewer_1/-/Rating')]]
    edits, members = [], []
    group = openreview.api.Group(id=journal.get_resubmission_readers_id(1), members=[])
    def add_members(target, added):
        assert target.id == group.id
        members.append(added)
        group.members.append(added)
    journal.client = SimpleNamespace(
        get_note=lambda **_kwargs: old,
        get_group=lambda **_kwargs: group,
        get_all_notes=lambda **_kwargs: [old, *replies],
        add_members_to_group=add_members,
        post_note_edit=lambda **kwargs: edits.append(kwargs),
    )
    journal.share_previous_submission_with_action_editors(new)
    if not shared_author:
        assert not edits and not members
        return
    assert members == ['JMLR/Paper2/Action_Editors']
    assert {edit['note'].id for edit in edits} == {'old', 'review', 'decision'}
    for edit in edits:
        assert edit['note'].readers == {'add': ['JMLR/Paper1/Resubmission_Readers']}
        assert edit['signatures'] == ['JMLR']
