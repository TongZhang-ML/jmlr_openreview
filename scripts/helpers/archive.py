"""Preview and explicitly confirm Journal's native completed-assignment archive."""
import argparse
from collections import Counter
import copy
import hashlib
import json
from pathlib import Path

import openreview

from .auth import AUTH_HELP, connect, save_record, value


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(',', ':'))


def fingerprint(data):
    return hashlib.sha256(canonical(data).encode()).hexdigest()


def require_eic(client, journal):
    if journal.venue_id != 'JMLR' or journal.get_author_submission_id() != 'JMLR/-/Submission':
        raise ValueError('This archive command supports JMLR only.')
    profile = getattr(client, 'profile', None)
    if not profile or not client.get_groups(id=journal.get_editors_in_chief_id(), member=profile.id):
        raise ValueError('An authenticated JMLR Editor-in-Chief is required.')


def invitations(journal):
    assignments = {journal.get_ae_assignment_id(): journal.get_ae_assignment_id(archived=True),
                   journal.get_reviewer_assignment_id(): journal.get_reviewer_assignment_id(archived=True)}
    cleanup = [journal.get_ae_affinity_score_id(), journal.get_ae_recommendation_id(),
               journal.get_ae_conflict_id(), journal.get_ae_aggregate_score_id(),
               journal.get_ae_resubmission_score_id(), journal.get_reviewer_affinity_score_id(),
               journal.get_reviewer_conflict_id(), journal.get_reviewer_invite_assignment_id()]
    if journal.get_tracks():
        cleanup.append(journal.get_ae_track_score_id())
    return assignments, cleanup


def paper_state(paper):
    return dict(id=paper.id, number=paper.number, domain=paper.domain, forum=paper.forum,
                venueid=value(paper, 'venueid'), tmdate=paper.tmdate,
                readers=paper.readers, nonreaders=paper.nonreaders, writers=paper.writers)


def rows(client, invitation, **filters):
    return sorted((edge.to_json() for edge in client.get_all_edges(invitation=invitation, **filters)
                   if not edge.ddate), key=lambda edge: edge['id'])


def snapshot(client, journal):
    assignments, cleanup = invitations(journal)
    terminal = {journal.accepted_venue_id, journal.rejected_venue_id, journal.desk_rejected_venue_id,
                journal.withdrawn_venue_id, journal.retracted_venue_id}
    papers = {}
    for paper in client.get_all_notes(invitation=journal.get_author_submission_id(), domain=journal.venue_id):
        if value(paper, 'venueid') not in terminal:
            continue
        if paper.domain != journal.venue_id or paper.forum != paper.id:
            raise ValueError('Unexpected terminal submission identity.')
        papers[paper.id] = paper_state(paper)
    edges = {inv: [e for e in rows(client, inv, domain=journal.venue_id) if e['head'] in papers]
             for inv in [*assignments, *cleanup, *assignments.values()]}
    affected = {e['head'] for inv in [*assignments, *cleanup] for e in edges[inv]}
    edges = {inv: [e for e in entries if e['head'] in affected] for inv, entries in edges.items()}
    for source, destination in assignments.items():
        current = [(e['head'], e['tail']) for e in edges[source]]
        archived = {(e['head'], e['tail']) for e in edges[destination]}
        if len(set(current)) != len(current) or set(current) & archived:
            raise ValueError('Ambiguous/already-copied current assignments; reconcile manually before archiving.')
    return {'papers': sorted((papers[id] for id in affected), key=lambda p: p['number']), 'edges': edges}


def summary(record):
    ae, reviewer = record['assignment_invitations']
    papers = []
    for paper in record['snapshot']['papers']:
        by_invitation = {inv: [e for e in edges if e['head'] == paper['id']]
                         for inv, edges in record['snapshot']['edges'].items()}
        papers.append(dict(id=paper['id'], number=paper['number'], state=paper['venueid'],
            action_editors=[e['tail'] for e in by_invitation[ae]],
            reviewer_assignments=len(by_invitation[reviewer]),
            cleanup_edges=sum(len(by_invitation[inv]) for inv in record['cleanup_invitations'])))
    return {'phase': record['phase'], 'papers': papers, 'fingerprint': record['fingerprint']}


def preview(client, journal, path):
    require_eic(client, journal)
    if Path(path).exists():
        raise ValueError('Record already exists; use a new path for a new preview.')
    assignments, cleanup = invitations(journal)
    data = snapshot(client, journal)
    record = dict(version=1, base_url=client.baseurl.rstrip('/'), request_id=journal.request_form_id,
                  venue_id=journal.venue_id, phase='preview', snapshot=data,
                  assignment_invitations=assignments, cleanup_invitations=cleanup,
                  fingerprint=fingerprint(data))
    save_record(path, record, create=True)
    return summary(record)


def archived_identity(edge):
    return tuple(edge.get(key) for key in ('head', 'tail', 'cdate', 'weight', 'label'))


class ReviewedClient:
    """Only the native archive's reviewed edge operations are exposed."""

    def __init__(self, client, journal, record):
        self.client, self.journal = client, journal
        self.data = record['snapshot']
        self.papers = {paper['id']: paper for paper in self.data['papers']}
        self.assignments = record['assignment_invitations']
        self.cleanup = record['cleanup_invitations']
        self.copied = set()

    def unchanged_paper(self, head):
        if head not in self.papers or paper_state(self.client.get_note(head)) != self.papers[head]:
            raise ValueError('Reviewed paper changed; inspect partial state before proceeding.')

    def get_all_notes(self, *, invitation):
        if invitation != self.journal.get_author_submission_id():
            raise ValueError('Unexpected native archive note query.')
        return [openreview.api.Note(id=p['id'], content={'venueid': {'value': p['venueid']}})
                for p in self.papers.values()]

    def get_grouped_edges(self, *, invitation, groupby, domain):
        if invitation not in self.assignments or groupby != 'head' or domain != self.journal.venue_id:
            raise ValueError('Unexpected native archive assignment query.')
        return [{'id': {'head': head}, 'values': copy.deepcopy([
            e for e in self.data['edges'][invitation] if e['head'] == head])} for head in self.papers]

    def post_edge(self, edge):
        destinations = {dest: source for source, dest in self.assignments.items()}
        if edge.invitation not in destinations:
            raise ValueError('Native archive attempted an unexpected edge post.')
        self.unchanged_paper(edge.head)
        source = destinations[edge.invitation]
        expected = [e for e in self.data['edges'][source] if e['head'] == edge.head and e['tail'] == edge.tail]
        if (len(expected) != 1 or archived_identity(edge.to_json()) != archived_identity(expected[0])
                or expected[0]['id'] in self.copied):
            raise ValueError('Archive copy differs from the reviewed assignment.')
        if rows(self.client, source, head=edge.head, tail=edge.tail) != expected:
            raise ValueError('Current assignment changed before archive copy.')
        if rows(self.client, edge.invitation, head=edge.head, tail=edge.tail):
            raise ValueError('Archive destination changed; do not overwrite history.')
        result = self.client.post_edge(edge)
        actual = rows(self.client, edge.invitation, head=edge.head, tail=edge.tail)
        if len(actual) != 1 or archived_identity(actual[0]) != archived_identity(expected[0]):
            raise ValueError('Archive copy readback failed; current assignment was not removed.')
        self.copied.add(expected[0]['id'])
        return result

    def delete_edges(self, *, invitation, head, tail=None, soft_delete=False):
        if invitation not in [*self.assignments, *self.cleanup] or not soft_delete:
            raise ValueError('Only reviewed native soft deletions are permitted.')
        self.unchanged_paper(head)
        expected = [e for e in self.data['edges'][invitation]
                    if e['head'] == head and (tail is None or e['tail'] == tail)]
        for edge in expected:
            if invitation in self.assignments and edge['id'] not in self.copied:
                raise ValueError('Cannot remove an assignment before verifying its archived copy.')
            if rows(self.client, invitation, id=edge['id']) != [edge]:
                raise ValueError('Reviewed edge changed before soft deletion.')
            self.client.delete_edges(invitation=invitation, id=edge['id'], head=head,
                                     tail=edge['tail'], soft_delete=True)
            if rows(self.client, invitation, id=edge['id']):
                raise ValueError('Soft deletion readback failed; inspect before retrying.')

    def verify(self):
        for head in self.papers:
            self.unchanged_paper(head)
            for invitation in [*self.assignments, *self.cleanup]:
                if rows(self.client, invitation, head=head):
                    raise ValueError('Current/cleanup edges remain; inspect partial archive.')
            for source, destination in self.assignments.items():
                actual = rows(self.client, destination, head=head)
                existing = [e for e in self.data['edges'][destination] if e['head'] == head]
                copies = [e for e in self.data['edges'][source] if e['head'] == head]
                if (any(e not in actual for e in existing)
                        or Counter(map(archived_identity, actual)) != Counter(map(archived_identity, existing + copies))):
                    raise ValueError('Archived history readback differs from reviewed assignments.')


def apply(client, journal, path, *, confirm=False):
    if not confirm:
        raise ValueError('Archiving requires --confirm after reviewing the saved preview.')
    require_eic(client, journal)
    record = json.loads(Path(path).read_text())
    if (record.get('version') != 1 or record.get('phase') != 'preview'
            or (record['base_url'], record['request_id'], record['venue_id']) != (
                client.baseurl.rstrip('/'), journal.request_form_id, journal.venue_id)):
        raise ValueError('Only a fresh preview for this exact API/request/venue may be applied.')
    assignments, cleanup = invitations(journal)
    if record['assignment_invitations'] != assignments or record['cleanup_invitations'] != cleanup:
        raise ValueError('Native archive invitations changed; make a new reviewed preview.')
    if (record['fingerprint'] != fingerprint(record['snapshot'])
            or record['snapshot'] != snapshot(client, journal)):
        raise ValueError('Archive preview is stale or changed; no writes made.')
    guarded = ReviewedClient(client, journal, record)
    native = copy.copy(journal)
    native.client = guarded
    record['phase'] = 'archiving'
    save_record(path, record)
    try:
        if guarded.papers:
            native.archive_assignments()
        guarded.verify()
        record['phase'] = 'complete'
    except Exception as error:
        record.update(phase='failed', error_type=type(error).__name__)
        save_record(path, record)
        raise
    save_record(path, record)
    return summary(record)


def main(argv=None):
    parser = argparse.ArgumentParser(prog='papers.py archive', description=__doc__, epilog=AUTH_HELP,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--base-url', required=True)
    parser.add_argument('--request-id', required=True)
    parser.add_argument('--record', type=Path, required=True)
    commands = parser.add_subparsers(dest='action', required=True)
    commands.add_parser('preview')
    commands.add_parser('apply').add_argument('--confirm', action='store_true')
    args = parser.parse_args(argv)
    if args.action == 'apply' and not args.confirm:
        parser.error('apply requires --confirm after reviewing the preview')
    client = connect(args.base_url)
    journal = openreview.journal.JournalRequest.get_journal(client, args.request_id)
    result = preview(client, journal, args.record) if args.action == 'preview' else apply(
        client, journal, args.record, confirm=args.confirm)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
