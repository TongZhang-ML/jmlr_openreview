"""Linked admission composes the pinned native validator without mutations."""
from copy import deepcopy
import json
import os
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import parse_qs, urlparse

import openreview
import pytest

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'site_config/python_scripts/invitations/venue/submission/preprocess.py'
UPSTREAM = Path(os.environ.get('JMLR_OPENREVIEW_PY_ROOT', ROOT.parent / 'openreview-py'))
CHECKED = 'Reject with encouragement to resubmit'


def note(id, **kwargs):
    defaults = dict(id=id, ddate=None, content={}, invitations=[], signatures=[])
    defaults.update(kwargs)
    return SimpleNamespace(**defaults)


def content(**kwargs):
    return {key: {'value': value} for key, value in kwargs.items()}


class Journal:
    venue_id = short_name = 'JMLR'
    rejected_venue_id = 'JMLR/Rejected'

    def get_previous_submission_id(self, submission):
        url = (submission.content or {}).get('previous_JMLR_submission_url', {}).get('value')
        return parse_qs(urlparse(url).query).get('id', [None])[0] if url else None

    def get_author_submission_id(self):
        return 'JMLR/-/Submission'

    def get_ae_decision_id(self, number):
        return f'JMLR/Paper{number}/-/Decision'

    def get_release_decision_id(self, number):
        return f'JMLR/Paper{number}/-/Decision_Release'

    def get_decision_approval_id(self, number):
        return f'JMLR/Paper{number}/-/Decision_Approval'

    def get_editors_in_chief_id(self):
        return 'JMLR/Editors_In_Chief'


class Client:
    def __init__(self):
        self.old = note('old', domain='JMLR', forum='old', number=12, invitations=['JMLR/-/Submission'],
            content=content(authorids=['~Author1'], venueid='JMLR/Rejected'))
        self.current = note('current', content=content(authorids=['~Author1']))
        self.decisions = [note('decision', forum='old', replyto='old',
            content=content(recommendation='Reject', resubmission_of_major_revision=CHECKED),
            invitations=['JMLR/Paper12/-/Decision', 'JMLR/Paper12/-/Decision_Release'])]
        self.approvals = [note('approval', forum='old', replyto='decision',
            content=content(approval="I approve the AE's decision."),
            signatures=['JMLR/Editors_In_Chief'])]
        self.queries = []

    def get_note(self, id):
        if id == 'old':
            return self.old
        if id == 'current':
            return self.current
        raise openreview.OpenReviewException({'status': 404, 'name': 'NotFoundError'})

    def get_notes(self, *, invitation, forum):
        self.queries.append((invitation, forum))
        assert forum == 'old'
        return self.approvals if invitation.endswith('Decision_Approval') else self.decisions


def callback():
    journal = Journal()
    fake = SimpleNamespace(
        journal=SimpleNamespace(JournalRequest=SimpleNamespace(get_journal=lambda *_: journal)),
        tools=SimpleNamespace(get_note=lambda client, id: client.get_note(id)),
        OpenReviewException=openreview.OpenReviewException,
    )
    native = (UPSTREAM / 'openreview/journal/process/submission_pre_process.py').read_text()
    native = native.replace('def process(', 'def _native_submission_preprocess(', 1).replace(
        'openreview.journal.Journal()',
        'openreview.journal.JournalRequest.get_journal(client, "local-request")')
    namespace = {'openreview': fake}
    exec(native + '\n' + SOURCE.read_text() + '\n' + SOURCE.with_name('eligible_previous.py').read_text(), namespace)
    return namespace['process']


def edit(*, previous='https://dev.openreview.net/forum?id=old'):
    fields = content(authorids=['~Author1'])
    if previous is not None:
        fields['previous_JMLR_submission_url'] = {'value': previous}
    return SimpleNamespace(
        invitation='JMLR/-/Submission',
        note=note(None, content=fields),
    )


def run(client, request=None):
    callback()(client, request or edit(), SimpleNamespace())


def denied(client, request=None):
    with pytest.raises(openreview.OpenReviewException, match='approved rejection decision'):
        run(client, request)


@pytest.mark.parametrize('checked', [CHECKED,
    'The authors may consider submitting a major revision at a later time.'])
def test_approved_released_encouragement_is_allowed(checked):
    client = Client()
    client.decisions[0].content['resubmission_of_major_revision']['value'] = checked
    run(client)
    assert client.queries == [('JMLR/Paper12/-/Decision', 'old'),
                              ('JMLR/Paper12/-/Decision_Approval', 'old')]


@pytest.mark.parametrize('checked', [None, '', False, True, 'No', 'false', [], [CHECKED], 1])
def test_unchecked_or_malformed_encouragement_is_denied(checked):
    client = Client()
    if checked is None:
        del client.decisions[0].content['resubmission_of_major_revision']
    else:
        client.decisions[0].content['resubmission_of_major_revision']['value'] = checked
    denied(client)


@pytest.mark.parametrize('state', ['JMLR/Submitted', 'JMLR/Under_Review', 'JMLR',
    'JMLR/Withdrawn', 'JMLR/Desk_Rejected', 'JMLR/Decision_Pending', None])
def test_only_completed_rejection_qualifies(state):
    client = Client()
    client.old.content['venueid']['value'] = state
    denied(client)
    assert not client.queries


@pytest.mark.parametrize('kind', ['missing', 'deleted', 'multiple', 'accepted', 'unreleased', 'wrong_forum'])
def test_final_decision_must_be_one_active_released_rejection(kind):
    client = Client()
    decision = client.decisions[0]
    if kind == 'missing':client.decisions = []
    if kind == 'deleted':decision.ddate = 1
    if kind == 'multiple':client.decisions.append(deepcopy(decision))
    if kind == 'accepted':decision.content['recommendation']['value'] = 'Accept as is'
    if kind == 'unreleased':decision.invitations = ['JMLR/Paper12/-/Decision']
    if kind == 'wrong_forum':decision.forum = 'other'
    denied(client)


@pytest.mark.parametrize('kind', ['missing', 'deleted', 'multiple', 'declined',
    'wrong_decision', 'wrong_forum', 'wrong_signer'])
def test_current_decision_needs_one_active_eic_approval(kind):
    client = Client()
    approval = client.approvals[0]
    if kind == 'missing':client.approvals = []
    if kind == 'deleted':approval.ddate = 1
    if kind == 'multiple':client.approvals.append(deepcopy(approval))
    if kind == 'declined':approval.content['approval']['value'] = "I don't approve the AE's decision."
    if kind == 'wrong_decision':approval.replyto = 'other'
    if kind == 'wrong_forum':approval.forum = 'other'
    if kind == 'wrong_signer':approval.signatures = ['~Author1']
    denied(client)


def test_deleted_history_does_not_block_one_valid_decision_and_approval():
    client = Client()
    for collection in (client.decisions, client.approvals):
        deleted = deepcopy(collection[0])
        deleted.ddate = 1
        collection.append(deleted)
    run(client)


@pytest.mark.parametrize('url', [None, ''])
def test_fresh_submission_has_no_admission_queries(url):
    client = Client()
    run(client, edit(previous=url))
    assert not client.queries


@pytest.mark.parametrize('field, value', [('ddate', 1), ('invitations', ['JMLR/-/Other'])])
def test_linked_root_must_be_an_active_submission(field, value):
    client = Client()
    setattr(client.old, field, value)
    denied(client)
    assert not client.queries


def test_native_beyond_pdf_validation_is_preserved():
    request = edit(previous=None)
    request.note.content.update(content(submission_length=['Beyond PDF submission']))
    with pytest.raises(openreview.OpenReviewException, match='Beyond PDF zip'):
        run(Client(), request)


@pytest.mark.parametrize('kind', ['missing', 'wrong_venue', 'reply', 'wrong_authors', 'self'])
def test_native_previous_link_validation_runs_first(kind):
    client, request = Client(), edit()
    if kind == 'missing':request.note.content['previous_JMLR_submission_url']['value'] = 'https://dev.openreview.net/forum?id=missing'
    if kind == 'wrong_venue':client.old.domain = 'Other'
    if kind == 'reply':client.old.forum = 'another-root'
    if kind == 'wrong_authors':client.old.content['authorids']['value'] = ['~Other1']
    if kind == 'self':request.note.id = 'old'
    with pytest.raises(openreview.OpenReviewException, match='shares at least one author'):
        run(client, request)
    assert not client.queries



def test_service_error_is_not_converted_to_permission():
    client = Client()
    failure = openreview.OpenReviewException({'status': 503, 'name': 'UnavailableError'})
    def fail(**_kwargs):raise failure
    client.get_notes = fail
    with pytest.raises(openreview.OpenReviewException) as caught:
        run(client)
    assert caught.value is failure


def test_sdk_note_fixture_pending_release_approval_and_deletion_sequence():
    """Run the composed native/JMLR validator over disposable SDK Note objects."""
    client = Client()
    client.old = openreview.api.Note(id='old', domain='JMLR', forum='old', number=12, invitations=['JMLR/-/Submission'],
        content=content(authorids=['~Author1'], venueid='JMLR/Rejected'))
    decision = openreview.api.Note(id='decision', forum='old', replyto='old',
        invitations=['JMLR/Paper12/-/Decision'],
        content=content(recommendation='Reject', resubmission_of_major_revision=CHECKED))
    approval = openreview.api.Note(id='approval', forum='old', replyto='decision',
        signatures=['JMLR/Editors_In_Chief'], content=content(approval="I approve the AE's decision."))
    client.decisions, client.approvals = [decision], []
    def check(allowed):
        before = [deepcopy(n.to_json()) for n in [client.old, *client.decisions, *client.approvals]]
        run(client) if allowed else denied(client)
        assert [n.to_json() for n in [client.old, *client.decisions, *client.approvals]] == before
    check(False)  # Pending/unreleased Decision.
    decision.invitations.append('JMLR/Paper12/-/Decision_Release')
    check(False)  # Release without approval.
    client.approvals.append(approval)
    check(True)
    approval.ddate = 1
    check(False)
    approval.ddate = None
    check(True)
    decision.ddate = 1
    check(False)


@pytest.mark.parametrize('failed_query', ['Decision', 'Decision_Approval'])
def test_sdk_query_failure_remains_closed_without_mutating_fixtures(failed_query):
    client = Client()
    original = client.get_notes
    failure = openreview.OpenReviewException({'status': 503, 'name': 'UnavailableError'})
    calls = []
    def query(**kwargs):
        calls.append(kwargs['invitation'])
        if kwargs['invitation'].endswith('/' + failed_query):
            raise failure
        return original(**kwargs)
    client.get_notes = query
    with pytest.raises(openreview.OpenReviewException) as caught:
        run(client)
    assert caught.value is failure
    assert calls.count('JMLR/Paper12/-/' + failed_query) == 1
    assert not client.old.ddate and not client.decisions[0].ddate and not client.approvals[0].ddate


def test_generated_new_note_id_is_not_mistaken_for_revision():
    client, request = Client(), edit()
    request.note.id = 'server-generated'
    run(client, request)


def test_only_initial_submission_uses_custom_admission_preprocessor():
    base = ROOT / 'site_config/invitations/venue'
    submission = json.loads((base / 'submission/invitation/invitation.json').read_text())
    expected = '{{PYTHON_SCRIPT_JSON:invitations/venue/submission/preprocess.py}}'
    assert submission['preprocess'] == expected
    assert not (base / 'revision/invitation/invitation.json').exists()
