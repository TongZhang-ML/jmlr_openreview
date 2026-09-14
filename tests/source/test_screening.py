"""Offline checks for private, read-only EIC screening exports."""

import copy
import csv
import json
from types import SimpleNamespace

import openreview
import pytest

from helpers import screening
from helpers.access import require_role


class Client:
    baseurl = 'http://localhost:3001'
    profile = SimpleNamespace(id='~Editor1')

    def __init__(self):
        self.eic = True
        self.pe = False
        self.papers = {'paper': openreview.api.Note(id='paper', forum='paper', number=1,
            domain='JMLR', invitations=['JMLR/-/Submission'], cdate=1000, tmdate=1000,
            content={'title': {'value': '../../private'}, 'track': {'value': 'Regular'},
                     'pdf': {'value': '/attachment?id=paper'},
                     'venueid': {'value': 'JMLR/Submitted'}})}
        self.groups = {'JMLR/Paper1/Action_Editors': openreview.api.Group(
            id='JMLR/Paper1/Action_Editors', members=[])}
        self.edges = []
        self.invitations = {'JMLR/Paper1/-/Desk_Rejection': openreview.api.Invitation(
            id='JMLR/Paper1/-/Desk_Rejection', edit={'signatures': ['JMLR/Editors_In_Chief'],
                'note': {'forum': 'paper', 'replyto': 'paper'}})}
        self.rejections = []
        self.writes = []

    def get_groups(self, *, id, member):
        assert member == self.profile.id
        return [SimpleNamespace(id=id)] if (id.endswith('/Editors_In_Chief') and self.eic
                                           or id.endswith('/Production_Editors') and self.pe) else []

    def get_all_notes(self, *, invitation, domain=None, forum=None):
        return copy.deepcopy(list(self.papers.values()) if invitation == 'JMLR/-/Submission'
                             else self.rejections)

    def get_note(self, id):
        return copy.deepcopy(self.papers[id])

    def get_group(self, id):
        return copy.deepcopy(self.groups[id])

    def get_all_edges(self, **kwargs):
        return copy.deepcopy(self.edges)

    def get_attachment(self, *, id, field_name):
        assert id in self.papers and field_name == 'pdf'
        return b'%PDF-test'

    def get_invitation(self, id):
        return copy.deepcopy(self.invitations[id])

    def post_note_edit(self, *, invitation, signatures, note, await_process):
        assert signatures == ['JMLR/Editors_In_Chief'] and await_process is True
        assert note.to_json() == {'content': {'desk_reject_comments': {'value': 'Out of scope.'}}}
        self.writes.append(invitation)
        self.papers['paper'].content['venueid']['value'] = 'JMLR/Desk_Rejected'
        return {'id': 'edit1'}


def test_screening_private_download(tmp_path):
    client = Client()
    output = tmp_path / 'batch'
    result = screening.download(client, 'JMLR', output)
    assert result['papers'][0]['id'] == 'paper'
    assert set(result['files']) == {'paper-1.pdf', 'screening.json', 'review.csv'}
    assert output.stat().st_mode & 0o777 == 0o700
    assert all(path.stat().st_mode & 0o777 == 0o600 for path in output.iterdir())
    assert (output / 'paper-1.pdf').read_bytes() == b'%PDF-test'
    assert list(csv.DictReader((output / 'review.csv').open())) == [{'id': 'paper', 'reason': ''}]
    assert json.loads((output / 'screening.json').read_text())['api_base_url'] == client.baseurl
    assert not client.writes
    with pytest.raises(ValueError, match='already exists'):
        screening.download(client, 'JMLR', output)


@pytest.mark.parametrize('change', ['assigned_group', 'assigned_edge', 'terminal', 'different_venue'])
def test_screening_excludes_noneligible(change):
    client = Client()
    if change == 'assigned_group':
        client.groups['JMLR/Paper1/Action_Editors'].members = ['~AE1']
    elif change == 'assigned_edge':
        client.edges = [openreview.api.Edge(invitation='JMLR/Action_Editors/-/Assignment', head='paper', tail='~AE1')]
    elif change == 'terminal':
        client.papers['paper'].content['venueid']['value'] = 'JMLR/Rejected'
    else:
        client.papers['paper'].domain = 'Other'
        with pytest.raises(ValueError, match='not an unassigned'):
            screening.eligible(client, 'JMLR')
        return
    assert screening.eligible(client, 'JMLR') == []


def test_screening_date_boundaries():
    client = Client()
    assert len(screening.eligible(client, 'JMLR', since=1000, until=1001)) == 1
    assert screening.eligible(client, 'JMLR', until=1000) == []
    assert screening.eligible(client, 'JMLR', since=1001) == []
    with pytest.raises(ValueError, match='earlier'):
        screening.eligible(client, 'JMLR', since=1000, until=1000)
    assert screening.utc_date('1970-01-02') == 86400000


@pytest.mark.parametrize('roles,eic,pe,allowed', [
    (('eic',), False, True, False), (('eic',), True, False, True),
    (('eic', 'pe'), False, True, True), (('eic', 'pe'), False, False, False)])
def test_role_gate(roles, eic, pe, allowed):
    client = Client()
    client.eic, client.pe = eic, pe
    if allowed:
        assert require_role(client, 'JMLR', roles) == '~Editor1'
    else:
        with pytest.raises(ValueError, match='required journal role'):
            require_role(client, 'JMLR', roles)


def test_screening_changed_during_download_does_not_export(tmp_path):
    client = Client()
    original = client.get_attachment
    def attachment(**kwargs):
        result = original(**kwargs)
        client.papers['paper'].tmdate += 1
        return result
    client.get_attachment = attachment
    with pytest.raises(ValueError, match='changed'):
        screening.download(client, 'JMLR', tmp_path / 'batch')
    assert not (tmp_path / 'batch').exists()


def test_recusal_permission_error_is_not_bypassed(tmp_path):
    client = Client()
    client.get_note = lambda id: (_ for _ in ()).throw(PermissionError('recused'))
    with pytest.raises(PermissionError):
        screening.download(client, 'JMLR', tmp_path / 'batch')
    assert not (tmp_path / 'batch').exists()
