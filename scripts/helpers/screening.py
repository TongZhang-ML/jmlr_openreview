"""List and download unassigned JMLR submissions for EIC screening."""

import argparse
import csv
import datetime
import io
import json
import os
from pathlib import Path

from .access import require_role
from .auth import AUTH_HELP, connect, value


def utc_date(text):
    try:
        date = datetime.date.fromisoformat(text)
        if date.isoformat() != text:
            raise ValueError
    except ValueError as error:
        raise argparse.ArgumentTypeError('Use a valid YYYY-MM-DD date.') from error
    return int(datetime.datetime.combine(date, datetime.time(), datetime.timezone.utc).timestamp() * 1000)


def paper_snapshot(client, venue, paper_id):
    """Check both assignment representations; API permissions remain authoritative."""
    paper = client.get_note(paper_id)
    if (getattr(paper, 'ddate', None) or paper.domain != venue or paper.forum != paper.id
            or f'{venue}/-/Submission' not in paper.invitations
            or value(paper, 'venueid') not in (f'{venue}/Submitted', f'{venue}/Assigning_AE')
            or not isinstance(paper.number, int) or paper.number < 1):
        raise ValueError(f'Paper {paper_id} is not an unassigned submission.')
    group = client.get_group(f'{venue}/Paper{paper.number}/Action_Editors')
    edges = [edge.to_json() for edge in client.get_all_edges(
        invitation=f'{venue}/Action_Editors/-/Assignment', head=paper.id)
             if not getattr(edge, 'ddate', None)]
    if group.members or edges:
        raise ValueError(f'Paper {paper_id} already has an Action Editor.')
    # SDK write serialization omits server-maintained identity and timestamps.
    data = paper.to_json()
    data.update({key: getattr(paper, key, None) for key in
                 ('number', 'domain', 'cdate', 'tcdate', 'mdate', 'tmdate', 'ddate')})
    return {'paper': data, 'ae_group': group.to_json(), 'assignments': edges}


def eligible(client, venue, *, since=None, until=None):
    require_role(client, venue, ('eic',))
    if since is not None and until is not None and since >= until:
        raise ValueError('--since must be earlier than --until (exclusive).')
    result = []
    for paper in client.get_all_notes(invitation=f'{venue}/-/Submission', domain=venue):
        if value(paper, 'venueid') not in (f'{venue}/Submitted', f'{venue}/Assigning_AE'):
            continue
        timestamp = getattr(paper, 'cdate', None)
        if since is not None or until is not None:
            if timestamp is None:
                raise ValueError(f'Paper {paper.id} has no submission timestamp.')
            if since is not None and timestamp < since or until is not None and timestamp >= until:
                continue
        # An assignment may exist briefly before the status callback finishes.
        group = client.get_group(f'{venue}/Paper{paper.number}/Action_Editors')
        edges = client.get_all_edges(invitation=f'{venue}/Action_Editors/-/Assignment', head=paper.id)
        if group.members or any(not getattr(edge, 'ddate', None) for edge in edges):
            continue
        result.append(paper_snapshot(client, venue, paper.id))
    return sorted(result, key=lambda item: item['paper']['number'])


def listing(snapshots):
    return [{'id': item['paper']['id'], 'number': item['paper']['number'],
             'title': item['paper']['content'].get('title', {}).get('value'),
             'track': item['paper']['content'].get('track', {}).get('value'),
             'submitted_at': item['paper'].get('cdate')} for item in snapshots]


def download(client, venue, output, *, since=None, until=None):
    output = Path(output)
    if output.exists() or output.is_symlink():
        raise ValueError('Output already exists; choose a new directory.')
    snapshots = eligible(client, venue, since=since, until=until)
    files = {}
    for snapshot in snapshots:
        paper = snapshot['paper']
        if not paper['content'].get('pdf', {}).get('value'):
            raise ValueError(f'Paper {paper["id"]} has no visible PDF.')
        files[f'paper-{paper["number"]}.pdf'] = client.get_attachment(id=paper['id'], field_name='pdf')
    if eligible(client, venue, since=since, until=until) != snapshots:
        raise ValueError('The screening batch changed during download; inspect it and retry.')
    table = io.StringIO(newline='')
    writer = csv.writer(table)
    writer.writerow(('id', 'reason'))
    writer.writerows((item['paper']['id'], '') for item in snapshots)
    files['review.csv'] = table.getvalue().encode()
    files['screening.json'] = (json.dumps({'api_base_url': client.baseurl, 'venue': venue,
        'papers': snapshots}, indent=2) + '\n').encode()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.mkdir(mode=0o700)
    for name, data in files.items():
        fd = os.open(output / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
    return {'directory': str(output), 'papers': listing(snapshots), 'files': sorted(files)}


def main(argv=None):
    parser = argparse.ArgumentParser(prog='papers.py screening', description=__doc__, epilog=AUTH_HELP,
                                    formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--base-url', required=True)
    parser.add_argument('--venue', default='JMLR')
    commands = parser.add_subparsers(dest='action', required=True)
    for action in ('list', 'download'):
        command = commands.add_parser(action)
        command.add_argument('--since', type=utc_date, help='Submitted on/after YYYY-MM-DD (UTC)')
        command.add_argument('--until', type=utc_date, help='Submitted before YYYY-MM-DD (UTC)')
        if action == 'download':
            command.add_argument('--output', required=True, type=Path)
    args = parser.parse_args(argv)
    if args.since is not None and args.until is not None and args.since >= args.until:
        parser.error('--since must be earlier than --until (exclusive).')
    client = connect(args.base_url)
    result = (listing(eligible(client, args.venue, since=args.since, until=args.until))
              if args.action == 'list' else download(client, args.venue, args.output,
                                                   since=args.since, until=args.until))
    print(json.dumps(result, indent=2))
