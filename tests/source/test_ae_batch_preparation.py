"""Offline qualification for the public EIC-to-native preparation boundary."""

import copy
import json
from pathlib import Path
from types import SimpleNamespace

import openreview
import pytest


SITE = Path(__file__).resolve().parents[2] / 'site_config'
SOURCE = SITE / 'python_scripts/invitations/venue/ae_batch/preparation.py'
namespace = {'openreview': openreview}
exec(compile(SOURCE.read_text(), str(SOURCE), 'exec'), namespace)
REGISTRY = SITE / 'python_scripts/invitations/venue/tracks/registry.py'
exec(compile(REGISTRY.read_text(), str(REGISTRY), 'exec'), namespace)
PREPARE = 'JMLR/-/Prepare_Action_Editor_Batch'
TRACK = namespace['AE_TRACK_SCORE']
AE = 'JMLR/Action_Editors'


def note(note_id, number=1, **values):
    return openreview.api.Note(id=note_id, number=number, tmdate=1,
                               content={key: {'value': value} for key, value in values.items()})


def edge(tail='~AE_One1', *, invitation=TRACK, head='paper', **values):
    defaults = dict(readers=['JMLR', 'JMLR/Editors_In_Chief'], writers=['JMLR'],
                    signatures=['JMLR'], nonreaders=[])
    defaults.update(values)
    return openreview.api.Edge(invitation=invitation, head=head, tail=tail, **defaults)


class Client:
    def __init__(self):
        self.notes = {
            'request': note('request', status='Pending', batch_label='test-batch'),
            'paper': note('paper', venue='JMLR Submitted', venueid='JMLR/Submitted'),
        }
        self.notes['request'].invitations = [PREPARE]
        self.notes['paper'].invitations = ['JMLR/-/Submission']
        self.edges = {}
        self.next_edge_number = 1
        self.history = {}
        self.groups = {
            'JMLR': SimpleNamespace(members=['JMLR/Editors_In_Chief']),
            'JMLR/Editors_In_Chief': SimpleNamespace(members=['~EIC_One1']),
            AE: SimpleNamespace(members=['~AE_One1', '~AE_Two1']),
            'JMLR/Paper1/Action_Editors': SimpleNamespace(members=[]),
            'JMLR/Tracks': SimpleNamespace(content={'tracks': {'value': json.dumps([
                {'id': 'OSS', 'name': 'Software', 'open': False},
                {'id': 'Award', 'name': 'Award', 'open': True},
            ])}}),
        }
        self.writes = []
        self.fail_score_write = False
        self.mutate_config_title_on_score_write = False
        self.forbid_matcher = True
        for tail in self.groups[AE].members:
            self.post_edge(edge(tail, invitation=AE + '/-/Affinity_Score', weight=0.4))
        self.writes.clear()

    def get_note(self, note_id):
        return copy.deepcopy(self.notes[note_id])

    def get_group(self, group_id):
        return copy.deepcopy(self.groups[group_id])

    def get_groups(self, id, member):
        group = self.groups.get(id)
        return [copy.deepcopy(group)] if group and member in group.members else []

    def get_all_notes(self, invitation, content=None, **kwargs):
        return [copy.deepcopy(item) for item in self.notes.values()
                if invitation in (item.invitations or []) and all(
                    namespace['batch_value'](item, key) == value for key, value in (content or {}).items())]

    def get_all_edges(self, invitation, **query):
        return [copy.deepcopy(item) for item in self.edges.values()
                if item.invitation == invitation and all(
                    getattr(item, key, None) == value for key, value in query.items() if key != 'domain')]

    def get_edge(self, edge_id, **kwargs):
        return copy.deepcopy(self.edges[edge_id])

    def get_note_edits(self, note_id, **kwargs):
        return list(reversed(self.history.get(note_id, [])))[:kwargs.get('limit', 9999)]

    def post_edge(self, item):
        if self.fail_score_write and item.invitation == TRACK:
            raise RuntimeError('score write response lost')
        item = copy.deepcopy(item)
        if not item.id:
            item.id = 'edge-' + str(self.next_edge_number)
            self.next_edge_number += 1
        self.edges[item.id] = item
        self.writes.append(('edge', item.id))
        return copy.deepcopy(item)

    def post_note_edit(self, *, invitation, note, **kwargs):
        if note.id is None:
            note = copy.deepcopy(note)
            note.id = 'configuration'
            note.invitations = [invitation]
            note.tmdate = 1
            self.notes[note.id] = note
        else:
            if note.id == 'configuration' and 'scores_specification' in note.content:
                required = {
                    'title', 'user_demand', 'max_papers', 'min_papers', 'alternates',
                    'paper_invitation', 'scores_specification',
                    'custom_max_papers_invitation', 'solver', 'status',
                }
                if not required.issubset(note.content):
                    raise ValueError('native configuration edit omitted required fields')
            current = self.notes[note.id]
            for key, value in note.content.items():
                if value == {'delete': True}:
                    current.content.pop(key, None)
                else:
                    current.content[key] = copy.deepcopy(value)
            if self.mutate_config_title_on_score_write and 'scores_specification' in note.content:
                current.content['title'] = {'value': 'matching-concurrent-change'}
            current.tmdate += 1
        self.writes.append(('note', note.id))
        edit_id = 'edit-' + str(len(self.writes))
        self.history.setdefault(note.id, []).append(SimpleNamespace(id=edit_id))
        return {'id': edit_id, 'note': self.get_note(note.id).to_json()}


class Journal:
    venue_id = 'JMLR'
    short_name = 'JMLR'
    submitted_venue_id = 'JMLR/Submitted'
    assigning_AE_venue_id = 'JMLR/Assigning_AE'

    def __init__(self, client):
        self.client = client
        self.calls = 0
        self.setup_error = None
        self.setup_quota_error = False
        self.extra_paper = False
        self.extra_native_score = False

    def get_action_editors_id(self, number=None):
        return f'JMLR/Paper{number}/Action_Editors' if number else AE

    def get_author_submission_id(self):
        return 'JMLR/-/Submission'

    def get_authors_id(self, number):
        return f'JMLR/Paper{number}/Authors'

    def get_meta_invitation_id(self):
        return 'JMLR/-/Edit'

    def get_ae_assignment_id(self, archived=False):
        return AE + '/-/' + ('Archived_Assignment' if archived else 'Assignment')

    def get_ae_assignment_configuration_id(self):
        return AE + '/-/Assignment_Configuration'

    def get_ae_affinity_score_id(self):
        return AE + '/-/Affinity_Score'

    def get_ae_conflict_id(self):
        return AE + '/-/Conflict'

    def get_ae_recommendation_id(self):
        return AE + '/-/Recommendation'

    def get_ae_resubmission_score_id(self):
        return AE + '/-/Resubmission_Score'

    def get_ae_local_custom_max_papers_id(self):
        return AE + '/-/Local_Custom_Max_Papers'

    def is_active_submission(self, paper):
        return namespace['batch_value'](paper, 'venueid') in (self.submitted_venue_id, self.assigning_AE_venue_id)

    def setup_ae_matching(self, label):
        self.calls += 1
        if self.setup_error:
            raise ValueError(self.setup_error)
        for member in self.client.groups[AE].members:
            self.client.post_edge(edge(member, invitation=self.get_ae_local_custom_max_papers_id(), head=AE, weight=1))
        if self.setup_quota_error:
            raise ValueError('native quotas changed before setup failed')
        scores = {
            self.get_ae_affinity_score_id(): {'weight': 1, 'default': 0},
            self.get_ae_recommendation_id(): {'weight': 0.1, 'default': 0},
            self.get_ae_resubmission_score_id(): {'weight': 10, 'default': 0},
        }
        if self.extra_native_score:
            scores[AE + '/-/Unexpected_Score'] = {'weight': 1, 'default': 0}
        config = note(None, title='matching-' + label, status='Initialized',
                      paper_invitation=self.get_author_submission_id() + '&content.venueid=' + self.assigning_AE_venue_id,
                      scores_specification=scores, custom_max_papers_invitation=self.get_ae_local_custom_max_papers_id(),
                      min_papers='0', max_papers='1', user_demand='1', alternates='2',
                      solver='MinMax', allow_zero_score_assignments='No')
        self.client.post_note_edit(invitation=self.get_ae_assignment_configuration_id(), note=config)
        if self.extra_paper:
            item = note('extra', number=99, venueid=self.assigning_AE_venue_id)
            item.invitations = [self.get_author_submission_id()]
            self.client.notes[item.id] = item


@pytest.fixture
def fixture():
    client = Client()
    return client, Journal(client)


def prepare(fixture):
    client, journal = fixture
    namespace['prepare_ae_batch'](client, journal, client.get_note('request'))


def value(client, note_id, name):
    return namespace['batch_value'](client.notes[note_id], name)


def test_prepare_without_recommendations_creates_four_native_scores_and_no_run(fixture):
    client, journal = fixture
    raw = copy.deepcopy(client.edges)
    prepare(fixture)
    assert journal.calls == 1
    assert value(client, 'request', 'status') == 'Prepared'
    assert value(client, 'request', 'configuration_id') == 'configuration'
    assert value(client, 'request', 'paper_count') == 1
    assert '/assignments?group=JMLR/Action_Editors' in value(client, 'request', 'result')
    scores = value(client, 'configuration', 'scores_specification')
    assert scores[TRACK] == {'weight': 1, 'default': 0}
    assert len(scores) == 4
    assert value(client, 'configuration', 'status') == 'Initialized'
    assert {key: item.to_json() for key, item in client.edges.items() if key in raw} == {
        key: item.to_json() for key, item in raw.items()}
    before = list(client.writes)
    prepare(fixture)
    assert client.writes == before and journal.calls == 1


@pytest.mark.parametrize('native_scores', ['missing', 'partial', 'nan'])
def test_native_score_inventory_is_delegated_to_journal(fixture, native_scores):
    client, journal = fixture
    if native_scores == 'missing':
        client.edges.clear()
    elif native_scores == 'nan':
        client.edges['edge-1'].weight = float('nan')
    else:
        del client.edges['edge-1']
    prepare(fixture)
    assert journal.calls == 1
    assert value(client, 'request', 'status') == 'Prepared'


def test_linked_fallback_does_not_reimplement_native_continuity_scores(fixture):
    client, journal = fixture
    client.notes['paper'].content['previous_JMLR_submission_url'] = {'value': 'https://openreview.net/forum?id=prior'}
    client.post_edge(edge(invitation=journal.get_ae_assignment_id(), head='prior', weight=1))
    prepare(fixture)
    assert journal.calls == 1


def test_native_conflicts_are_not_reclassified_by_preparation(fixture):
    client, journal = fixture
    client.notes['paper'].content['previous_JMLR_submission_url'] = {'value': 'https://openreview.net/forum?id=prior'}
    client.post_edge(edge(invitation=journal.get_ae_assignment_id(), head='prior', weight=1))
    client.post_edge(edge(invitation=journal.get_ae_conflict_id(), weight=0, label='No Conflict'))
    prepare(fixture)
    assert journal.calls == 1


def test_native_failure_is_blocked_for_operator_recovery(fixture):
    client, journal = fixture
    journal.setup_error = 'setup stopped before writes'
    with pytest.raises(ValueError, match='before writes'):
        prepare(fixture)
    assert value(client, 'request', 'status') == 'Blocked'
    assert value(client, 'paper', 'venueid') == journal.assigning_AE_venue_id
    assert namespace['batch_edges'](client, TRACK)


def test_changed_native_quota_failure_blocks_without_reversing_journal(fixture):
    client, journal = fixture
    journal.setup_quota_error = True
    with pytest.raises(ValueError, match='quotas changed'):
        prepare(fixture)
    assert value(client, 'request', 'status') == 'Blocked'
    assert value(client, 'paper', 'venueid') == journal.assigning_AE_venue_id
    assert namespace['batch_edges'](client, journal.get_ae_local_custom_max_papers_id())


def test_score_write_failure_is_failed_and_safe_to_reconcile(fixture):
    client, journal = fixture
    client.fail_score_write = True
    with pytest.raises(RuntimeError, match='response lost'):
        prepare(fixture)
    assert value(client, 'request', 'status') == 'Failed'
    assert journal.calls == 0


def test_native_query_cannot_silently_include_extra_paper(fixture):
    client, journal = fixture
    journal.extra_paper = True
    with pytest.raises(ValueError, match='readback failed'):
        prepare(fixture)
    assert value(client, 'request', 'status') == 'Blocked'
    assert value(client, 'request', 'affected_paper_ids') == ['paper']
    assert value(client, 'request', 'configuration_title') == 'matching-test-batch'
    assert 'do not Run Matcher or Deploy' in value(client, 'request', 'result')


def test_unexpected_native_score_blocks_instead_of_expanding_contract(fixture):
    client, journal = fixture
    journal.extra_native_score = True
    with pytest.raises(ValueError, match='score specification differs'):
        prepare(fixture)
    assert value(client, 'request', 'status') == 'Blocked'


def test_configuration_title_is_part_of_final_exact_readback(fixture):
    client, _journal = fixture
    client.mutate_config_title_on_score_write = True
    with pytest.raises(ValueError, match='readback failed'):
        prepare(fixture)
    assert value(client, 'request', 'status') == 'Blocked'


def test_track_classification_is_independent_complete_and_accepts_closed_tracks(fixture):
    client, journal = fixture
    papers = [client.notes['paper'], note('managed', track_id='OSS'), note('award', track_id='Award')]
    records = namespace['load_track_records'](client)
    regular = [edge('~AE_One1'), edge('~AE_Two1', ddate=1)]
    managed = [edge(label='OSS'), edge(label='Award'), edge('~Removed1', label='Unknown')]
    pairs = namespace['batch_track_pairs'](papers, client.groups[AE].members, records, regular, managed)
    assert pairs == {
        ('paper', '~AE_One1'): 0, ('paper', '~AE_Two1'): 1,
        ('managed', '~AE_One1'): 1, ('managed', '~AE_Two1'): 0,
        ('award', '~AE_One1'): 1, ('award', '~AE_Two1'): 0,
    }
    namespace['batch_track_reconcile'](client, pairs)
    assert len(client.get_all_edges(TRACK)) == 6
    before = copy.deepcopy(client.edges)
    namespace['batch_track_reconcile'](client, pairs)
    assert {key: item.to_json() for key, item in client.edges.items()} == {
        key: item.to_json() for key, item in before.items()
    }


@pytest.mark.parametrize('bad', ['track', 'member', 'registry', 'preference'])
def test_malformed_track_inputs_are_rejected(fixture, bad):
    client, _ = fixture
    paper = client.notes['paper']
    members = client.groups[AE].members
    records = namespace['load_track_records'](client)
    edges = []
    if bad == 'track':
        paper.content['track_id'] = {'value': 'Unknown'}
    elif bad == 'member':
        members.clear()
    elif bad == 'registry':
        records.append(records[0])
    else:
        edges.append(edge(label='Unknown'))
    with pytest.raises((ValueError, openreview.OpenReviewException)):
        namespace['batch_track_pairs']([paper], members, records, [], edges)


def test_invitation_enforces_eic_only_request_and_venue_only_result_writes():
    root = SITE / 'invitations/venue/prepare_action_editor_batch'
    invitation = json.loads((root / 'invitation/invitation.json').read_text())
    schema = json.loads((root / 'edit/reply.json').read_text())
    assert invitation['invitees'] == invitation['readers'] == ['JMLR/Editors_In_Chief']
    assert schema['note']['writers'] == ['JMLR']
    assert 'id' not in schema['note']
    assert schema['note']['content']['status'] == {'value': 'Pending'}
    warning = schema['note']['content']['confirmation']['description']
    assert 'only one EIC prepares a batch' in warning
    assert 'Submit this request once' in warning
    assert 'Pending, Running, or uncertain' in warning
    assert 'Only a Prepared result authorizes' in warning
    callback = {'openreview': openreview}
    exec((root / 'process_functions/preprocess.py').read_text(), callback)
    with pytest.raises(openreview.OpenReviewException, match='Only Editors-in-Chief'):
        callback['process'](None, SimpleNamespace(signatures=['~Author1'], note=SimpleNamespace(id=None)), None)


def test_track_score_uses_the_api2_edge_weight_schema():
    schema = json.loads((SITE / 'invitations/action_editors/track_score/edge/edge.json').read_text())
    assert schema['weight'] == {'param': {'enum': [0, 1]}}


def test_preparing_eic_authorship_is_left_to_native_conflicts(fixture):
    client, journal = fixture
    client.groups['JMLR/Paper1/Authors'] = SimpleNamespace(members=['~EIC_One1'])
    prepare(fixture)
    assert journal.calls == 1


def test_venue_membership_is_not_revalidated_by_preparation(fixture):
    client, journal = fixture
    client.groups['JMLR'].members = []
    prepare(fixture)
    assert journal.calls == 1
    native = SITE.parents[1] / 'journal/group.py'
    assert 'self.client.add_members_to_group(venue_group, editor_in_chief_id)' in native.read_text()


def test_changed_paper_state_is_blocked_without_overwrite(fixture):
    client, journal = fixture
    original_post = client.post_note_edit

    def concurrent_post(**kwargs):
        posted = original_post(**kwargs)
        if kwargs['note'].id == 'paper':
            original_post(invitation='JMLR/-/Edit', note=note('paper', venueid='JMLR/Desk_Rejected'))
        return posted

    client.post_note_edit = concurrent_post
    with pytest.raises(ValueError, match='readback failed'):
        prepare(fixture)
    assert journal.calls == 0
    assert value(client, 'paper', 'venueid') == 'JMLR/Desk_Rejected'
    assert value(client, 'request', 'status') == 'Blocked'


@pytest.mark.parametrize('kind', ['empty', 'duplicate', 'active'])
def test_batch_preflight_rejects_without_native_or_score_mutation(fixture, kind):
    client, journal = fixture
    if kind == 'empty':
        client.notes['paper'].content['venueid']['value'] = 'JMLR/Rejected'
    else:
        config = note('prior-config', status='Initialized',
                      title='matching-test-batch' if kind == 'duplicate' else 'matching-other')
        config.invitations = [journal.get_ae_assignment_configuration_id()]
        client.notes[config.id] = config
    with pytest.raises(ValueError):
        prepare(fixture)
    assert journal.calls == 0 and not client.get_all_edges(TRACK)


def test_batch_preflight_names_unresolved_native_configuration_and_recovery(fixture):
    client, journal = fixture
    config = note('prior-config', status='Error', title='matching-old-batch')
    config.invitations = [journal.get_ae_assignment_configuration_id()]
    client.notes[config.id] = config
    with pytest.raises(ValueError, match=(
        r'Resolve the existing native AE configuration.*matching-old-batch \(Error\).*'
        r'Run or rerun only when.*Prepared.*authorized maintainer review'
    )):
        prepare(fixture)
    assert value(client, 'request', 'status') == 'Failed'
    assert 'matching-old-batch (Error)' in value(client, 'request', 'result')
    assert 'status to Cancelled' not in value(client, 'request', 'result')
    assert 'Do not cancel and resubmit' in value(client, 'request', 'result')
    assert journal.calls == 0 and not client.get_all_edges(TRACK)


def test_track_and_native_conflicts_are_not_modified_by_preparation(fixture):
    client, journal = fixture
    conflict = client.post_edge(edge(invitation=journal.get_ae_conflict_id(), weight=-1,
                                    label='JMLR Track Conflict: Regular'))
    prepare(fixture)
    assert client.edges[conflict.id].weight == -1
    assert client.edges[conflict.id].label == 'JMLR Track Conflict: Regular'


class NativeRecordingClient(Client):
    """API transport fake that executes the real Journal matching setup body."""

    def get_notes(self, **kwargs):
        return self.get_all_notes(**kwargs)

    def get_edges(self, **kwargs):
        return self.get_all_edges(**kwargs)

    def get_grouped_edges(self, invitation, groupby, **kwargs):
        rows = {}
        for item in self.get_all_edges(invitation):
            if not item.ddate:
                rows.setdefault(getattr(item, groupby), []).append(item.to_json())
        return [{'id': {groupby: key}, 'values': values} for key, values in rows.items()]

    def delete_edges(self, invitation, **kwargs):
        for item in self.edges.values():
            if item.invitation == invitation:
                item.ddate = 1

    def post_edges(self, items):
        return [self.post_edge(item) for item in items]


class NativeRecordingJournal(Journal):
    def should_show_conflict_details(self):
        return False

    def get_ae_availability_id(self):
        return AE + '/-/Assignment_Availability'

    def get_ae_custom_max_papers_id(self):
        return AE + '/-/Custom_Max_Papers'

    def get_ae_max_active_submissions(self):
        return 2

    def get_ae_max_papers(self):
        return 8

    def setup_ae_matching(self, label):
        from openreview.journal.assignment import Assignment
        self.calls += 1
        self.assignment = Assignment(self)
        # Exercise the native public wrapper and its setup body together.
        openreview.journal.Journal.setup_ae_matching(self, label)


def test_actual_native_setup_prepared_query_four_scores_and_no_run():
    client = NativeRecordingClient()
    journal = NativeRecordingJournal(client)
    prepare((client, journal))
    assert journal.calls == 1
    assert value(client, 'request', 'status') == 'Prepared'
    assert value(client, 'configuration', 'status') == 'Initialized'
    assert value(client, 'configuration', 'paper_invitation') == 'JMLR/-/Submission&content.venueid=JMLR/Assigning_AE'
    assert len(value(client, 'configuration', 'scores_specification')) == 4
    assert not client.get_all_edges(journal.get_ae_recommendation_id())
    assert not client.get_all_edges(journal.get_ae_resubmission_score_id())
    assert len([write for write in client.writes if write == ('note', 'configuration')]) == 2


@pytest.mark.parametrize('recommendations', [0, 3])
def test_actual_native_resubmission_score_creation_depends_on_three_recommendations(recommendations):
    client = NativeRecordingClient()
    journal = NativeRecordingJournal(client)
    client.notes['paper'].content['previous_JMLR_submission_url'] = {'value': 'https://openreview.net/forum?id=prior'}
    client.post_edge(edge(invitation=journal.get_ae_assignment_id(), head='prior', weight=1))
    for index in range(recommendations):
        client.post_edge(edge(tail='~AE_' + str(index), invitation=journal.get_ae_recommendation_id(), weight=1))
    journal.setup_ae_matching('characterization')
    scores = client.get_all_edges(journal.get_ae_resubmission_score_id())
    assert len(scores) == (1 if recommendations == 3 else 0)
    if scores:
        assert scores[0].weight == 1 and scores[0].tail == '~AE_One1'
    assert value(client, 'paper', 'venueid') == ('JMLR/Assigning_AE' if recommendations == 3 else 'JMLR/Submitted')
