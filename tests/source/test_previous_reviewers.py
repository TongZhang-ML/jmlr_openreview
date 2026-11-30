"""The Submission callback credits only the admitted immediate round's review authors."""
from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace

import openreview
import pytest


SCRIPTS = Path(__file__).resolve().parents[2] / 'site_config/python_scripts/invitations/venue'


def content(**fields):
    return {key: {'value': value} for key, value in fields.items()}


class Client:
    def __init__(self):
        self.current = openreview.api.Note(id='new', forum='new', number=22, domain='JMLR',
            invitations=['JMLR/-/Submission'], content=content(authorids=['~Common1'],
            previous_JMLR_submission_url='https://openreview.net/forum?id=old', venueid='JMLR/Submitted'))
        self.previous = openreview.api.Note(id='old', forum='old', number=11, domain='JMLR',
            invitations=['JMLR/-/Submission'], content=content(authorids=['~Common1'], venueid='JMLR/Rejected',
            previous_JMLR_submission_url='https://openreview.net/forum?id=grandparent'))
        self.creation = openreview.api.Edit(id='creation', note=deepcopy(self.current))
        self.decision = openreview.api.Note(id='decision', forum='old', replyto='old',
            invitations=['JMLR/Paper11/-/Decision', 'JMLR/Paper11/-/Decision_Release'],
            content=content(recommendation='Reject', resubmission_of_major_revision='Reject with encouragement to resubmit'))
        self.approval = openreview.api.Note(id='approval', forum='old', replyto='decision',
            signatures=['JMLR/Editors_In_Chief'], content=content(approval="I approve the AE's decision."))
        self.reviews = [
            openreview.api.Note(id='review', forum='old', replyto='old', invitations=['JMLR/Paper11/-/Review'],
                                signatures=['JMLR/Paper11/Reviewer_kL8h']),
            openreview.api.Note(id='deleted', ddate=1),
        ]
        self.anonymous_members = ['~Reviewer1']
        self.invitation_writes, self.note_writes, self.replies = [], [], []
        self.group_writes = []
        self.volunteers = openreview.api.Group(id='JMLR/Paper22/Solicit_Reviewers',
            readers=['JMLR', 'JMLR/Paper22/Action_Editors'], members=[])
        self.race = None

    def get_note(self, id):
        return {'old': self.previous, 'new': self.current}[id]

    def get_notes(self, *, invitation, forum, trash=False):
        if invitation == 'JMLR/Paper22/-/Previous_Reviewers':
            assert forum == 'new' and trash
            return self.replies
        assert forum == 'old'
        return {'JMLR/Paper11/-/Decision': [self.decision],
                'JMLR/Paper11/-/Decision_Approval': [self.approval]}[invitation]

    def get_note_edits(self, **query):
        assert query == dict(note_id='new', invitation='JMLR/-/Submission', sort='tcdate:asc', limit=1, trash=True)
        return [self.creation]

    def get_all_notes(self, *, forum, invitation):
        assert (forum, invitation) == ('old', 'JMLR/Paper11/-/Review')
        return self.reviews

    def get_group(self, id):
        if id == self.volunteers.id:
            return self.volunteers
        members = {'JMLR/Paper11/Reviewer_kL8h': self.anonymous_members,
                   'JMLR/Paper22/Action_Editors': [], 'JMLR/Paper22/Authors': ['~Common1']}[id]
        return openreview.api.Group(id=id, members=members)

    def get_profile(self, id):
        assert id == '~Reviewer1'
        return openreview.Profile(id=id, content={'names': [
            {'fullname': 'Previous Name'}, {'fullname': 'Actual\nReviewer', 'preferred': True}]})

    def get_invitation(self, id):
        assert id == 'JMLR/Paper22/-/Previous_Reviewers'
        if not self.invitation_writes:
            raise openreview.OpenReviewException({'status': 404, 'name': 'NotFoundError'})
        return self.invitation_writes[0]['invitation']

    def get_invitations(self, id, trash=False):
        assert id == 'JMLR/Paper22/-/Previous_Reviewers' and trash
        return [write['invitation'] for write in self.invitation_writes]

    def post_invitation_edit(self, **kwargs):
        self.invitation_writes.append(kwargs)
        if self.race == 'invitation':
            raise openreview.OpenReviewException('concurrent create')

    def post_group_edit(self, **kwargs):
        assert self.replies
        if self.race == 'group':
            raise openreview.OpenReviewException('Volunteer group update failed')
        self.group_writes.append(kwargs)
        group = kwargs['group']
        self.volunteers.nonreaders = group.nonreaders
        self.volunteers.members.extend((group.members or {}).get('add', []))

    def post_note_edit(self, **kwargs):
        self.note_writes.append(kwargs)
        note = kwargs['note']
        note.id = 'reply'
        note.invitations = [kwargs['invitation']]
        self.replies.append(note)
        if self.race == 'reply':
            raise openreview.OpenReviewException('reply limit already reached')


@pytest.fixture
def run(monkeypatch):
    client = Client()
    journal = openreview.journal.Journal(client, 'JMLR', 'dummy', 'editor@example.invalid',
        'Journal of Machine Learning Research', 'JMLR', website='jmlr.org',
        settings={'skip_ac_recommendation': True})
    monkeypatch.setattr(openreview.journal.JournalRequest, 'get_journal', lambda *_: journal)
    overlay = json.loads((SCRIPTS.parents[2] / 'invitations/venue/submission/invitation/invitation.json').read_text())
    assert overlay['postprocesses'] == [
        {'script': '{{PYTHON_SCRIPT_JSON:invitations/venue/submission/postprocess.py}}'},
        {'script': '{{PYTHON_SCRIPT_JSON:invitations/venue/submission/previous_reviewers.py}}'},
    ]
    source = (SCRIPTS / 'submission/previous_reviewers.py').read_text()
    assert source.startswith('def process(')
    for file in ('submission/eligible_previous.py', 'native_setup_wait.py'):
        source = source.replace('# {{PYTHON_SCRIPT_FILE:invitations/venue/' + file + '}}', (SCRIPTS / file).read_text())
    namespace = {'openreview': openreview}
    exec(source, namespace)
    return client, lambda edit=None: namespace['process'](client, edit or client.creation, None)


@pytest.mark.parametrize('race', [None, 'invitation', 'reply'])
def test_single_private_forum_reply_even_with_suggestions_disabled_and_retries(run, race):
    client, process = run
    client.race = race
    client.reviews.append(deepcopy(client.reviews[0]))
    process()
    process()
    assert len(client.note_writes) == len(client.invitation_writes) == 1
    posted = client.note_writes[0]
    note = posted['note']
    assert note.content == content(title='Previous reviewers',
        reviewers='JMLR/Paper11/Reviewer_kL8h — Actual Reviewer (~Reviewer1)')
    assert note.replyto == note.forum == 'new'
    assert note.readers == ['JMLR', 'JMLR/Paper22/Action_Editors']
    assert note.nonreaders == ['JMLR/Paper11/Authors', 'JMLR/Paper22/Authors']
    assert note.writers == note.signatures == ['JMLR']
    for posted_edit in [client.invitation_writes[0], posted]:
        assert posted_edit['readers'] == posted_edit['writers'] == posted_edit['signatures'] == ['JMLR']
    invitation = client.invitation_writes[0]['invitation']
    assert posted['invitation'] == invitation.id == 'JMLR/Paper22/-/Previous_Reviewers'
    assert invitation.invitees == invitation.writers == invitation.signatures == invitation.readers == ['JMLR']
    assert invitation.maxReplies == 1 and not invitation.process and not invitation.post_processes
    assert invitation.edit['note']['replyto'] == invitation.edit['note']['forum'] == 'new'
    assert posted['nonreaders'] == invitation.edit['nonreaders'] == note.nonreaders
    assert invitation.edit['note']['nonreaders'] == note.nonreaders
    assert invitation.edit['note']['readers'] == note.readers
    assert len(client.group_writes) == 1
    write = client.group_writes[0]
    assert write['readers'] == write['writers'] == write['signatures'] == ['JMLR']
    group = write['group']
    assert group.id == 'JMLR/Paper22/Solicit_Reviewers'
    assert group.members == {'add': ['~Reviewer1']}
    assert group.nonreaders == note.nonreaders


@pytest.mark.parametrize('kind', ['new_paper', 'link_added', 'link_changed', 'edit_replayed',
                                  'wrong_venue', 'current_wrong_authors', 'deleted_creation', 'no_reviews'])
def test_revisions_cannot_retarget_identity_map_and_fresh_papers_have_none(run, kind):
    client, process = run
    edit = client.creation
    if kind == 'new_paper':
        del client.current.content['previous_JMLR_submission_url']
    if kind == 'link_added':
        del client.creation.note.content['previous_JMLR_submission_url']
    if kind == 'link_changed':
        client.current.content['previous_JMLR_submission_url']['value'] = 'https://openreview.net/forum?id=other'
    if kind == 'edit_replayed':
        edit = openreview.api.Edit(id='later', note=client.current)
    if kind == 'wrong_venue':
        client.current.domain = 'Other'
    if kind == 'current_wrong_authors':
        client.current.content['authorids']['value'] = ['~Other1']
    if kind == 'deleted_creation':
        client.creation.ddate = 1
    if kind == 'no_reviews':
        client.reviews = [client.reviews[1]]
    process(edit)
    assert not client.invitation_writes and not client.note_writes and not client.group_writes


@pytest.mark.parametrize('kind', ['previous_wrong_domain', 'previous_not_submission', 'previous_reply',
    'no_common_author', 'original_wrong_authors', 'unchecked', 'unreleased', 'declined', 'deleted', 'cross_paper_signature',
    'multi_signature', 'foreign_forum', 'no_members', 'ambiguous_members'])
def test_malformed_or_ineligible_sources_never_publish_identities(run, kind):
    client, process = run
    if kind == 'previous_wrong_domain': client.previous.domain = 'Other'
    if kind == 'previous_not_submission': client.previous.invitations = ['JMLR/-/Other']
    if kind == 'previous_reply': client.previous.forum = 'other'
    if kind == 'no_common_author': client.previous.content['authorids']['value'] = ['~Other1']
    if kind == 'original_wrong_authors': client.creation.note.content['authorids']['value'] = ['~Other1']
    if kind == 'unchecked': del client.decision.content['resubmission_of_major_revision']
    if kind == 'unreleased': client.decision.invitations.pop()
    if kind == 'declined': client.approval.content['approval']['value'] = 'Decline'
    if kind == 'deleted': client.previous.ddate = 1
    if kind == 'cross_paper_signature': client.reviews[0].signatures = ['JMLR/Paper1/Reviewer_kL8h']
    if kind == 'multi_signature': client.reviews[0].signatures.append('~User1')
    if kind == 'foreign_forum': client.reviews[0].forum = 'other'
    if kind == 'no_members': client.anonymous_members = []
    if kind == 'ambiguous_members': client.anonymous_members.append('~Other1')
    with pytest.raises(openreview.OpenReviewException):
        process()
    assert not client.invitation_writes and not client.note_writes and not client.group_writes


@pytest.mark.parametrize('kind', ['content', 'members_changed', 'wrong_acl', 'wrong_schema',
    'new_notification', 'missing_invitation', 'closed_and_missing_reply'])
def test_retry_rejects_drift_without_recreating_notes_or_invitations(run, kind):
    client, process = run
    process()
    stored = client.invitation_writes[0]['invitation']
    if kind == 'content':
        client.replies[0].content['reviewers']['value'] = 'Different reviewer'
    if kind == 'members_changed':
        client.reviews.clear()
    if kind == 'wrong_acl':
        client.replies[0].readers.append('everyone')
    if kind == 'wrong_schema':
        stored.edit['readers'] = ['everyone']
    if kind == 'new_notification':
        stored.process = 'function process() {}'
    if kind == 'missing_invitation':
        client.invitation_writes.clear()
    if kind == 'closed_and_missing_reply':
        client.replies.clear()
        stored.expdate = 1
    initial_writes = len(client.invitation_writes)
    with pytest.raises(openreview.OpenReviewException):
        process()
    assert len(client.invitation_writes) == initial_writes and len(client.note_writes) == 1
    assert len(client.group_writes) == 1


@pytest.mark.parametrize('field', ['responseArchiveDate', 'expdate', 'ddate'])
def test_valid_closed_invitation_can_be_verified_without_posting(run, field):
    client, process = run
    process()
    setattr(client.invitation_writes[0]['invitation'], field, 1)
    process()
    assert len(client.invitation_writes) == len(client.note_writes) == 1


def test_failed_group_update_can_retry_after_note_is_saved(run):
    client, process = run
    client.volunteers.members = ['~Volunteer1']
    client.volunteers.nonreaders = ['~Excluded1']
    client.race = 'group'
    with pytest.raises(openreview.OpenReviewException, match='Volunteer group update failed'):
        process()
    assert len(client.note_writes) == 1
    assert client.volunteers.members == ['~Volunteer1']

    client.race = None
    process()
    assert len(client.note_writes) == len(client.group_writes) == 1
    assert client.volunteers.members == ['~Volunteer1', '~Reviewer1']
    assert client.volunteers.nonreaders == ['~Excluded1', 'JMLR/Paper11/Authors', 'JMLR/Paper22/Authors']


def test_exemption_requires_the_native_private_group(run):
    client, process = run
    client.volunteers.readers.append('everyone')
    with pytest.raises(openreview.OpenReviewException, match='Unexpected readers'):
        process()
    assert len(client.note_writes) == 1
    assert not client.group_writes
