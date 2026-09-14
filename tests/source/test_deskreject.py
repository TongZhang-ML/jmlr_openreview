"""Guard batch desk rejection without posting to a server."""

import csv
import copy
import importlib.util
import json
from pathlib import Path

import openreview
import pytest

from helpers import deskreject, screening

fixture_spec = importlib.util.spec_from_file_location(
    'screening_test_fixtures', Path(__file__).with_name('test_screening.py'))
fixture_module = importlib.util.module_from_spec(fixture_spec)
fixture_spec.loader.exec_module(fixture_module)
Client = fixture_module.Client


@pytest.fixture
def run(tmp_path):
    client = Client()
    journal = openreview.journal.Journal(client=client, venue_id='JMLR', secret_key='fixture',
        contact_info='fixture@example.org', full_name='Journal of Machine Learning Research', short_name='JMLR')
    source = tmp_path / 'review.csv'
    with source.open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(('id', 'reason'))
        writer.writerow(('paper', 'Out of scope.'))
    screening.download(client, 'JMLR', tmp_path / 'export')
    return client, journal, source, tmp_path / 'reject.json'


def preview(client, journal, request_id, source, record):
    return deskreject.preview(client, journal, request_id, source, record,
                               screening_record=source.parent / 'export/screening.json')


def test_preview_and_apply_native_invitation(run):
    client, journal, source, record = run
    result = preview(client, journal, 'request1', source, record)
    assert result['phase'] == 'preview' and not client.writes
    assert record.stat().st_mode & 0o777 == 0o600
    assert deskreject.apply(client, journal, 'request1', record, confirm=True)['phase'] == 'complete'
    assert client.writes == ['JMLR/Paper1/-/Desk_Rejection']
    assert json.loads(record.read_text())['completed'] == [{'id': 'paper', 'edit_id': 'edit1'}]
    with pytest.raises(ValueError, match='unused preview'):
        deskreject.apply(client, journal, 'request1', record, confirm=True)
    assert len(client.writes) == 1


@pytest.mark.parametrize('reason', ['', '   '])
def test_optional_reason_omits_native_comment(run, reason):
    client, journal, source, record = run
    with source.open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(('id', 'reason'))
        writer.writerow(('paper', reason))
    result = preview(client, journal, 'request1', source, record)
    assert result['papers'][0]['reason'] == ''
    assert not client.writes
    def post(**kwargs):
        assert kwargs['invitation'] == 'JMLR/Paper1/-/Desk_Rejection'
        assert kwargs['signatures'] == ['JMLR/Editors_In_Chief']
        assert kwargs['await_process'] is True
        assert not kwargs['note'].content
        client.writes.append(kwargs['invitation'])
        client.papers['paper'].content['venueid']['value'] = 'JMLR/Desk_Rejected'
        return {'id': 'blank-comment-edit'}
    client.post_note_edit = post
    assert deskreject.apply(client, journal, 'request1', record, confirm=True)['phase'] == 'complete'
    assert len(client.writes) == 1


@pytest.mark.parametrize('rows', [[], [('', 'reason')],
                                  [('paper', 'reason'), ('paper', 'other')], [('paper', 'x' * 200001)]])
def test_invalid_csv_rejected(run, rows):
    client, journal, source, record = run
    with source.open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(('id', 'reason'))
        writer.writerows(rows)
    with pytest.raises(ValueError):
        preview(client, journal, 'request1', source, record)
    assert not record.exists() and not client.writes


@pytest.mark.parametrize('change', ['paper', 'group', 'edge', 'invitation', 'existing', 'expired'])
def test_stale_preview_refuses_all_writes(run, change):
    client, journal, source, record = run
    preview(client, journal, 'request1', source, record)
    if change == 'paper':
        client.papers['paper'].tmdate += 1
    elif change == 'group':
        client.groups['JMLR/Paper1/Action_Editors'].members = ['~AE1']
    elif change == 'edge':
        client.edges = [openreview.api.Edge(invitation='JMLR/Action_Editors/-/Assignment', head='paper', tail='~AE1')]
    elif change == 'invitation':
        client.invitations['JMLR/Paper1/-/Desk_Rejection'].edit['note']['readers'] = ['everyone']
    elif change == 'expired':
        client.invitations['JMLR/Paper1/-/Desk_Rejection'].expdate = 1
    else:
        client.rejections = [openreview.api.Note(id='existing')]
    with pytest.raises(ValueError):
        deskreject.apply(client, journal, 'request1', record, confirm=True)
    assert not client.writes and json.loads(record.read_text())['phase'] == 'preview'


@pytest.mark.parametrize('change', ['confirm', 'role', 'request', 'api', 'corrupt'])
def test_identity_and_confirmation_guards(run, change):
    client, journal, source, record = run
    preview(client, journal, 'request1', source, record)
    if change == 'role':
        client.eic = False
    elif change == 'api':
        client.baseurl = 'https://api2.openreview.net'
    elif change == 'corrupt':
        data = json.loads(record.read_text())
        data['snapshot'][0]['reason'] = 'Other'
        record.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        deskreject.apply(client, journal, 'other' if change == 'request' else 'request1',
                         record, confirm=change != 'confirm')
    assert not client.writes


def test_failure_is_recorded_and_not_replayed(run):
    client, journal, source, record = run
    preview(client, journal, 'request1', source, record)
    def timeout(**kwargs):
        client.writes.append('attempted')
        raise TimeoutError('uncertain server result')
    client.post_note_edit = timeout
    with pytest.raises(TimeoutError):
        deskreject.apply(client, journal, 'request1', record, confirm=True)
    assert json.loads(record.read_text())['phase'] == 'failed'
    with pytest.raises(ValueError, match='unused preview'):
        deskreject.apply(client, journal, 'request1', record, confirm=True)
    assert client.writes == ['attempted']


def add_second(client, source):
    second = copy.deepcopy(client.papers['paper'])
    second.id, second.forum, second.number = 'second', 'second', 2
    client.papers['second'] = second
    group = copy.deepcopy(client.groups['JMLR/Paper1/Action_Editors'])
    group.id = 'JMLR/Paper2/Action_Editors'
    client.groups[group.id] = group
    invitation = copy.deepcopy(client.invitations['JMLR/Paper1/-/Desk_Rejection'])
    invitation.id = 'JMLR/Paper2/-/Desk_Rejection'
    invitation.edit['note'].update(forum='second', replyto='second')
    client.invitations[invitation.id] = invitation
    with source.open('a', newline='') as stream:
        csv.writer(stream).writerow(('second', 'Out of scope.'))
    screening.download(client, 'JMLR', source.parent / 'export2')
    (source.parent / 'export/screening.json').write_bytes(
        (source.parent / 'export2/screening.json').read_bytes())


def test_entire_batch_rechecked_before_first_write(run):
    client, journal, source, record = run
    add_second(client, source)
    preview(client, journal, 'request1', source, record)
    client.papers['second'].tmdate += 1
    with pytest.raises(ValueError, match='changed'):
        deskreject.apply(client, journal, 'request1', record, confirm=True)
    assert not client.writes


def test_perpaper_recheck_records_partial_run(run):
    client, journal, source, record = run
    add_second(client, source)
    preview(client, journal, 'request1', source, record)
    original = client.post_note_edit
    def post(**kwargs):
        result = original(**kwargs)
        client.groups['JMLR/Paper2/Action_Editors'].members = ['~AE1']
        return result
    client.post_note_edit = post
    with pytest.raises(ValueError, match='already has'):
        deskreject.apply(client, journal, 'request1', record, confirm=True)
    data = json.loads(record.read_text())
    assert data['phase'] == 'failed'
    assert data['completed'] == [{'id': 'paper', 'edit_id': 'edit1'}]
    assert client.writes == ['JMLR/Paper1/-/Desk_Rejection']


def test_callback_without_terminal_state_is_not_success(run):
    client, journal, source, record = run
    preview(client, journal, 'request1', source, record)
    client.post_note_edit = lambda **kwargs: {'id': 'edit1'}
    with pytest.raises(ValueError, match='native callback'):
        deskreject.apply(client, journal, 'request1', record, confirm=True)
    assert json.loads(record.read_text())['phase'] == 'failed'


def test_apply_confirmation_required_before_login(monkeypatch):
    monkeypatch.setattr(deskreject, 'connect', lambda *args: pytest.fail('must not log in'))
    with pytest.raises(SystemExit):
        deskreject.main(['--base-url', 'http://localhost:3001', '--request-id', 'request1',
                         '--record', 'reject.json', 'apply'])


@pytest.mark.parametrize('change', ['missing', 'stale', 'api', 'venue', 'absent', 'duplicate'])
def test_screening_manifest_guards_before_preview(run, change):
    client, journal, source, record = run
    manifest = source.parent / 'export/screening.json'
    if change == 'missing':
        with pytest.raises(ValueError, match='Provide the screening'):
            deskreject.preview(client, journal, 'request1', source, record)
        return
    data = json.loads(manifest.read_text())
    if change == 'stale':
        client.papers['paper'].tmdate += 1
    elif change == 'api':
        data['api_base_url'] = 'https://api2.openreview.net'
    elif change == 'venue':
        data['venue'] = 'Other'
    elif change == 'absent':
        data['papers'] = []
    else:
        data['papers'] *= 2
    manifest.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        preview(client, journal, 'request1', source, record)
    assert not record.exists() and not client.writes


def test_csv_can_select_subset_of_screening_batch(run):
    client, journal, source, record = run
    add_second(client, source)
    with source.open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(('id', 'reason'))
        writer.writerow(('paper', 'Out of scope.'))
    assert len(preview(client, journal, 'request1', source, record)['papers']) == 1
