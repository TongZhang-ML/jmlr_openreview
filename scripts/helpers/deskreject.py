"""Preview and confirm EIC desk rejections through Journal's native workflow."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import time

import openreview

from .access import require_role
from .auth import AUTH_HELP, connect, save_record, value
from .screening import paper_snapshot


def fingerprint(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def read_csv(path):
    previous_limit = csv.field_size_limit(200001)
    try:
        return _read_csv(path)
    except csv.Error as error:
        raise ValueError('Invalid review CSV; each reason must be at most 200000 characters.') from error
    finally:
        csv.field_size_limit(previous_limit)


def _read_csv(path):
    with Path(path).open(newline='', encoding='utf-8-sig') as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ['id', 'reason']:
            raise ValueError('Use a CSV with exactly the columns id,reason.')
        rows = []
        for row in reader:
            if set(row) != {'id', 'reason'} or not all(isinstance(row[key], str) for key in row):
                raise ValueError('Every CSV row must have an ID and a reason column (which may be blank).')
            paper_id, reason = row['id'].strip(), row['reason'].strip()
            if not paper_id or len(reason) > 200000:
                raise ValueError('Every selected paper needs an ID; optional reasons may have at most 200000 characters.')
            if any(item['id'] == paper_id for item in rows):
                raise ValueError(f'Duplicate paper ID: {paper_id}.')
            rows.append({'id': paper_id, 'reason': reason})
    if not rows:
        raise ValueError('Select at least one paper. Remove rows you do not want to reject.')
    return rows


def check_journal(journal):
    if journal.venue_id != 'JMLR' or journal.get_author_submission_id() != 'JMLR/-/Submission':
        raise ValueError('The request must identify the JMLR journal.')


def snapshot(client, journal, selected):
    result = []
    for row in selected:
        item = paper_snapshot(client, journal.venue_id, row['id'])
        invitation_id = journal.get_desk_rejection_id(number=item['paper']['number'])
        invitation = client.get_invitation(invitation_id)
        now = int(time.time() * 1000)
        if (getattr(invitation, 'ddate', None)
                or getattr(invitation, 'expdate', None) is not None and invitation.expdate <= now
                or getattr(invitation, 'cdate', None) is not None and invitation.cdate > now):
            raise ValueError(f'Desk rejection is not currently open for paper {row["id"]}.')
        edit = invitation.edit
        if (edit.get('signatures') != [journal.get_editors_in_chief_id()]
                or edit.get('note', {}).get('forum') != row['id']
                or edit.get('note', {}).get('replyto') != row['id']):
            raise ValueError('Unexpected native desk-rejection invitation; inspect it before proceeding.')
        if client.get_all_notes(invitation=invitation_id, forum=row['id']):
            raise ValueError(f'Paper {row["id"]} already has a desk rejection.')
        result.append(dict(item, invitation=invitation.to_json(), reason=row['reason']))
    return result


def summary(record):
    return {'phase': record['phase'], 'fingerprint': record['fingerprint'],
            'papers': [{'id': item['paper']['id'], 'number': item['paper']['number'],
                        'title': item['paper']['content'].get('title', {}).get('value'),
                        'reason': item['reason']} for item in record['snapshot']]}


def preview(client, journal, request_id, csv_path, record_path, *, screening_record=None):
    check_journal(journal)
    require_role(client, journal.venue_id, ('eic',))
    if Path(record_path).exists():
        raise ValueError('Record already exists; choose a new record path.')
    if screening_record is None:
        raise ValueError('Provide the screening.json record from the batch you reviewed.')
    exported = json.loads(Path(screening_record).read_text())
    if exported.get('api_base_url') != client.baseurl or exported.get('venue') != journal.venue_id:
        raise ValueError('The screening export belongs to another API or venue.')
    papers = exported.get('papers')
    if not isinstance(papers, list) or any(not isinstance(item, dict) or not isinstance(item.get('paper'), dict)
                                          or not item['paper'].get('id') for item in papers):
        raise ValueError('Invalid screening export record.')
    by_id = {item['paper']['id']: item for item in papers}
    if len(by_id) != len(papers):
        raise ValueError('Duplicate paper IDs in screening export.')
    data = snapshot(client, journal, read_csv(csv_path))
    for item in data:
        original = by_id.get(item['paper']['id'])
        if original is None or any(original.get(key) != item[key]
                                   for key in ('paper', 'ae_group', 'assignments')):
            raise ValueError('A selected paper changed since screening or is absent from the export; download and review it again.')
    record = {'version': 1, 'phase': 'preview', 'api_base_url': client.baseurl,
              'request_id': request_id, 'venue': journal.venue_id, 'snapshot': data,
              'fingerprint': fingerprint(data)}
    save_record(record_path, record, create=True)
    return summary(record)


def apply(client, journal, request_id, record_path, *, confirm=False):
    if not confirm:
        raise ValueError('Applying desk rejections requires --confirm.')
    check_journal(journal)
    require_role(client, journal.venue_id, ('eic',))
    record = json.loads(Path(record_path).read_text())
    if (record.get('version') != 1 or record.get('phase') != 'preview'
            or record.get('api_base_url') != client.baseurl
            or record.get('request_id') != request_id or record.get('venue') != journal.venue_id):
        raise ValueError('Use an unused preview record for this exact API, request, and venue.')
    reviewed = record['snapshot']
    selected = [{'id': item['paper']['id'], 'reason': item['reason']} for item in reviewed]
    if (not selected or len({item['id'] for item in selected}) != len(selected)
            or any(not isinstance(item['reason'], str)
                   or len(item['reason']) > 200000 for item in selected)
            or fingerprint(reviewed) != record.get('fingerprint')
            or snapshot(client, journal, selected) != reviewed):
        raise ValueError('The reviewed batch changed; inspect the papers before making a new preview.')
    record['phase'] = 'applying'
    record['completed'] = []
    save_record(record_path, record)
    try:
        for row, expected in zip(selected, reviewed):
            require_role(client, journal.venue_id, ('eic',))
            if snapshot(client, journal, [row]) != [expected]:
                raise ValueError(f'Paper {row["id"]} changed after preview.')
            edit = client.post_note_edit(invitation=expected['invitation']['id'],
                signatures=[journal.get_editors_in_chief_id()],
                note=openreview.api.Note(content=(
                    {'desk_reject_comments': {'value': row['reason']}} if row['reason'].strip() else {})),
                await_process=True)
            if value(client.get_note(row['id']), 'venueid') != journal.desk_rejected_venue_id:
                raise ValueError('The native callback did not confirm desk rejection; inspect server state before retrying.')
            record['completed'].append({'id': row['id'], 'edit_id': edit['id']})
            save_record(record_path, record)
        record['phase'] = 'complete'
        save_record(record_path, record)
    except Exception as error:
        record['phase'] = 'failed'
        record['error_type'] = type(error).__name__
        save_record(record_path, record)
        raise
    return summary(record)


def main(argv=None):
    parser = argparse.ArgumentParser(prog='papers.py deskreject', description=__doc__, epilog=AUTH_HELP,
                                    formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--base-url', required=True)
    parser.add_argument('--request-id', required=True)
    parser.add_argument('--record', required=True, type=Path)
    commands = parser.add_subparsers(dest='action', required=True)
    preview_command = commands.add_parser('preview')
    preview_command.add_argument('--csv', required=True, type=Path)
    preview_command.add_argument('--screening-record', required=True, type=Path,
                                 help='screening.json from the downloaded batch you reviewed')
    commands.add_parser('apply').add_argument('--confirm', action='store_true')
    args = parser.parse_args(argv)
    if args.action == 'apply' and not args.confirm:
        parser.error('apply requires --confirm')
    client = connect(args.base_url)
    journal = openreview.journal.JournalRequest.get_journal(client, args.request_id)
    result = (preview(client, journal, args.request_id, args.csv, args.record,
                      screening_record=args.screening_record)
              if args.action == 'preview' else apply(client, journal, args.request_id,
                                                    args.record, confirm=args.confirm))
    print(json.dumps(result, indent=2))
