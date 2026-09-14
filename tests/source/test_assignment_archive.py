"""Exercise the pinned native archive through the guard without API access."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import openreview
import pytest

ROOT = Path(__file__).resolve().parents[2]


def load(name):
    target = name
    spec = importlib.util.spec_from_file_location(f'helpers.{target}', ROOT / 'scripts/helpers' / f'{target}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


common = load('auth')
archive = load('archive')


def paper(id='paper', state='JMLR/Rejected', number=1):
    return openreview.api.Note(id=id, forum=id, domain='JMLR', number=number, tmdate=12,
        readers=['JMLR', 'JMLR/Production_Editors'], writers=['JMLR'],
        content={'venueid': {'value': state}, 'title': {'value': 'Fixture'}})


class Client:
    baseurl = 'http://localhost:3001'
    profile = SimpleNamespace(id='~EIC1')

    def __init__(self):
        self.papers = {'paper': paper()}
        self.edges = {}
        self.writes = []
        self.eic = True

    def get_invitation(self, **kwargs):
        return None

    def get_groups(self, *, id, member):
        assert id == 'JMLR/Editors_In_Chief' and member == '~EIC1'
        return [SimpleNamespace(id=id)] if self.eic else []

    def get_all_notes(self, **kwargs):
        return copy.deepcopy(list(self.papers.values()))

    def get_note(self, id):
        return copy.deepcopy(self.papers[id])

    def get_all_edges(self, *, invitation, domain=None, **filters):
        return [copy.deepcopy(e) for e in self.edges.values() if not e.ddate
                and e.invitation == invitation and all(getattr(e, key) == val for key, val in filters.items())]

    def add(self, invitation, id, *, head='paper', tail='~AE1', weight=1, label=None):
        edge = openreview.api.Edge(invitation=invitation, id=id, head=head, tail=tail,
                                   weight=weight, label=label, cdate=123, readers=['JMLR'],
                                   writers=['JMLR'], signatures=['JMLR'])
        self.edges[id] = edge
        return edge

    def post_edge(self, edge):
        self.writes.append(('copy', edge.head, edge.tail))
        result = copy.deepcopy(edge)
        result.id = f'copy-{len(self.edges)}'
        self.edges[result.id] = result
        return copy.deepcopy(result)

    def delete_edges(self, *, invitation, id, head, tail, soft_delete):
        assert id and soft_delete is True
        edge = self.edges[id]
        assert (edge.invitation, edge.head, edge.tail) == (invitation, head, tail)
        if invitation.endswith('/Assignment'):
            destination = invitation.rsplit('/', 1)[0] + '/Archived_Assignment'
            assert any(e.invitation == destination and e.head == head and e.tail == tail
                       for e in self.edges.values())
        self.writes.append(('delete', id))
        edge.ddate = 456


@pytest.fixture
def run(tmp_path):
    client = Client()
    journal = openreview.journal.Journal(client, 'JMLR', 'not-a-secret', 'eic@example.invalid',
        'Journal of Machine Learning Research', 'JMLR', website='https://jmlr.org',
        settings={'tracks': ['Regular']})
    journal.request_form_id = 'request'
    client.add(journal.get_ae_assignment_id(), 'ae')
    client.add(journal.get_reviewer_assignment_id(), 'reviewer', tail='~Reviewer1')
    client.add(journal.get_ae_affinity_score_id(), 'score', weight=0.8)
    return client, journal, tmp_path / 'archive.json'


def test_preview_is_readonly_private_and_lists_assignments_and_cleanup(run):
    client, journal, path = run
    result = archive.preview(client, journal, path)
    assert client.writes == [] and result['phase'] == 'preview'
    assert path.stat().st_mode & 0o777 == 0o600
    assert result['papers'] == [dict(id='paper', number=1, state='JMLR/Rejected',
        action_editors=['~AE1'], reviewer_assignments=1, cleanup_edges=1)]
    with pytest.raises(ValueError, match='already exists'): archive.preview(client, journal, path)


@pytest.mark.parametrize('state', ['JMLR', 'JMLR/Rejected', 'JMLR/Desk_Rejected',
    'JMLR/Withdrawn_Submission', 'JMLR/Retracted_Acceptance'])
def test_every_native_terminal_state_delegates_copies_then_soft_deletes(run, monkeypatch, state):
    client, journal, path = run
    client.papers['paper'] = paper(state=state)
    original_papers = copy.deepcopy(client.papers)
    calls = []
    native = openreview.journal.Journal.archive_assignments
    def delegated(actual):
        assert actual is not journal and isinstance(actual.client, archive.ReviewedClient)
        calls.append(True)
        return native(actual)
    monkeypatch.setattr(openreview.journal.Journal, 'archive_assignments', delegated)
    archive.preview(client, journal, path)
    result = archive.apply(client, journal, path, confirm=True)
    assert result['phase'] == 'complete' and calls == [True] and journal.client is client
    assert all(client.edges[id].ddate for id in ('ae', 'reviewer', 'score'))
    assert len(client.get_all_edges(invitation=journal.get_ae_assignment_id(archived=True))) == 1
    assert len(client.get_all_edges(invitation=journal.get_reviewer_assignment_id(archived=True))) == 1
    assert {id: p.to_json() for id, p in client.papers.items()} == {
        id: p.to_json() for id, p in original_papers.items()}
    with pytest.raises(ValueError, match='fresh preview'): archive.apply(client, journal, path, confirm=True)


@pytest.mark.parametrize('state', ['JMLR/Submitted', 'JMLR/Assigning_AE', 'JMLR/Assigned_AE',
    'JMLR/Under_Review', 'JMLR/Decision_Pending', 'JMLR/Accepted_With_Minor_Revision'])
def test_unfinished_papers_carry_over_and_empty_apply_is_noop(run, state):
    client, journal, path = run
    client.papers['paper'] = paper(state=state)
    assert archive.preview(client, journal, path)['papers'] == []
    assert archive.apply(client, journal, path, confirm=True)['phase'] == 'complete'
    assert client.writes == []


def test_all_native_cleanup_invitations_are_included_and_history_is_retained(run):
    client, journal, path = run
    _, cleanup = archive.invitations(journal)
    for index, inv in enumerate(cleanup):
        client.add(inv, f'cleanup-{index}')
    old = client.add(journal.get_ae_assignment_id(archived=True), 'old-history', tail='~FormerAE1')
    before = old.to_json()
    archive.preview(client, journal, path)
    archive.apply(client, journal, path, confirm=True)
    assert client.edges['old-history'].to_json() == before
    assert not any(client.get_all_edges(invitation=inv) for inv in cleanup)


def test_native_archive_preserves_prior_ae_lookup_for_new_round(run, monkeypatch):
    client, journal, path = run
    matching = load('ae_matching')
    child = openreview.api.Note(id='resubmission', content={
        'previous_JMLR_submission_url': {'value': 'https://dev.openreview.net/forum?id=paper'}})
    monkeypatch.setattr(client, 'get_edges', lambda **query: client.get_all_edges(**query), raising=False)
    monkeypatch.setattr(journal.assignment, 'compute_conflicts', lambda *_: False)
    assert matching.returning_ae(client, journal, child, {'~AE1'}) == '~AE1'
    archive.preview(client, journal, path)
    assert archive.apply(client, journal, path, confirm=True)['phase'] == 'complete'
    assert not client.get_all_edges(invitation=journal.get_ae_assignment_id(), head='paper')
    assert matching.returning_ae(client, journal, child, {'~AE1'}) == '~AE1'
    # Availability remains authoritative even when the prior assignment is archived.
    client.add(journal.get_ae_availability_id(), 'unavailable', head='JMLR/Action_Editors', label='Unavailable')
    assert matching.returning_ae(client, journal, child, {'~AE1'}) is None


def test_accepted_export_still_reads_identical_paper_and_bytes_after_archive(run, monkeypatch):
    client, journal, path = run
    production = load('production')
    client.papers['paper'] = paper(state='JMLR')
    client.papers['paper'].invitations = ['JMLR/-/Submission']
    client.papers['paper'].content['pdf'] = {'value': '/pdf/isolated-fixture.pdf'}
    original = client.papers['paper'].to_json()
    metadata = {'id': 'fixture-id', 'submitted': '1/30', 'revised': '2/30', 'accepted': '3/30',
                'public_urls': {'abstract': 'https://example.invalid/fixture'}}
    client.add('JMLR/-/Publication_Metadata', 'metadata', tail='JMLR', label=json.dumps(metadata))
    monkeypatch.setattr(client, 'get_edges', lambda **query: client.get_all_edges(**query), raising=False)
    monkeypatch.setattr(client, 'get_attachment', lambda **_: b'isolated PDF fixture bytes', raising=False)
    archive.preview(client, journal, path)
    archive.apply(client, journal, path, confirm=True)
    after_archive_writes = copy.deepcopy(client.writes)
    result = production.download(client, 'JMLR', 'paper', path.parent / 'export')
    assert (Path(result['directory']) / 'paper.pdf').read_bytes() == b'isolated PDF fixture bytes'
    assert client.papers['paper'].to_json() == original
    assert client.writes == after_archive_writes


@pytest.mark.parametrize('drift', ['paper', 'edge', 'new_terminal', 'new_score', 'history'])
def test_stale_preview_stops_before_any_writes(run, drift):
    client, journal, path = run
    archive.preview(client, journal, path)
    if drift == 'paper': client.papers['paper'].tmdate += 1
    if drift == 'edge': client.edges['ae'].weight = 2
    if drift == 'new_terminal':
        client.papers['other'] = paper('other', number=2)
        client.add(journal.get_ae_assignment_id(), 'other-ae', head='other')
    if drift == 'new_score': client.add(journal.get_ae_conflict_id(), 'new-score')
    if drift == 'history': client.add(journal.get_ae_assignment_id(archived=True), 'history')
    with pytest.raises(ValueError): archive.apply(client, journal, path, confirm=True)
    assert client.writes == [] and json.loads(path.read_text())['phase'] == 'preview'


@pytest.mark.parametrize('reason', ['confirm', 'eic', 'api', 'request', 'phase', 'corrupt'])
def test_confirmation_identity_and_record_integrity_guards(run, reason):
    client, journal, path = run
    archive.preview(client, journal, path)
    if reason == 'eic': client.eic = False
    if reason == 'api': client.baseurl = 'https://api2.openreview.net'
    if reason == 'request': journal.request_form_id = 'other'
    if reason in ('phase', 'corrupt'):
        record = json.loads(path.read_text())
        if reason == 'phase': record['phase'] = 'archiving'
        else: record['snapshot']['papers'][0]['number'] = 999
        common.save_record(path, record)
    with pytest.raises(ValueError): archive.apply(client, journal, path, confirm=reason != 'confirm')
    assert client.writes == []


def test_copy_readback_must_succeed_before_deleting_current_assignment(run, monkeypatch):
    client, journal, path = run
    archive.preview(client, journal, path)
    monkeypatch.setattr(client, 'post_edge', lambda edge: edge)
    with pytest.raises(ValueError, match='copy readback'): archive.apply(client, journal, path, confirm=True)
    assert not any(client.edges[id].ddate for id in ('ae', 'reviewer', 'score'))
    assert json.loads(path.read_text())['phase'] == 'failed'


def test_partial_failure_is_recorded_not_retried_and_duplicate_history_is_not_overwritten(run, monkeypatch):
    client, journal, path = run
    archive.preview(client, journal, path)
    def fail(**kwargs): raise TimeoutError('uncertain delete')
    monkeypatch.setattr(client, 'delete_edges', fail)
    with pytest.raises(TimeoutError): archive.apply(client, journal, path, confirm=True)
    assert json.loads(path.read_text())['phase'] == 'failed'
    before = list(client.writes)
    with pytest.raises(ValueError): archive.apply(client, journal, path, confirm=True)
    with pytest.raises(ValueError, match='already-copied'):
        archive.preview(client, journal, path.with_name('new.json'))
    assert client.writes == before


def test_new_terminal_paper_after_preflight_is_outside_frozen_native_scope(run, monkeypatch):
    client, journal, path = run
    archive.preview(client, journal, path)
    native = openreview.journal.Journal.archive_assignments
    def concurrent(actual):
        client.papers['late'] = paper('late', number=2)
        client.add(journal.get_ae_assignment_id(), 'late-ae', head='late')
        return native(actual)
    monkeypatch.setattr(openreview.journal.Journal, 'archive_assignments', concurrent)
    assert archive.apply(client, journal, path, confirm=True)['phase'] == 'complete'
    assert client.edges['late-ae'].ddate is None


def test_unreviewed_score_added_during_archive_is_not_deleted(run, monkeypatch):
    client, journal, path = run
    archive.preview(client, journal, path)
    native = openreview.journal.Journal.archive_assignments
    def concurrent(actual):
        client.add(journal.get_ae_conflict_id(), 'late-score')
        return native(actual)
    monkeypatch.setattr(openreview.journal.Journal, 'archive_assignments', concurrent)
    with pytest.raises(ValueError, match='edges remain'): archive.apply(client, journal, path, confirm=True)
    assert client.edges['late-score'].ddate is None
    assert json.loads(path.read_text())['phase'] == 'failed'


def test_cli_apply_requires_confirmation_before_authentication(monkeypatch, tmp_path):
    monkeypatch.setattr(archive, 'connect', lambda url: pytest.fail('unexpected authentication'))
    monkeypatch.setattr(sys, 'argv', ['archive', '--base-url', 'https://api2.dev.openreview.net',
        '--request-id', 'request', '--record', str(tmp_path/'record'), 'apply'])
    with pytest.raises(SystemExit) as error: archive.main()
    assert error.value.code == 2
