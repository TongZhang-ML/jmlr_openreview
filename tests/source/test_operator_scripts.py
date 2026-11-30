"""Offline checks for matching mutations and PE exports, without server credentials."""

import copy
import argparse
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import openreview
import pytest
from requests.exceptions import HTTPError


ROOT = Path(__file__).resolve().parents[2]


def module(name):
    target = name
    spec = importlib.util.spec_from_file_location(f'helpers.{target}', ROOT / 'scripts/helpers' / f'{target}.py')
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


common = module('auth')
matching = module('ae_matching')
production = module('production')


def test_eic_console_label_is_narrow_and_idempotent():
    original = "// TMLR example\nname: 'TMLR Resubmission',\nurl: previousPaper"
    expected = "// TMLR example\nname: 'JMLR Resubmission',\nurl: previousPaper"
    assert common.localize_eic_console(original) == expected
    assert common.localize_eic_console(expected) == expected


def test_eic_console_label_against_pinned_native_source():
    root = ROOT.parent / 'openreview-py/openreview/journal/webfield'
    for filename in ('editorsInChiefWebfield.js', 'editorsInChiefPaginatedWebfield.js'):
        native = (root / filename).read_text()
        localized = common.localize_eic_console(native)
        assert "name: 'JMLR Resubmission'" in localized
        assert "name: 'TMLR Resubmission'" not in localized
        assert localized.replace("name: 'JMLR Resubmission'", "name: 'TMLR Resubmission'") == native


def note(note_id='paper', **content):
    return openreview.api.Note(id=note_id, number=1, domain='JMLR', tmdate=1,
        invitations=['JMLR/-/Submission'], content={k: {'value': v} for k, v in content.items()})


class Client:
    baseurl = 'http://localhost:3001'
    headers = {'Authorization': 'not-a-real-token'}

    def __init__(self):
        self.paper = note(venueid='JMLR/Submitted', track='Regular', title='../../unsafe',
                          pdf='/pdf/file.pdf', authors=['Author'], authorids=['~Author1'])
        self.configs = []
        self.proposed = []
        self.assignments = []
        self.paper_members = []
        self.roster = ['~AE1', '~AE2']
        self.metadata = [SimpleNamespace(label=json.dumps({
            'id': '26-00001', 'submitted': '1/26', 'revised': '2/26',
            'accepted': '3/26', 'public_urls': {'abstract': 'https://jmlr.org/papers/a.html'},
        }))]
        self.writes = []
        self.scores = []
        self.extra_papers = []
        self.extra_members = {}
        self.availability = {}
        self.conflicts = set()
        self.quotas = [openreview.api.Edge(head='JMLR/Action_Editors', tail=ae, weight=12,
                      invitation='JMLR/-/Local_Custom_Max_Papers') for ae in self.roster]
        self.session = SimpleNamespace(post=self.start_match)

    def get_note(self, note_id):
        if note_id == self.paper.id:
            return copy.deepcopy(self.paper)
        for paper in self.extra_papers:
            if paper.id == note_id:
                return copy.deepcopy(paper)
        return copy.deepcopy(next(config for config in self.configs if config.id == note_id))

    def get_all_notes(self, invitation, content=None, **kwargs):
        if invitation.endswith('Assignment_Configuration'):
            return copy.deepcopy(self.configs)
        papers = [self.paper, *self.extra_papers]
        return [copy.deepcopy(p) for p in papers if all(
            matching.value(p, key) == expected for key, expected in (content or {}).items())]

    def get_notes(self, invitation, content=None):
        return [copy.deepcopy(c) for c in self.configs if all(
            matching.value(c, key) == expected for key, expected in (content or {}).items())]

    def get_group(self, group_id):
        for paper in self.extra_papers:
            if f'/Paper{paper.number}/' in group_id:
                return SimpleNamespace(members=self.extra_members.get(paper.id, []))
        return SimpleNamespace(members=self.paper_members if '/Paper' in group_id else self.roster)

    def get_edges(self, invitation, **kwargs):
        if invitation.endswith('Availability'):
            label = self.availability.get(kwargs.get('tail'))
            return [SimpleNamespace(label=label)] if label else []
        if invitation.endswith('Local_Custom_Max_Papers'):
            return [e for e in self.quotas if e.tail == kwargs.get('tail')]
        if invitation.endswith('Publication_Metadata'):
            return self.metadata
        if invitation.endswith('Affinity_Score'):
            return [SimpleNamespace(weight=1)]
        if invitation.endswith('Track_Score'):
            paper = next(p for p in [self.paper, *self.extra_papers] if p.id == kwargs['head'])
            return [SimpleNamespace(tail=ae, weight=1) for ae in self.roster
                    if matching.value(paper, 'track') == 'Regular']
        if invitation.endswith('Resubmission_Score'):
            return [edge for edge in self.scores if edge.tail == kwargs.get('tail')]
        if invitation.endswith('Archived_Assignment'):
            return []
        if kwargs.get('head') == 'previous':
            return [SimpleNamespace(tail='~AE1')]
        return [e for e in self.assignments if all(
            getattr(e, key) == val for key, val in kwargs.items())]

    def get_all_edges(self, **kwargs):
        if kwargs['invitation'].endswith('/Track'):
            return []
        return list(self.proposed)

    def post_note_edit(self, *, invitation, note, **kwargs):
        self.writes.append(('note', invitation))
        if note.id == self.paper.id:
            self.paper.content.update(note.content)
        elif any(p.id == note.id for p in self.extra_papers):
            next(p for p in self.extra_papers if p.id == note.id).content.update(note.content)
        else:
            next(c for c in self.configs if c.id == note.id).content.update(note.content)

    def post_edge(self, edge):
        self.writes.append(('edge', edge.invitation))
        if edge.invitation.endswith('Resubmission_Score'):
            self.scores.append(edge)
        elif edge.invitation.endswith('Local_Custom_Max_Papers'):
            self.quotas = [e for e in self.quotas if e.tail != edge.tail] + [edge]
        else:
            self.assignments.append(edge)
            paper = next(p for p in [self.paper, *self.extra_papers] if p.id == edge.head)
            members = self.paper_members if paper is self.paper else self.extra_members.setdefault(paper.id, [])
            members.append(edge.tail)
            paper.content['assigned_action_editor'] = {'value': edge.tail}
            if matching.value(paper, 'venueid') == 'JMLR/Assigning_AE':
                paper.content['venueid'] = {'value': 'JMLR/Assigned_AE'}
        return edge

    def start_match(self, url, **kwargs):
        assert url == self.baseurl + '/match'
        assert kwargs['json'] == {'configNoteId': 'config'}
        self.writes.append(('matcher', url))
        return SimpleNamespace(raise_for_status=lambda: None)

    def get_attachment(self, field_name, id):
        assert id == self.paper.id
        return b'attachment bytes'


class Journal:
    venue_id = 'JMLR'
    short_name = 'JMLR'
    request_form_id = 'request'
    submitted_venue_id = 'JMLR/Submitted'
    assigning_AE_venue_id = 'JMLR/Assigning_AE'
    assigned_AE_venue_id = 'JMLR/Assigned_AE'
    settings = {'skip_ac_recommendation': True}

    def __init__(self, client):
        self.client = client
        self.assignment = SimpleNamespace(compute_conflicts=lambda paper, ae:
                                         (paper.id, ae) in client.conflicts)

    def get_ae_max_active_submissions(self):
        return self.settings.get('ae_max_active_submissions', 2)

    def is_active_submission(self, paper):
        return matching.value(paper, 'venueid') in ('JMLR/Under_Review', self.submitted_venue_id,
                                                  self.assigning_AE_venue_id)

    def get_ae_decision_id(self, number):
        return f'JMLR/Paper{number}/-/Decision'

    def get_submission_visibility(self):
        return 'assigned_action_editor'

    def get_tracks(self):
        return ['Regular', 'OSS', 'Award']

    def get_action_editors_id(self, number=None):
        return f'JMLR/Paper{number}/Action_Editors' if number else 'JMLR/Action_Editors'

    def get_ae_assignment_id(self, proposed=False, archived=False):
        return 'JMLR/Action_Editors/-/' + (
            'Proposed_Assignment' if proposed else 'Archived_Assignment' if archived else 'Assignment')

    def get_previous_submission_id(self, paper):
        return matching.value(paper, 'previous_id')

    def share_previous_submission_with_action_editors(self, paper):
        pass  # The native server callback owns sharing; the script never calls it.

    def __getattr__(self, name):
        suffix = {'get_author_submission_id': 'Submission', 'get_meta_invitation_id': 'Edit',
                  'get_ae_assignment_configuration_id': 'Assignment_Configuration',
                  'get_ae_track_score_id': 'Track_Score', 'get_ae_affinity_score_id': 'Affinity_Score',
                  'get_ae_track_id': 'Track',
                  'get_ae_availability_id': 'Assignment_Availability',
                  'get_ae_local_custom_max_papers_id': 'Local_Custom_Max_Papers',
                  'get_ae_resubmission_score_id': 'Resubmission_Score'}
        if name == 'get_editors_in_chief_id':
            return lambda: 'JMLR/Editors_In_Chief'
        if name in suffix:
            return lambda: 'JMLR/-/' + suffix[name]
        raise AttributeError(name)

    def setup_ae_matching(self, label):
        self.client.writes.append(('native', 'setup_ae_matching'))
        config = note('config', title=f'matching-{label}', status='Initialized',
                      scores_specification={self.get_ae_track_score_id(): {'weight': 10, 'default': 0}})
        config.invitations = [self.get_ae_assignment_configuration_id()]
        self.client.configs.append(config)


@pytest.fixture
def run(tmp_path):
    client = Client()
    return client, Journal(client), tmp_path / 'run.json'


def test_preview_has_no_remote_or_local_writes(run):
    client, journal, path = run
    result = matching.prepare(client, journal, path, 'weekly')
    assert result['paper_ids'] == ['paper']
    assert client.writes == [] and not path.exists()


def test_prepare_expected_papers_guard_prevents_writes(run):
    client, journal, path = run
    with pytest.raises(ValueError, match='expected paper IDs'):
        matching.prepare(client, journal, path, 'weekly', confirm=True,
                         expected_paper_ids={'unrelated'})
    assert client.writes == []
    assert not path.exists()


def test_cli_expected_queue_guard_prevents_writes(run, monkeypatch):
    client, journal, path = run
    client.profile = SimpleNamespace(id='~Chief1')
    client.get_groups = lambda **kwargs: [SimpleNamespace(id='JMLR/Editors_In_Chief')]
    monkeypatch.setattr(matching, 'connect', lambda url: client)
    monkeypatch.setattr(openreview.journal.JournalRequest, 'get_journal', lambda c, id: journal)
    monkeypatch.setattr('sys.argv', ['ae_matching', '--base-url', client.baseurl,
        '--request-id', 'request', '--record', str(path), 'prepare', '--label', 'guard',
        '--expected-paper-id', 'paper', '--expected-paper-id', 'unexpected', '--confirm'])
    with pytest.raises(ValueError, match='expected paper IDs'):
        matching.main()
    assert client.writes == [] and not path.exists()


def test_prepare_without_recommendations_uses_native_matching_and_scores(run):
    client, journal, path = run
    client.paper.content['previous_id'] = {'value': 'previous'}
    client.availability['~AE1'] = 'Unavailable'
    result = matching.prepare(client, journal, path, 'weekly', confirm=True)
    assert result['phase'] == 'prepared' and result['config_id'] == 'config'
    assert matching.value(client.paper, 'venueid') == journal.assigning_AE_venue_id
    assert len(client.scores) == 1 and client.scores[0].tail == '~AE1'
    assert ('native', 'setup_ae_matching') in client.writes
    assert not any('Recommendation' in invitation or 'Track_Score' in invitation
                   for _, invitation in client.writes)
    assert path.stat().st_mode & 0o777 == 0o600
    with pytest.raises(ValueError, match='already exists'):
        matching.prepare(client, journal, path, 'again', confirm=True)


def test_empty_same_track_roster_still_allows_cross_track_matching(run):
    client, journal, path = run
    client.paper.content['track'] = {'value': 'OSS'}
    result = matching.prepare(client, journal, path, 'software', confirm=True)
    assert result['phase'] == 'prepared'


@pytest.mark.parametrize('kind', ['missing', 'wrong_weight', 'unexpected_member'])
def test_jmlr_stale_track_score_guard_stops_before_preparation_writes(run, monkeypatch, kind):
    client, journal, path = run
    original = client.get_edges
    if kind == 'unexpected_member':
        monkeypatch.setattr(client, 'get_all_edges', lambda **kwargs: [
            SimpleNamespace(tail='~AE1', label='OSS', ddate=None)])
    def edges(invitation, **kwargs):
        result = original(invitation, **kwargs)
        if invitation.endswith('Track_Score'):
            if kind == 'missing':
                return result[:1]
            if kind == 'wrong_weight':
                result[0].weight = 0
        return result
    monkeypatch.setattr(client, 'get_edges', edges)
    with pytest.raises(ValueError, match='Track scores are stale or incomplete'):
        matching.prepare(client, journal, path, 'stale', confirm=True)
    assert client.writes == [] and not path.exists()


def test_jmlr_track_change_requires_matching_score_refresh_before_preview(run, monkeypatch):
    client, journal, path = run
    original = client.get_edges
    monkeypatch.setattr(client, 'get_all_edges', lambda **kwargs: [
        SimpleNamespace(tail='~AE1', label='OSS', ddate=None)])
    with pytest.raises(ValueError, match='Track scores are stale or incomplete'):
        matching.prepare(client, journal, path, 'changed-track')
    monkeypatch.setattr(client, 'get_edges', lambda invitation, **kwargs: [
        e for e in original(invitation, **kwargs)
        if not invitation.endswith('Track_Score') or e.tail != '~AE1'])
    assert matching.prepare(client, journal, path, 'refreshed-track')['phase'] == 'preview'
    assert client.writes == [] and not path.exists()


def test_native_track_generation_and_refresh_compose_with_jmlr_guard(run, monkeypatch):
    from openreview.journal.assignment import Assignment
    client, journal, path = run
    tracks, scores = {}, []
    journal.should_show_conflict_details = lambda: False
    journal.get_action_editors = lambda: list(client.roster)
    journal.get_authors = lambda **_: []
    journal.get_authors_id = lambda **_: 'JMLR/Paper1/Authors'
    native = Assignment(journal)
    # Expertise/conflict services are isolated; only native Track generation is claimed.
    monkeypatch.setattr(native, 'compute_affinity_scores', lambda *_, **__: [])
    monkeypatch.setattr(openreview.tools, 'get_profiles', lambda *_, **__: [])
    monkeypatch.setattr(client, 'get_grouped_edges', lambda **_: [
        {'id': {'tail': ae}, 'values': [{'label': track}]} for ae, track in tracks.items()], raising=False)
    def remove_scores(*, invitation, head):
        scores[:] = [e for e in scores if (e.invitation, e.head) != (invitation, head)]
    def post_scores(actual, edges):
        assert actual is client
        scores.extend(copy.deepcopy(edges))
    monkeypatch.setattr(client, 'delete_edges', remove_scores, raising=False)
    monkeypatch.setattr(openreview.tools, 'post_bulk_edges', post_scores)
    original_get = client.get_edges
    monkeypatch.setattr(client, 'get_edges', lambda invitation, **kw: [
        e for e in scores if e.invitation == invitation and all(getattr(e, k) == v for k, v in kw.items())]
        if invitation.endswith('Track_Score') else original_get(invitation, **kw))
    monkeypatch.setattr(client, 'get_all_edges', lambda **_: [
        SimpleNamespace(tail=ae, label=track, ddate=None) for ae, track in tracks.items()])
    native.setup_ae_assignment(client.paper)
    assert {e.tail for e in scores} == {'~AE1', '~AE2'}
    assert all(e.weight == 1 and e.head == client.paper.id for e in scores)
    assert matching.prepare(client, journal, path, 'native-initial')['phase'] == 'preview'
    tracks['~AE1'] = 'OSS'
    with pytest.raises(ValueError, match='Track scores are stale'):
        matching.prepare(client, journal, path, 'stale-native')
    native.setup_ae_assignment(client.paper)
    assert [e.tail for e in scores] == ['~AE2']
    assert matching.prepare(client, journal, path, 'native-refreshed')['phase'] == 'preview'
    assert not path.exists()


def test_cross_track_proposal_can_be_inspected_and_deployed_in_isolated_fixture(run):
    client, journal, path = run
    client.paper.content['track'] = {'value': 'OSS'}
    client, journal, path = completed(run)
    matching.operate(client, journal, path, 'inspect')
    result = matching.operate(client, journal, path, 'deploy', confirm=True)
    assert result['phase'] == 'deployed'
    assert client.assignments[0].tail == '~AE1'
    assert matching.value(client.paper, 'assigned_action_editor') == '~AE1'


@pytest.mark.parametrize('skip', [False, True])
@pytest.mark.parametrize('count', [0, 1, 2, 3])
def test_matching_preparation_never_waits_for_author_recommendations(run, skip, count):
    client, journal, path = run
    journal.settings = {'skip_ac_recommendation': skip}
    original_get_edges = client.get_edges
    recommendations = [SimpleNamespace(tail=f'~Suggested{i}', head=client.paper.id)
                       for i in range(count)]
    def get_edges(invitation, **kwargs):
        if invitation.endswith('/Recommendation'):
            return recommendations
        return original_get_edges(invitation, **kwargs)
    client.get_edges = get_edges
    result = matching.prepare(client, journal, path, 'optional', confirm=True)
    assert result['phase'] == 'prepared'
    assert matching.value(client.paper, 'venueid') == journal.assigning_AE_venue_id
    assert len(recommendations) == count
    assert not any('Recommendation' in invitation for _, invitation in client.writes)


def test_preparation_failure_preserves_affected_papers_and_blocks_execution(run):
    client, journal, path = run
    journal.setup_ae_matching = lambda _: (_ for _ in ()).throw(RuntimeError('failure'))
    with pytest.raises(RuntimeError):
        matching.prepare(client, journal, path, 'weekly', confirm=True)
    record = json.loads(path.read_text())
    assert record['phase'] == 'failed' and record['paper_ids'] == ['paper']
    with pytest.raises(ValueError, match='did not complete'):
        matching.operate(client, journal, path, 'run', confirm=True)


def completed(run):
    client, journal, path = run
    matching.prepare(client, journal, path, 'weekly', confirm=True)
    matching.operate(client, journal, path, 'run', confirm=True)
    client.configs[0].content['status'] = {'value': 'Complete'}
    client.proposed = [openreview.api.Edge(head='paper', tail='~AE1', invitation='proposal')]
    return client, journal, path


def test_inspection_and_confirmation_are_required_before_native_deployment(run):
    client, journal, path = completed(run)
    with pytest.raises(ValueError, match='--confirm'):
        matching.operate(client, journal, path, 'deploy')
    with pytest.raises(ValueError, match='Inspect'):
        matching.operate(client, journal, path, 'deploy', confirm=True)
    matching.operate(client, journal, path, 'inspect')
    assert client.assignments == []
    result = matching.operate(client, journal, path, 'deploy', confirm=True)
    assert result['phase'] == 'deployed'
    assert len(client.assignments) == 1
    assert client.assignments[0].signatures == ['JMLR/Editors_In_Chief']
    assert matching.value(client.configs[0], 'status') == 'Deployed'


def test_changed_or_incomplete_proposal_cannot_deploy(run):
    client, journal, path = completed(run)
    matching.operate(client, journal, path, 'inspect')
    client.proposed[0].tail = '~AE2'
    with pytest.raises(ValueError, match='Inspect'):
        matching.operate(client, journal, path, 'deploy', confirm=True)
    client.proposed = []
    with pytest.raises(ValueError, match='exactly one'):
        matching.operate(client, journal, path, 'deploy', confirm=True)
    assert client.assignments == []


def test_foreign_record_and_incomplete_match_are_rejected(run):
    client, journal, path = run
    matching.prepare(client, journal, path, 'weekly', confirm=True)
    with pytest.raises(ValueError, match='Complete'):
        matching.operate(client, journal, path, 'deploy', confirm=True)
    client.baseurl = 'https://another.example'
    with pytest.raises(ValueError, match='another API'):
        matching.operate(client, journal, path, 'run', confirm=True)


def test_partial_deployment_stays_inspectable_and_does_not_report_success(run):
    client, journal, path = completed(run)
    matching.operate(client, journal, path, 'inspect')
    client.post_edge = lambda _edge: (_ for _ in ()).throw(RuntimeError('write uncertain'))
    with pytest.raises(RuntimeError):
        matching.operate(client, journal, path, 'deploy', confirm=True)
    assert json.loads(path.read_text())['phase'] == 'deploying'
    report = matching.operate(client, journal, path, 'inspect')
    assert report['phase'] == 'deploying' and not report['deployable']
    with pytest.raises(ValueError, match='undeployed'):
        matching.operate(client, journal, path, 'deploy', confirm=True)


def test_persisted_edge_without_assignment_callback_is_not_deployment_success(run, monkeypatch):
    client, journal, path = completed(run)
    matching.operate(client, journal, path, 'inspect')
    client.post_edge = lambda edge: client.assignments.append(edge)
    ticks = iter([0, 61])
    monkeypatch.setattr(matching.time, 'monotonic', lambda: next(ticks))
    with pytest.raises(ValueError, match='callback did not settle'):
        matching.operate(client, journal, path, 'deploy', confirm=True)
    assert matching.value(client.configs[0], 'status') == 'Complete'
    assert json.loads(path.read_text())['phase'] == 'deploying'


def test_unmerged_journal_is_rejected_before_mutation():
    with pytest.raises(ValueError, match='Install Journal'):
        matching.require_native(SimpleNamespace())


def returning(run):
    client, journal, path = run
    client.paper.content['previous_id'] = {'value': 'previous'}
    return client, journal, path


def test_returning_only_batch_bypasses_load_and_needs_no_scores_or_matcher(run, monkeypatch):
    client, journal, path = returning(run)
    original = client.get_edges
    def edges(invitation, **kwargs):
        assert not invitation.endswith(('Affinity_Score', 'Track_Score', 'Local_Custom_Max_Papers'))
        return original(invitation, **kwargs)
    monkeypatch.setattr(client, 'get_edges', edges)
    preview = matching.prepare(client, journal, path, 'returning')
    assert preview['returning_assignments'] == [('paper', '~AE1')]
    assert preview['matcher_paper_ids'] == []
    assert not client.writes and not path.exists()
    prepared = matching.prepare(client, journal, path, 'returning', confirm=True)
    assert prepared['phase'] == 'prepared' and 'config_id' not in prepared
    assert matching.value(client.paper, 'venueid') == journal.submitted_venue_id
    with pytest.raises(ValueError, match='Complete'):
        matching.operate(client, journal, path, 'deploy', confirm=True)
    matching.operate(client, journal, path, 'run', confirm=True)
    with pytest.raises(ValueError, match='Inspect'):
        matching.operate(client, journal, path, 'deploy', confirm=True)
    report = matching.operate(client, journal, path, 'inspect')
    assert report['deployable'] and report['config_id'] is None
    assert client.assignments == [] and client.configs == []
    assert matching.operate(client, journal, path, 'deploy', confirm=True)['phase'] == 'deployed'
    assert [(e.head, e.tail) for e in client.assignments] == [('paper', '~AE1')]
    assert matching.value(client.paper, 'venueid') == journal.assigned_AE_venue_id
    assert not any(kind in ('native', 'matcher') for kind, _ in client.writes)


@pytest.mark.parametrize('reason', ['unavailable', 'conflict', 'left_roster', 'no_prior'])
def test_ineligible_previous_ae_falls_back_to_normal_matching(run, monkeypatch, reason):
    client, journal, path = returning(run)
    if reason == 'unavailable':
        client.availability['~AE1'] = 'Unavailable'
    elif reason == 'conflict':
        client.conflicts.add(('paper', '~AE1'))
    elif reason == 'left_roster':
        client.roster.remove('~AE1')
    else:
        client.paper.content.pop('previous_id')
    result = matching.prepare(client, journal, path, 'fallback', confirm=True)
    assert result['returning_assignments'] == []
    assert result['matcher_paper_ids'] == ['paper'] and result['config_id'] == 'config'


@pytest.mark.parametrize('change', ['unavailable', 'conflict', 'left_roster', 'previous_link'])
def test_returning_eligibility_rechecked_before_deployment(run, change):
    client, journal, path = returning(run)
    matching.prepare(client, journal, path, 'returning', confirm=True)
    matching.operate(client, journal, path, 'run', confirm=True)
    matching.operate(client, journal, path, 'inspect')
    if change == 'unavailable':
        client.availability['~AE1'] = 'Unavailable'
    elif change == 'conflict':
        client.conflicts.add(('paper', '~AE1'))
    elif change == 'left_roster':
        client.roster.remove('~AE1')
    else:
        client.paper.content['previous_id'] = {'value': 'changed'}
    report = matching.operate(client, journal, path, 'inspect')
    assert not report['deployable']
    with pytest.raises(ValueError, match='changed|deployable'):
        matching.operate(client, journal, path, 'deploy', confirm=True)
    assert client.assignments == []


def test_archived_previous_ae_is_used_and_ambiguous_history_fails_closed(run, monkeypatch):
    client, journal, path = returning(run)
    original = client.get_edges
    ambiguous = False
    def edges(invitation, **kwargs):
        if kwargs.get('head') == 'previous':
            if invitation.endswith('Archived_Assignment'):
                return [SimpleNamespace(tail='~AE1')]
            return [SimpleNamespace(tail='~AE2')] if ambiguous else []
        return original(invitation, **kwargs)
    monkeypatch.setattr(client, 'get_edges', edges)
    assert matching.prepare(client, journal, path, 'returning')['returning_assignments'] == [('paper', '~AE1')]
    ambiguous = True
    with pytest.raises(ValueError, match='Ambiguous previous AE'):
        matching.prepare(client, journal, path, 'returning', confirm=True)
    assert not client.writes and not path.exists()


@pytest.mark.parametrize('active,quota,expected', [(False, 3, 2), (True, 3, 0), (False, 0, 0)])
def test_mixed_batch_keeps_returning_out_of_solver_and_reduces_normal_capacity(run, active, quota, expected):
    client, journal, path = returning(run)
    ordinary = note('new', venueid=journal.submitted_venue_id, track='Regular')
    ordinary.number = 2
    client.extra_papers.append(ordinary)
    if active:
        old = note('old', venueid='JMLR/Under_Review', track='Regular')
        old.number = 3
        old.details = {'directReplies': []}
        client.extra_papers.append(old)
        client.extra_members['old'] = ['~AE1']
        client.assignments.append(openreview.api.Edge(head='old', tail='~AE1', invitation='assignment'))
    client.quotas[0].weight = quota
    result = matching.prepare(client, journal, path, 'mixed', confirm=True)
    assert result['matcher_paper_ids'] == ['new']
    assert matching.value(client.paper, 'venueid') == journal.submitted_venue_id
    assert matching.value(ordinary, 'venueid') == journal.assigning_AE_venue_id
    assert next(e.weight for e in client.quotas if e.tail == '~AE1') == expected
    assert next(e.weight for e in client.quotas if e.tail == '~AE2') == 12
    matching.operate(client, journal, path, 'run', confirm=True)
    client.configs[0].content['status'] = {'value': 'Complete'}
    client.proposed = [openreview.api.Edge(head='new', tail='~AE2', invitation='proposal')]
    inspected = matching.operate(client, journal, path, 'inspect')
    assert inspected['deployable']
    assert inspected['assignments'] == [('new', '~AE2'), ('paper', '~AE1')]
    assert matching.operate(client, journal, path, 'deploy', confirm=True)['phase'] == 'deployed'
    assert {e.head for e in client.assignments} >= {'new', 'paper'}


def test_returning_partial_write_is_not_retried(run):
    client, journal, path = returning(run)
    matching.prepare(client, journal, path, 'returning', confirm=True)
    matching.operate(client, journal, path, 'run', confirm=True)
    matching.operate(client, journal, path, 'inspect')
    client.post_edge = lambda _: (_ for _ in ()).throw(RuntimeError('uncertain'))
    with pytest.raises(RuntimeError, match='uncertain'):
        matching.operate(client, journal, path, 'deploy', confirm=True)
    assert json.loads(path.read_text())['phase'] == 'deploying'
    assert not matching.operate(client, journal, path, 'inspect')['deployable']
    with pytest.raises(ValueError, match='undeployed'):
        matching.operate(client, journal, path, 'deploy', confirm=True)


def test_returning_at_full_total_quota_and_active_gate_is_reserved(run):
    client, journal, path = returning(run)
    client.quotas[0].weight = 0
    for index in range(12):
        old = note(f'old{index}', venueid='JMLR/Under_Review' if index < 2 else 'JMLR/Rejected')
        old.number = index + 2
        old.details = {'directReplies': []}
        client.extra_papers.append(old)
        client.extra_members[old.id] = ['~AE1']
        client.assignments.append(openreview.api.Edge(head=old.id, tail='~AE1', invitation='assignment'))
    prepared = matching.prepare(client, journal, path, 'full', confirm=True)
    assert prepared['returning_assignments'] == [('paper', '~AE1')]
    matching.operate(client, journal, path, 'run', confirm=True)
    assert matching.operate(client, journal, path, 'inspect')['deployable']
    matching.operate(client, journal, path, 'deploy', confirm=True)
    assert len(client.assignments) == 13


@pytest.mark.parametrize('active_count,expected', [(2, 11), (3, 0), (4, 0)])
def test_reserved_work_uses_configured_four_active_gate(run, active_count, expected):
    client, journal, _ = run
    journal.settings = {**journal.settings, 'ae_max_active_submissions': 4}
    for index in range(active_count):
        old = note(f'old{index}', venueid='JMLR/Under_Review')
        old.number = index + 2
        old.details = {'directReplies': []}
        client.extra_papers.append(old)
        client.assignments.append(openreview.api.Edge(head=old.id, tail='~AE1', invitation='assignment'))
    matching.reserve_capacity(client, journal, [('paper', '~AE1')])
    assert next(e.weight for e in client.quotas if e.tail == '~AE1') == expected


@pytest.mark.parametrize('action', ['run', 'inspect', 'deploy'])
def test_native_pool_drift_blocks_execution_and_deployment(run, action):
    client, journal, path = run
    matching.prepare(client, journal, path, 'weekly', confirm=True)
    if action != 'run':
        matching.operate(client, journal, path, 'run', confirm=True)
        client.configs[0].content['status'] = {'value': 'Complete'}
        client.proposed = [openreview.api.Edge(head='paper', tail='~AE1', invitation='proposal')]
        matching.operate(client, journal, path, 'inspect')
    extra = note('unexpected', venueid=journal.assigning_AE_venue_id)
    extra.number = 2
    client.extra_papers.append(extra)
    if action == 'inspect':
        report = matching.operate(client, journal, path, action)
        assert not report['deployable'] and 'pool changed' in report['reason']
    else:
        with pytest.raises(ValueError, match='pool changed'):
            matching.operate(client, journal, path, action, confirm=True)
    assert not client.assignments
    if action == 'run':
        assert not any(kind == 'matcher' for kind, _ in client.writes)


def test_failed_matcher_response_keeps_existing_configuration_inspectable(run, monkeypatch):
    client, journal, path = run
    matching.prepare(client, journal, path, 'weekly', confirm=True)

    def fail_after_queueing(*args, **kwargs):
        response = client.start_match(*args, **kwargs)
        client.configs[0].content['status'] = {'value': 'Queued'}

        def raise_for_status():
            raise HTTPError('500 Server Error')

        response.raise_for_status = raise_for_status
        return response

    monkeypatch.setattr(client.session, 'post', fail_after_queueing)
    with pytest.raises(RuntimeError, match='configuration config.*Run inspect') as exc:
        matching.operate(client, journal, path, 'run', confirm=True)
    assert isinstance(exc.value.__cause__, HTTPError)

    report = matching.operate(client, journal, path, 'inspect')
    assert report['status'] == 'Queued'
    assert report['phase'] == 'running'
    assert not report['deployable']
    with pytest.raises(ValueError, match='prepared, Initialized'):
        matching.operate(client, journal, path, 'run', confirm=True)
    assert sum(kind == 'matcher' for kind, _ in client.writes) == 1

    client.configs[0].content['error_message'] = {'value': 'Matcher worker failed'}
    assert matching.operate(client, journal, path, 'inspect')['error_message'] == 'Matcher worker failed'


def test_legacy_ordinary_record_still_inspects_and_deploys(run):
    client, journal, path = completed(run)
    record = json.loads(path.read_text())
    for key in ('batch_version', 'returning_assignments', 'matcher_paper_ids', 'previous_ids'):
        record.pop(key)
    common.save_record(path, record)
    assert matching.operate(client, journal, path, 'inspect')['deployable']
    assert matching.operate(client, journal, path, 'deploy', confirm=True)['phase'] == 'deployed'


def test_returning_callback_must_advance_paper_state(run, monkeypatch):
    client, journal, path = returning(run)
    matching.prepare(client, journal, path, 'returning', confirm=True)
    matching.operate(client, journal, path, 'run', confirm=True)
    matching.operate(client, journal, path, 'inspect')
    original = client.post_edge
    def incomplete_callback(edge):
        original(edge)
        client.paper.content['venueid'] = {'value': journal.assigning_AE_venue_id}
    monkeypatch.setattr(client, 'post_edge', incomplete_callback)
    ticks = iter([0, 61])
    monkeypatch.setattr(matching.time, 'monotonic', lambda: next(ticks))
    with pytest.raises(ValueError, match='callback did not settle'):
        matching.operate(client, journal, path, 'deploy', confirm=True)
    assert json.loads(path.read_text())['phase'] == 'deploying'


def test_production_download_uses_safe_names_and_never_writes_to_openreview(tmp_path):
    client = Client()
    client.paper.content['venueid'] = {'value': 'JMLR'}
    client.paper.content['supplementary_material'] = {'value': '/attachment/a.zip'}
    result = production.download(client, 'JMLR', 'paper', tmp_path)
    folder = Path(result['directory'])
    assert folder.name == 'paper-1'
    assert sorted(path.name for path in folder.iterdir()) == ['paper.pdf', 'publication.json', 'supplement.zip']
    payload = json.loads((folder / 'publication.json').read_text())
    assert payload['id'] == '26-00001' and payload['title'] == '../../unsafe'
    assert client.writes == []
    with pytest.raises(ValueError, match='already exists'):
        production.download(client, 'JMLR', 'paper', tmp_path)


def test_production_rejects_retracted_papers_and_missing_metadata(tmp_path):
    client = Client()
    with pytest.raises(ValueError, match='currently accepted'):
        production.download(client, 'JMLR', 'paper', tmp_path)
    client.paper.content['venueid'] = {'value': 'JMLR'}
    client.metadata = []
    with pytest.raises(ValueError, match='metadata'):
        production.download(client, 'JMLR', 'paper', tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_production_detects_revision_during_download(tmp_path):
    client = Client()
    client.paper.content['venueid'] = {'value': 'JMLR'}
    def attachment(**_kwargs):
        client.paper.tmdate += 1
        return b'bytes'
    client.get_attachment = attachment
    with pytest.raises(ValueError, match='changed during download'):
        production.download(client, 'JMLR', 'paper', tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_supplement_without_filename_extension_is_identified_from_bytes(tmp_path):
    client = Client()
    client.paper.content['venueid'] = {'value': 'JMLR'}
    client.paper.content['supplementary_material'] = {'value': '/attachment/opaque-id'}
    client.get_attachment = lambda **kwargs: b'%PDF-1.7' if kwargs['field_name'] != 'pdf' else b'pdf'
    result = production.download(client, 'JMLR', 'paper', tmp_path)
    assert 'supplement.pdf' in result['files']


def test_production_dates_use_final_acceptance_with_inclusive_start_exclusive_end():
    start = production.utc_date('2026-10-01')
    end = production.utc_date('2026-11-01')
    papers = [note(str(index), venueid='JMLR') for index in range(4)]
    for index, (paper, timestamp) in enumerate(zip(papers, [start - 1, start, end - 1, end])):
        paper.number = index + 1
        paper.pdate = timestamp
        paper.tmdate = end + 100  # Later revisions must not change batch selection.
    def get_all_notes(**kwargs):
        assert kwargs == {'invitation': 'JMLR/-/Submission', 'content': {'venueid': 'JMLR'}, 'domain': 'JMLR'}
        return papers
    client = SimpleNamespace(get_all_notes=get_all_notes)
    assert production.accepted_papers(client, 'JMLR', since=start, until=end) == papers[1:3]
    assert production.accepted_papers(client, 'JMLR', since=end) == papers[3:]
    assert production.accepted_papers(client, 'JMLR', until=start) == papers[:1]
    assert production.acceptance_time(papers[1]) == '2026-10-01T00:00:00+00:00'


def test_filtered_production_list_reports_missing_acceptance_dates():
    paper = note(venueid='JMLR')
    client = SimpleNamespace(get_all_notes=lambda **kwargs: [paper])
    assert production.accepted_papers(client, 'JMLR') == [paper]
    assert production.acceptance_time(paper) is None
    with pytest.raises(ValueError, match='no final acceptance timestamp'):
        production.accepted_papers(client, 'JMLR', since=production.utc_date('2026-10-01'))


def test_production_date_validation():
    for text in ('2026-02-30', 'yesterday', '20261001', '2026-10-01T00:00:00'):
        with pytest.raises(argparse.ArgumentTypeError):
            production.utc_date(text)
    with pytest.raises(ValueError, match='earlier'):
        production.accepted_papers(Client(), 'JMLR', since=1, until=1)
