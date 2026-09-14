"""List and export accepted JMLR papers using a PE or EIC account."""

import argparse
import datetime
import json
import os
from pathlib import Path
from urllib.parse import urlparse

from .auth import AUTH_HELP, connect, value
from .access import require_role


def utc_date(text):
    """Parse a YYYY-MM-DD boundary at midnight UTC into API milliseconds."""
    try:
        date = datetime.date.fromisoformat(text)
        if date.isoformat() != text:
            raise ValueError
    except ValueError as error:
        raise argparse.ArgumentTypeError('Use a valid YYYY-MM-DD date.') from error
    return int(datetime.datetime.combine(date, datetime.time(), datetime.timezone.utc).timestamp() * 1000)


def acceptance_time(paper):
    timestamp = getattr(paper, 'pdate', None)
    return datetime.datetime.fromtimestamp(timestamp / 1000, datetime.timezone.utc).isoformat() if timestamp is not None else None


def accepted_papers(client, venue, *, since=None, until=None):
    if since is not None and until is not None and since >= until:
        raise ValueError('--since must be earlier than --until (exclusive).')
    papers = client.get_all_notes(invitation=f'{venue}/-/Submission',
                                  content={'venueid': venue}, domain=venue)
    selected = []
    for paper in papers:
        timestamp = getattr(paper, 'pdate', None)
        if since is not None or until is not None:
            if timestamp is None:
                raise ValueError(f'Paper {paper.id} has no final acceptance timestamp; contact an EIC.')
            if since is not None and timestamp < since:
                continue
            if until is not None and timestamp >= until:
                continue
        selected.append(paper)
    return sorted(selected, key=lambda note: note.number)


def download(client, venue, paper_id, output):
    paper = client.get_note(paper_id)
    if (paper.domain != venue or f'{venue}/-/Submission' not in paper.invitations
            or value(paper, 'venueid') != venue):
        raise ValueError('Only a currently accepted paper from this journal can be exported.')
    edges = client.get_edges(invitation=f'{venue}/-/Publication_Metadata', head=paper.id, tail=venue)
    if len(edges) != 1:
        raise ValueError('Publication metadata is missing or ambiguous; contact an EIC.')
    metadata = json.loads(edges[0].label)
    if not isinstance(metadata, dict) or not all(key in metadata for key in
                                               ('id', 'submitted', 'revised', 'accepted', 'public_urls')):
        raise ValueError('Publication metadata is incomplete; contact an EIC.')
    # File names never come from author-controlled titles, paths, or edge labels.
    if not isinstance(paper.number, int) or paper.number < 1:
        raise ValueError('Invalid paper number.')
    folder = Path(output) / f'paper-{paper.number}'
    if folder.exists():
        raise ValueError('Export directory already exists; choose a new output directory.')
    if not value(paper, 'pdf'):
        raise ValueError('Accepted paper has no visible final PDF.')
    files = {'paper.pdf': client.get_attachment(field_name='pdf', id=paper.id)}
    supplement = value(paper, 'supplementary_material')
    if supplement:
        attachment = client.get_attachment(field_name='supplementary_material', id=paper.id)
        extension = Path(urlparse(supplement).path).suffix.lower()
        if extension not in ('.pdf', '.zip'):
            extension = '.pdf' if attachment.startswith(b'%PDF-') else (
                '.zip' if attachment.startswith((b'PK\x03\x04', b'PK\x05\x06', b'PK\x07\x08')) else '')
        if extension not in ('.pdf', '.zip'):
            raise ValueError('Supplement is not a recognized PDF or ZIP attachment.')
        files['supplement' + extension] = attachment
    latest = client.get_note(paper.id)
    if value(latest, 'venueid') != venue or latest.tmdate != paper.tmdate:
        raise ValueError('Paper changed during download; retry after inspecting its current state.')
    payload = dict(metadata, forum_id=paper.id, number=paper.number,
                   title=value(paper, 'title'), abstract=value(paper, 'abstract'),
                   authors=value(paper, 'authors'), authorids=value(paper, 'authorids'),
                   track=value(paper, 'track'), code=value(paper, 'code'),
                   api_base_url=client.baseurl, source_modified=paper.tmdate)
    files['publication.json'] = (json.dumps(payload, indent=2) + '\n').encode()
    folder.parent.mkdir(parents=True, exist_ok=True)
    folder.mkdir(mode=0o700)
    for name, data in files.items():
        fd = os.open(folder / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
    return {'paper_id': paper.id, 'directory': str(folder), 'files': sorted(files)}


def main(argv=None):
    parser = argparse.ArgumentParser(prog='papers.py production', description=__doc__, epilog=AUTH_HELP,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--base-url', required=True)
    parser.add_argument('--venue', default='JMLR')
    commands = parser.add_subparsers(dest='action', required=True)
    listing = commands.add_parser('list')
    listing.add_argument('--since', type=utc_date, help='Final acceptance on/after YYYY-MM-DD (UTC)')
    listing.add_argument('--until', type=utc_date, help='Final acceptance before YYYY-MM-DD (UTC)')
    export = commands.add_parser('download')
    export.add_argument('--paper-id', required=True)
    export.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    if args.action == 'list' and args.since is not None and args.until is not None and args.since >= args.until:
        parser.error('--since must be earlier than --until (exclusive).')
    client = connect(args.base_url)
    require_role(client, args.venue, ('pe', 'eic'))
    if args.action == 'list':
        result = [{'id': paper.id, 'number': paper.number, 'title': value(paper, 'title'),
                   'track': value(paper, 'track'), 'accepted_at': acceptance_time(paper)}
                  for paper in accepted_papers(client, args.venue, since=args.since, until=args.until)]
    else:
        result = download(client, args.venue, args.paper_id, args.output)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
