"""Optional suggestions reuse native pages, permissions, and eligibility checks."""

from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace

import openreview
import pytest


ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / 'site_config/python_scripts/invitations/venue'
INSTRUCTIONS = 'You may optionally recommend up to three AEs. Assignment does not wait.'


@pytest.mark.parametrize('path', ['submission/postprocess.py', 'ae_recommendation/preprocess.py'])
def test_server_detects_python_callbacks_from_their_first_token(path):
    assert (SCRIPTS / path).read_text().startswith('def process(')


def load(path):
    namespace = {'openreview': openreview}
    source = path.read_text().replace(
        '"{{MESSAGE_TEMPLATE_JSON:author/ae_recommendation_instructions.txt}}"',
        json.dumps(INSTRUCTIONS))
    exec(source, namespace)
    return namespace


class Client:
    def __init__(self):
        self.paper = openreview.api.Note(
            id='paper', number=7, domain='JMLR', forum='paper',
            invitations=['JMLR/-/Submission'], content={
                'venueid': {'value': 'JMLR/Submitted'}, 'track': {'value': 'Regular'}})
        self.pages, self.posts, self.edges = {}, [], []

    def get_note(self, id):
        assert id == self.paper.id
        return self.paper

    def get_invitation(self, id):
        if id not in self.pages:
            raise openreview.OpenReviewException({'status': 404, 'name': 'NotFoundError'})
        return self.pages[id]

    def get_group(self, id):
        assert id in ['JMLR/Paper7/Authors', 'JMLR/Action_Editors']
        return openreview.api.Group(id=id)

    def get_edges(self, invitation, **filters):
        return [e for e in self.edges if e.invitation == invitation
                and all(getattr(e, key) == value for key, value in filters.items())]

    def post_invitation_edit(self, **kwargs):
        payload = deepcopy(kwargs['invitation'].to_json())
        if 'dateprocesses' in payload and not payload['dateprocesses']:
            raise openreview.OpenReviewException({
                'name': 'ValidationError', 'message': 'dateprocesses must NOT have fewer than 1 items'})
        self.posts.append({**kwargs, 'invitation': payload})
        existing = self.pages.get(payload['id'])
        merged = existing.to_json() if existing and not kwargs.get('replacement') else {}
        merged.update(payload)
        self.pages[payload['id']] = openreview.api.Invitation.from_json(merged)
        return {'id': 'edit'}


@pytest.fixture
def env(monkeypatch):
    client = Client()
    journal = openreview.journal.Journal(
        client, 'JMLR', 'not-a-secret', 'editors@example.invalid',
        'Journal of Machine Learning Research', 'JMLR', website='jmlr.org',
        settings={'skip_ac_recommendation': False, 'tracks': ['Regular', 'OSS', 'Award']})
    monkeypatch.setattr(openreview.journal.JournalRequest, 'get_journal', lambda *_: journal)
    post = load(SCRIPTS / 'submission/postprocess.py')
    exec((SCRIPTS / 'native_setup_wait.py').read_text(), post)
    pre = load(SCRIPTS / 'ae_recommendation/preprocess.py')
    native_source = Path(openreview.journal.__file__).parent / 'process/ae_recommendation_pre_process.py'
    native = native_source.read_text().replace(
        'def process(', 'def _native_ae_recommendation_preprocess(', 1).replace(
        'openreview.journal.Journal()',
        'openreview.journal.JournalRequest.get_journal(client, "local-request")')
    exec(native, pre)
    return SimpleNamespace(client=client, journal=journal, post=post['process'],
                           pre=pre['process'], page_id=journal.get_ae_recommendation_id(number=7))


def run_post(env):
    env.post(env.client, SimpleNamespace(note=SimpleNamespace(id='paper')), None)


def edge(env, tail='~AE4', id=None, ddate=None):
    return openreview.api.Edge(id=id, head='paper', tail=tail, ddate=ddate,
        invitation=env.journal.get_ae_recommendation_id())


def test_native_builder_preserves_permissions_web_and_explicit_optional_fields(env):
    original_client = env.journal.invitation_builder.client
    run_post(env)
    assert env.journal.invitation_builder.client is original_client
    assert len(env.client.posts) == 1
    post = env.client.posts[0]
    payload = post['invitation']
    assert post['invitations'] == 'JMLR/-/Edit'
    assert post['signatures'] == post['readers'] == post['writers'] == ['JMLR']
    assert payload['id'] == env.page_id
    assert payload['minReplies'] == 0 and payload['maxReplies'] == 3
    assert 'dateprocesses' not in payload
    assert payload['invitees'] == ['JMLR/Paper7/Authors']
    assert payload['readers'] == ['JMLR', 'JMLR/Paper7/Authors']
    assert payload['writers'] == payload['signatures'] == ['JMLR']
    assert payload['edge']['head']['param']['const'] == 'paper'
    assert payload['edge']['tail']['param']['inGroup'] == 'JMLR/Action_Editors'
    assert payload['edge']['signatures'] == ['JMLR/Paper7/Authors']
    assert INSTRUCTIONS in payload['web']
    assert 'at least 3' not in payload['web']
    assert 'edit=JMLR/Action_Editors/-/Recommendation' in payload['web']
    run_post(env)
    assert len(env.client.posts) == 1


def test_existing_native_page_replacement_preserves_acl_and_schema_but_removes_reminders(env):
    env.journal.invitation_builder.set_ae_recommendation_invitation(
        env.client.paper, env.journal.get_due_date(weeks=1))
    original = deepcopy(env.client.pages[env.page_id].to_json())
    env.client.posts.clear()
    run_post(env)
    assert len(env.client.posts) == 1
    payload = env.client.posts[0]['invitation']
    assert 'dateprocesses' in original and 'dateprocesses' not in payload
    assert env.client.posts[0]['replacement'] is True
    current = env.client.pages[env.page_id].to_json()
    for key, value in original.items():
        if key not in {'web', 'minReplies', 'maxReplies', 'dateprocesses'}:
            assert payload[key] == value
            assert current[key] == value
    assert not env.client.pages[env.page_id].date_processes
    assert env.client.pages[env.page_id].minReplies == 0
    assert current['edge'] == original['edge']
    run_post(env)
    assert len(env.client.posts) == 1


def test_fake_api_reproduces_empty_dateprocesses_validation_error(env):
    class Payload:
        def to_json(self):
            return {'id': env.page_id, 'dateprocesses': []}
    with pytest.raises(openreview.OpenReviewException, match='fewer than 1 items'):
        env.client.post_invitation_edit(invitation=Payload())
    assert not env.client.posts and env.page_id not in env.client.pages


def test_existing_custom_transform_is_refused_without_round_trip_loss(env):
    env.journal.invitation_builder.set_ae_recommendation_invitation(
        env.client.paper, env.journal.get_due_date(weeks=1))
    native = env.client.pages[env.page_id].to_json()
    transform = 'function transform(edge) { return edge; }'
    native['transform'] = transform
    custom = openreview.api.Invitation.from_json(native)
    assert custom.transform == transform
    assert 'transform' not in custom.to_json()  # The concrete pinned SDK loss.
    env.client.pages[env.page_id] = custom
    env.client.posts.clear()
    with pytest.raises(openreview.OpenReviewException, match='custom transform'):
        run_post(env)
    assert not env.client.posts
    assert env.client.pages[env.page_id] is custom
    assert custom.transform == transform
    assert custom.minReplies == 3 and custom.date_processes


def test_unknown_native_web_fails_closed_without_writes(env):
    env.client.pages[env.page_id] = openreview.api.Invitation(id=env.page_id, web='unknown UI')
    with pytest.raises(openreview.OpenReviewException, match='Unrecognized native'):
        run_post(env)
    assert not env.client.posts


def test_future_expiry_does_not_prevent_adapting_an_open_native_page(env):
    env.journal.invitation_builder.set_ae_recommendation_invitation(
        env.client.paper, env.journal.get_due_date(weeks=1))
    env.client.pages[env.page_id].expdate = 9_999_999_999_999
    env.client.posts.clear()
    run_post(env)
    assert env.client.posts[0]['invitation']['minReplies'] == 0
    assert env.client.pages[env.page_id].expdate == 9_999_999_999_999


def test_assignment_during_native_group_wait_does_not_open_a_page(env):
    get_group = env.client.get_group
    def group_and_assign(id):
        result = get_group(id)
        env.client.paper.content['venueid']['value'] = 'JMLR/Assigned_AE'
        return result
    env.client.get_group = group_and_assign
    run_post(env)
    assert not env.client.posts


def test_instruction_text_is_json_escaped_inside_native_javascript(env):
    namespace = load(SCRIPTS / 'submission/postprocess.py')
    # Exercise quoting/newlines through the same template substitution as source
    # assembly; the page's entire header is serialized as a JavaScript literal.
    instructions = 'Optionally suggest up to three AEs.\nUse "Remove" to change a suggestion.'
    source = (SCRIPTS / 'submission/postprocess.py').read_text().replace(
        '"{{MESSAGE_TEMPLATE_JSON:author/ae_recommendation_instructions.txt}}"',
        json.dumps(instructions))
    exec(source, namespace)
    native = openreview.api.Invitation(id=env.page_id, web=(
        'var HEADER = ' + json.dumps({'instructions':
            'For your submission, please select at least 3 AEs to recommend.'}) + ';'))
    patched = namespace['_optional_recommendation_payload'](native)
    header = patched['web'].removeprefix('var HEADER = ').removesuffix(';')
    assert json.loads(header)['instructions'] == instructions


@pytest.mark.parametrize('field', ['ddate', 'expdate'])
def test_closed_page_is_never_reopened(env, field):
    env.client.pages[env.page_id] = openreview.api.Invitation(
        id=env.page_id, web='irrelevant', **{field: 1})
    run_post(env)
    assert not env.client.posts


@pytest.mark.parametrize('state', ['JMLR/Assigned_AE', 'JMLR/Under_Review', 'JMLR',
                                  'JMLR/Rejected', 'JMLR/Desk_Rejected'])
def test_assigned_or_terminal_paper_has_no_new_page(env, state):
    env.client.paper.content['venueid']['value'] = state
    run_post(env)
    assert not env.client.posts


@pytest.mark.parametrize('kind', ['deleted', 'wrong_domain', 'reply', 'wrong_invitation', 'assigned', 'disabled'])
def test_submission_callback_only_touches_eligible_jmlr_roots(env, kind):
    paper = env.client.paper
    if kind == 'deleted': paper.ddate = 1
    if kind == 'wrong_domain': paper.domain = 'Other'
    if kind == 'reply': paper.forum = 'other'
    if kind == 'wrong_invitation': paper.invitations = ['Other/-/Submission']
    if kind == 'assigned':
        env.client.edges.append(openreview.api.Edge(
            invitation=env.journal.get_ae_assignment_id(), head='paper', tail='~AE1'))
    if kind == 'disabled': env.journal.settings['skip_ac_recommendation'] = True
    run_post(env)
    assert not env.client.posts


@pytest.mark.parametrize('count', [0, 1, 2, 3])
def test_zero_to_three_recommendations_need_no_completion(env, count):
    for index in range(count):
        current = edge(env, tail=f'~AE{index}', id=f'edge{index}')
        env.pre(env.client, current, None)
        env.client.edges.append(current)
    assert len(env.client.edges) == count
    assert not env.client.posts


def test_fourth_recommendation_is_refused_and_deletion_allows_replacement(env):
    env.client.edges = [edge(env, tail=f'~AE{i}', id=f'e{i}') for i in range(3)]
    with pytest.raises(openreview.OpenReviewException, match='up to three'):
        env.pre(env.client, edge(env), None)
    env.pre(env.client, edge(env, tail='~AE0', id='e0'), None)
    env.pre(env.client, edge(env, tail='~AEnew', id='e0'), None)
    env.pre(env.client, edge(env, tail='~AE0', id='e0', ddate=1), None)
    env.client.edges[0].ddate = 1
    env.pre(env.client, edge(env), None)


@pytest.mark.parametrize('kind', ['closed', 'wrong_domain', 'assigned'])
def test_recommendations_refused_after_assignment_or_on_wrong_paper(env, kind):
    if kind == 'closed': env.client.paper.content['venueid']['value'] = 'JMLR/Assigned_AE'
    if kind == 'wrong_domain': env.client.paper.domain = 'Other'
    if kind == 'assigned': env.client.edges.append(openreview.api.Edge(
        invitation=env.journal.get_ae_assignment_id(), head='paper', tail='~AE1'))
    with pytest.raises(openreview.OpenReviewException, match='closed'):
        env.pre(env.client, edge(env), None)
    # Native deletion behavior stays available even when suggestions are closed.
    env.pre(env.client, edge(env, id='existing', ddate=1), None)


@pytest.mark.parametrize('kind', ['unavailable', 'quota', 'custom_quota'])
def test_native_availability_and_quota_checks_are_preserved(env, kind):
    tail = '~AE4'
    if kind == 'unavailable':
        env.client.edges.append(openreview.api.Edge(
            invitation=env.journal.get_ae_availability_id(), head='JMLR', tail=tail, label='Unavailable'))
        message = 'currently unavailable'
    else:
        quota = 1 if kind == 'custom_quota' else env.journal.get_ae_max_papers()
        if kind == 'custom_quota': env.client.edges.append(openreview.api.Edge(
            invitation=env.journal.get_ae_custom_max_papers_id(), head='JMLR', tail=tail, weight=1))
        env.client.edges.extend(openreview.api.Edge(
            invitation=env.journal.get_ae_assignment_id(), tail=tail, head=f'other{i}')
            for i in range(quota))
        message = 'maximum number of papers'
    with pytest.raises(openreview.OpenReviewException, match=message):
        env.pre(env.client, edge(env), None)
    env.pre(env.client, edge(env, id='existing', ddate=1), None)
