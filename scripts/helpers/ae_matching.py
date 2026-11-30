"""Operate native Journal AE matching without author recommendations or a console."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import time

import openreview
from requests.exceptions import RequestException

from .auth import AUTH_HELP, connect, save_record, value
from .access import require_role


def require_native(journal):
    required = ('get_submission_visibility', 'get_tracks', 'get_ae_track_score_id', 'get_ae_track_id',
                'get_previous_submission_id', 'share_previous_submission_with_action_editors')
    if any(not callable(getattr(journal, name, None)) for name in required):
        raise ValueError('Install Journal with PRs #3260, #3261, and #3274 before matching.')
    if journal.get_submission_visibility() != 'assigned_action_editor':
        raise ValueError('JMLR requires assigned_action_editor visibility.')


def queue(client, journal):
    papers = client.get_all_notes(invitation=journal.get_author_submission_id(),
                                  domain=journal.venue_id)
    result = []
    for paper in papers:
        if value(paper, 'venueid') not in (journal.submitted_venue_id, journal.assigning_AE_venue_id):
            continue
        assigned = client.get_edges(invitation=journal.get_ae_assignment_id(), head=paper.id)
        members = client.get_group(journal.get_action_editors_id(paper.number)).members
        if bool(assigned) != bool(members):
            raise ValueError(f'Assignment/group mismatch for {paper.id}; inspect before matching.')
        if not assigned:
            result.append(paper)
    return sorted(result, key=lambda paper: paper.number)


def returning_ae(client, journal, paper, roster):
    """Resolve continuity without treating load as an eligibility restriction."""
    previous = journal.get_previous_submission_id(paper)
    if not previous:
        return None
    previous_aes = {edge.tail for archived in (False, True)
                    for edge in client.get_edges(
                        invitation=journal.get_ae_assignment_id(archived=archived), head=previous)
                    if not getattr(edge, 'ddate', None)}
    if len(previous_aes) > 1:
        raise ValueError(f'Ambiguous previous AE for {paper.id}; resolve manually.')
    if not previous_aes or not previous_aes <= roster:
        return None
    ae = next(iter(previous_aes))
    availability = {edge.label for edge in client.get_edges(
        invitation=journal.get_ae_availability_id(), tail=ae)
        if not getattr(edge, 'ddate', None)}
    if availability - {'Available', 'Unavailable'} or len(availability) > 1:
        raise ValueError(f'Ambiguous availability for {ae}.')
    if availability == {'Unavailable'}:
        return None
    if journal.assignment.compute_conflicts(paper, ae):
        return None
    return ae


def reserve_capacity(client, journal, returning):
    """Reduce (never raise) ordinary capacity for work reserved outside the solver."""
    reserved = Counter(ae for _, ae in returning)
    if not reserved:
        return
    papers = {p.id: p for p in client.get_all_notes(
        invitation=journal.get_author_submission_id(), domain=journal.venue_id,
        details='directReplies')}
    for ae, count in reserved.items():
        quotas = client.get_edges(invitation=journal.get_ae_local_custom_max_papers_id(), tail=ae)
        if len(quotas) != 1:
            raise ValueError(f'Missing or ambiguous native quota for {ae}.')
        active = 0
        for edge in client.get_edges(invitation=journal.get_ae_assignment_id(), tail=ae):
            paper = papers.get(edge.head)
            if paper and journal.is_active_submission(paper):
                replies = (paper.details or {}).get('directReplies')
                if replies is None:
                    raise ValueError(f'Missing decision details for {paper.id}.')
                if not any(journal.get_ae_decision_id(number=paper.number) in reply['invitations']
                           for reply in replies):
                    active += 1
        edge = quotas[0]
        edge.weight = (0 if active + count >= journal.get_ae_max_active_submissions()
                       else max(0, edge.weight - count))
        client.post_edge(edge)


def prepare(client, journal, path, label, *, confirm=False, expected_paper_ids=None):
    require_native(journal)
    if not label or not label.strip():
        raise ValueError('A nonempty unique batch label is required.')
    if Path(path).exists():
        raise ValueError('Run record already exists; inspect it before preparing another batch.')
    configurations = client.get_all_notes(invitation=journal.get_ae_assignment_configuration_id())
    for configuration in configurations:
        if value(configuration, 'title') == f'matching-{label}':
            raise ValueError('Matching label already exists.')
        if value(configuration, 'status') not in ('Deployed', 'Cancelled', 'Error', 'No Solution'):
            raise ValueError(f'Unresolved native configuration: {configuration.id}')
    papers = queue(client, journal)
    if expected_paper_ids is not None and {paper.id for paper in papers} != set(expected_paper_ids):
        raise ValueError('Matching queue differs from the expected paper IDs; no preparation writes made.')
    if not papers:
        raise ValueError('No unassigned papers are ready for matching.')
    # Native track scores are sparse. An empty track roster legitimately has
    # no score edges; cross-track matching must still be possible.
    roster = set(client.get_group(journal.get_action_editors_id()).members)
    tracks = {edge.tail: edge.label for edge in client.get_all_edges(
        invitation=journal.get_ae_track_id()) if not edge.ddate}
    returning = []
    for paper in papers:
        if value(paper, 'track') not in journal.get_tracks():
            raise ValueError(f'Missing or unknown native track on {paper.id}.')
        ae = returning_ae(client, journal, paper, roster)
        if ae:
            returning.append((paper.id, ae))
            continue
        if not client.get_edges(invitation=journal.get_ae_affinity_score_id(), head=paper.id):
            raise ValueError(f'Affinity setup is incomplete for {paper.id}.')
        expected = {ae for ae in roster
                    if tracks.get(ae, journal.get_tracks()[0]) == value(paper, 'track')}
        actual = {edge.tail for edge in client.get_edges(
            invitation=journal.get_ae_track_score_id(), head=paper.id
        ) if edge.tail in roster and edge.weight == 1}
        if actual != expected:
            raise ValueError(f'Track scores are stale or incomplete for {paper.id}; refresh native setup.')
    record = {'base_url': client.baseurl, 'request_id': journal.request_form_id,
              'venue_id': journal.venue_id, 'label': label,
              'paper_ids': [paper.id for paper in papers], 'phase': 'preview',
              'batch_version': 2, 'returning_assignments': returning,
              'previous_ids': {p.id: journal.get_previous_submission_id(p)
                               for p in papers if p.id in dict(returning)},
              'matcher_paper_ids': [p.id for p in papers if p.id not in dict(returning)]}
    if not confirm:
        return record
    record['phase'] = 'preparing'
    save_record(path, record, create=True)
    try:
        roster = set(client.get_group(journal.get_action_editors_id()).members)
        for paper in papers:
            # Compatibility with Journal versions that gate these two native
            # preparation steps on three recommendation edges.
            state = (journal.submitted_venue_id if paper.id in dict(returning)
                     else journal.assigning_AE_venue_id)
            if value(paper, 'venueid') != state:
                client.post_note_edit(
                    invitation=journal.get_meta_invitation_id(), signatures=[journal.venue_id],
                    note=openreview.api.Note(id=paper.id, content={
                        'venue': {'value': f'{journal.short_name} ' + (
                            'Submitted' if state == journal.submitted_venue_id else 'Assigning AE')},
                        'venueid': {'value': state},
                    }), await_process=True,
                )
            previous = journal.get_previous_submission_id(paper)
            if previous:
                for archived in (False, True):
                    for edge in client.get_edges(invitation=journal.get_ae_assignment_id(archived=archived),
                                                 head=previous):
                        if edge.tail in roster and not client.get_edges(
                            invitation=journal.get_ae_resubmission_score_id(), head=paper.id, tail=edge.tail
                        ):
                            client.post_edge(openreview.api.Edge(
                                invitation=journal.get_ae_resubmission_score_id(),
                                signatures=[journal.venue_id], head=paper.id, tail=edge.tail, weight=1,
                            ))
        if record['matcher_paper_ids']:
            journal.setup_ae_matching(label)
            configs = client.get_notes(invitation=journal.get_ae_assignment_configuration_id(),
                                       content={'title': f'matching-{label}'})
            if len(configs) != 1:
                raise ValueError('Native configuration creation is missing or ambiguous.')
            record['config_id'] = configs[0].id
            # Older Journal preparation can promote a reserved paper if old
            # recommendation edges exist. Keep it outside the solver explicitly.
            for head, _ in returning:
                paper = client.get_note(head)
                if value(paper, 'venueid') == journal.assigning_AE_venue_id:
                    client.post_note_edit(
                        invitation=journal.get_meta_invitation_id(), signatures=[journal.venue_id],
                        note=openreview.api.Note(id=head, content={
                            'venue': {'value': f'{journal.short_name} Submitted'},
                            'venueid': {'value': journal.submitted_venue_id}}), await_process=True)
            reserve_capacity(client, journal, returning)
            if journal.get_ae_track_score_id() not in value(configs[0], 'scores_specification', {}):
                raise ValueError('Native configuration is missing Track Score.')
        expected = set(record['paper_ids'])
        actual = {paper.id for paper in queue(client, journal)}
        if actual != expected:
            raise ValueError('Matching queue changed during preparation; inspect before retrying.')
        assigning = client.get_all_notes(invitation=journal.get_author_submission_id(),
                                         content={'venueid': journal.assigning_AE_venue_id})
        if {paper.id for paper in assigning} != set(record['matcher_paper_ids']):
            raise ValueError('Native matching pool differs from the recorded queue.')
        record['phase'] = 'prepared'
    except Exception:
        record['phase'] = 'failed'
        save_record(path, record)
        raise
    save_record(path, record)
    return record


def load_run(client, journal, path):
    require_native(journal)
    record = json.loads(Path(path).read_text())
    if (record['base_url'], record['request_id'], record['venue_id']) != (
        client.baseurl, journal.request_form_id, journal.venue_id
    ):
        raise ValueError('Run record belongs to another API, request, or venue.')
    if record['phase'] == 'failed':
        raise ValueError('Preparation did not complete; inspect server state before retrying.')
    if record.get('batch_version') == 2:
        fixed = [head for head, _ in record['returning_assignments']]
        ordinary = record['matcher_paper_ids']
        if (set(fixed) & set(ordinary) or len(fixed + ordinary) != len(set(fixed + ordinary))
                or set(fixed + ordinary) != set(record['paper_ids'])):
            raise ValueError('Batch partition is inconsistent.')
        if not ordinary and fixed and not record.get('config_id'):
            return record, None
    if not record.get('config_id'):
        raise ValueError('Preparation did not complete; inspect server state before retrying.')
    config = client.get_note(record['config_id'])
    if journal.get_ae_assignment_configuration_id() not in config.invitations:
        raise ValueError('Configuration invitation does not match this journal.')
    if value(config, 'title') != f"matching-{record['label']}":
        raise ValueError('Configuration title changed.')
    return record, config


def proposal(client, journal, record):
    ordinary = [(edge.head, edge.tail) for edge in client.get_all_edges(
        invitation=journal.get_ae_assignment_id(proposed=True), label=f"matching-{record['label']}"
    ) if not edge.ddate] if record.get('config_id') else []
    if record.get('batch_version') == 2 and {head for head, _ in ordinary} - set(record['matcher_paper_ids']):
        raise ValueError('Native proposal includes papers outside the matcher pool.')
    return sorted(ordinary + [tuple(pair) for pair in record.get('returning_assignments', [])])


def fingerprint(pairs):
    return hashlib.sha256(json.dumps(pairs, separators=(',', ':')).encode()).hexdigest()


def validate_pool(client, journal, record):
    if record.get('batch_version') != 2:
        return
    assigning = client.get_all_notes(invitation=journal.get_author_submission_id(),
                                     content={'venueid': journal.assigning_AE_venue_id})
    if {p.id for p in assigning} != set(record['matcher_paper_ids']):
        raise ValueError('Native matching pool changed; inspect before proceeding.')


def validate_proposal(client, journal, record, pairs, *, returning_state=None):
    if len(pairs) != len(record['paper_ids']) or {head for head, _ in pairs} != set(record['paper_ids']):
        raise ValueError('Proposal must contain exactly one AE per recorded paper.')
    roster = set(client.get_group(journal.get_action_editors_id()).members)
    returning = dict(record.get('returning_assignments', []))
    for head, tail in pairs:
        paper = client.get_note(head)
        state = ((returning_state or journal.submitted_venue_id) if head in returning
                 else journal.assigning_AE_venue_id)
        if tail not in roster or value(paper, 'venueid') != state:
            raise ValueError(f'Proposal is no longer deployable for {head}.')
        if head in returning and (tail != returning[head]
                or journal.get_previous_submission_id(paper) != record['previous_ids'][head]
                or returning_ae(client, journal, paper, roster) != tail):
            raise ValueError(f'Returning AE eligibility changed for {head}; inspect before proceeding.')
        if client.get_edges(invitation=journal.get_ae_assignment_id(), head=head) or client.get_group(
            journal.get_action_editors_id(paper.number)
        ).members:
            raise ValueError(f'Paper {head} is already assigned.')


def wait_for_assignment(client, journal, head, tail, *, timeout=60, require_assigned_state=False):
    """Edge persistence precedes native callback completion."""
    deadline = time.monotonic() + timeout
    while True:
        paper = client.get_note(head)
        members = client.get_group(journal.get_action_editors_id(paper.number)).members
        if (tail in members and value(paper, 'assigned_action_editor') == tail
                and (not require_assigned_state or value(paper, 'venueid') == journal.assigned_AE_venue_id)):
            return
        if time.monotonic() >= deadline:
            raise ValueError(f'Assignment callback did not settle for {head}; inspect before retrying.')
        time.sleep(1)


def operate(client, journal, path, action, *, confirm=False):
    record, config = load_run(client, journal, path)
    status = value(config, 'status') if config else (
        'Initialized' if record['phase'] == 'prepared' else
        'Deployed' if record['phase'] == 'deployed' else 'Complete')
    if action == 'inspect':
        pairs = proposal(client, journal, record)
        report = {'config_id': config.id if config else None, 'status': status, 'phase': record['phase'],
                  'assignments': pairs, 'returning_assignments': record.get('returning_assignments', []),
                  'deployable': False}
        if config and (matcher_error := value(config, 'error_message')):
            report['error_message'] = matcher_error
        record.pop('inspected_proposal', None)
        if status == 'Complete' and record['phase'] in ('prepared', 'running'):
            try:
                validate_pool(client, journal, record)
                validate_proposal(client, journal, record, pairs)
            except ValueError as error:
                report['reason'] = str(error)
            else:
                record['inspected_proposal'] = fingerprint(pairs)
                report['deployable'] = True
        save_record(path, record)
        return report
    if not confirm:
        raise ValueError(f'{action} requires --confirm.')
    if action == 'run':
        if record['phase'] != 'prepared' or status != 'Initialized':
            raise ValueError('Run requires a prepared, Initialized configuration.')
        validate_pool(client, journal, record)
        fixed = [tuple(pair) for pair in record.get('returning_assignments', [])]
        if fixed:
            validate_proposal(client, journal, {**record, 'paper_ids': [h for h, _ in fixed]}, fixed)
        record['phase'] = 'running'
        save_record(path, record)
        if config:
            try:
                response = client.session.post(client.baseurl + '/match', headers=client.headers,
                                               json={'configNoteId': config.id}, timeout=30)
                response.raise_for_status()
            except RequestException as error:
                raise RuntimeError(
                    f'Matcher request failed for OpenReview configuration {config.id}. '
                    'Run inspect with the same record before starting another batch.'
                ) from error
    elif action == 'deploy':
        if status != 'Complete' or record['phase'] not in ('prepared', 'running'):
            raise ValueError('Deploy requires Complete status and an undeployed run.')
        validate_pool(client, journal, record)
        pairs = proposal(client, journal, record)
        validate_proposal(client, journal, record, pairs)
        if record.get('inspected_proposal') != fingerprint(pairs):
            raise ValueError('Inspect the current proposal before deploying.')
        record['phase'] = 'deploying'
        save_record(path, record)
        # Use the checked native invitation directly. There is no overwrite,
        # unassignment, or automatic retry after a partial deployment.
        for head, tail in pairs:
            validate_proposal(client, journal, {**record, 'paper_ids': [head]}, [(head, tail)])
            returning = head in dict(record.get('returning_assignments', []))
            if returning:
                # The native callback advances Assigning AE to Assigned AE,
                # but does not advance Submitted. Promote only after approval,
                # after the ordinary matcher has finished, immediately before
                # this direct assignment. Failure leaves a non-retriable record.
                client.post_note_edit(
                    invitation=journal.get_meta_invitation_id(), signatures=[journal.venue_id],
                    note=openreview.api.Note(id=head, content={
                        'venue': {'value': f'{journal.short_name} Assigning AE'},
                        'venueid': {'value': journal.assigning_AE_venue_id}}), await_process=True)
                validate_proposal(client, journal, {**record, 'paper_ids': [head]}, [(head, tail)],
                                  returning_state=journal.assigning_AE_venue_id)
            client.post_edge(openreview.api.Edge(invitation=journal.get_ae_assignment_id(),
                             signatures=[journal.get_editors_in_chief_id()],
                             head=head, tail=tail, weight=1))
            wait_for_assignment(client, journal, head, tail, require_assigned_state=returning)
        if config:
            config.content['status'] = {'value': 'Deployed'}
            client.post_note_edit(invitation=journal.get_ae_assignment_configuration_id(),
                                  signatures=[journal.venue_id],
                                  note=openreview.api.Note(id=config.id, content=config.content),
                                  await_process=True)
        record['phase'] = 'deployed'
        save_record(path, record)
    return record


def main(argv=None):
    parser = argparse.ArgumentParser(prog='papers.py ae_matching', description=__doc__, epilog=AUTH_HELP,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--base-url', required=True)
    parser.add_argument('--request-id', required=True)
    parser.add_argument('--record', type=Path, required=True)
    commands = parser.add_subparsers(dest='action', required=True)
    for action in ('prepare', 'run', 'inspect', 'deploy'):
        command = commands.add_parser(action)
        if action == 'prepare':
            command.add_argument('--label', required=True)
            command.add_argument('--expected-paper-id', action='append',
                                 help='Repeat to require this exact whole queue before preparation writes.')
        if action != 'inspect':
            command.add_argument('--confirm', action='store_true')
    args = parser.parse_args(argv)
    client = connect(args.base_url)
    journal = openreview.journal.JournalRequest.get_journal(client, args.request_id)
    require_role(client, journal.venue_id, ('eic',))
    if args.action == 'prepare':
        result = prepare(client, journal, args.record, args.label, confirm=args.confirm,
                         expected_paper_ids=args.expected_paper_id)
    else:
        result = operate(client, journal, args.record, args.action,
                         confirm=getattr(args, 'confirm', False))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
