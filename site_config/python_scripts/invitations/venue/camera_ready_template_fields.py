import datetime
from urllib.parse import parse_qs, urlparse


def _camera_ready_content_value(note, field_name, default=None):
    return (getattr(note, 'content', {}) or {}).get(field_name, {}).get('value', default)


def _timestamp(note):
    return getattr(note, 'tcdate', None) or getattr(note, 'cdate', None)


def _month_year(timestamp_millis):
    value = datetime.datetime.fromtimestamp(
        timestamp_millis / 1000.0, datetime.timezone.utc
    )
    return f'{value.month}/{value.year % 100:02d}'


def get_jmlr_submission_dates(client, journal, submission, accepted_decision):
    """Return the first-submission, current-round, and final-acceptance dates."""
    seen = {submission.id}
    current = submission
    previous_field = f'previous_{journal.short_name}_submission_url'

    while True:
        previous_url = _camera_ready_content_value(current, previous_field)
        if not previous_url:
            break
        # Publication metadata requires one unambiguous forum id. Other query
        # parameters, including noteId, may appear in any order.
        ids = parse_qs(urlparse(previous_url).query, keep_blank_values=True).get('id', [])
        if len(ids) != 1 or not ids[0].strip() or ids[0] in seen:
            raise ValueError(f'Invalid or cyclic previous submission link on {current.id}.')
        previous_id = ids[0]
        try:
            previous = client.get_note(previous_id)
        except Exception as error:
            raise RuntimeError(
                f'Cannot retrieve previous submission {previous_id} linked from {current.id}.'
            ) from error
        if (previous is None or previous.id != previous_id
                or previous.forum != previous.id or previous.domain != submission.domain):
            raise ValueError(f'Could not resolve previous submission {previous_id} on {current.id}.')
        seen.add(previous_id)
        current = previous

    return {
        'submitted': _month_year(_timestamp(current)),
        'revised': _month_year(_timestamp(submission)),
        'accepted': _month_year(_timestamp(accepted_decision)),
    }


def _publication_fields(client, journal, submission, accepted_decision):
    dates = get_jmlr_submission_dates(client, journal, submission, accepted_decision)
    accepted = datetime.datetime.fromtimestamp(_timestamp(accepted_decision) / 1000, datetime.timezone.utc)
    year = accepted.year + (1 if accepted.month == 12 else 0)
    publication_month = datetime.date(year, accepted.month % 12 + 1, 1)
    submission_number_padded = f'{submission.number % 100000:05d}'
    publication_id = f'{publication_month.year % 100:02d}-{submission_number_padded}'
    volume = (publication_month.year % 100) + 1
    metadata = {
        'submitted': dates['submitted'],
        'revised': dates['revised'],
        'accepted': dates['accepted'],
        'id': publication_id,
        'public_urls': {
            'abstract': f'https://www.jmlr.org/papers/v{volume}/{publication_id}.html'
        },
    }

    return metadata, accepted.year, publication_month, volume


def get_jmlr_publication_metadata(client, journal, submission, accepted_decision):
    metadata, *_ = _publication_fields(client, journal, submission, accepted_decision)
    return metadata


def get_latest_accepted_decision(client, journal, submission):
    """Return the most recent accepted AE decision for the current round."""
    decisions = [
        decision for decision in client.get_notes(
            invitation=journal.get_ae_decision_id(number=submission.number)
        )
        if (decision.content or {}).get('recommendation', {}).get('value')
        in ('Accept as is', 'Accept with minor revision')
    ]
    return max(decisions, key=_timestamp) if decisions else None


def _camera_ready_latex_name(name):
    """Treat profile and submission names as literal text in the LaTeX heading."""
    if not isinstance(name, str) or not name.strip():
        raise ValueError('Camera-ready heading requires a nonempty display name.')
    escapes = {
        '\\': r'\textbackslash{}', '{': r'\{', '}': r'\}',
        '&': r'\&', '%': r'\%', '$': r'\$', '#': r'\#', '_': r'\_',
        '~': r'\textasciitilde{}', '^': r'\textasciicircum{}',
    }
    return ''.join(escapes.get(char, char) for char in ' '.join(name.split()))


def _camera_ready_editor(client, journal, submission):
    from openreview.tools import get_preferred_name

    group = client.get_group(journal.get_action_editors_id(number=submission.number))
    members = group.members or []
    if len(members) == 1:
        editor_id = members[0]
    else:
        editor_id = _camera_ready_content_value(submission, 'assigned_action_editor')
        if editor_id not in members:
            raise ValueError('Cannot identify the handling Action Editor for the camera-ready paper.')
    return get_preferred_name(client.get_profile(editor_id))


def get_camera_ready_template_fields(client, journal, submission, decision):
    metadata, accepted_year, publication_month, volume = _publication_fields(
        client, journal, submission, decision
    )
    published = f'{publication_month.month}/{publication_month.year % 100:02d}'
    submitted = metadata['submitted']
    revised = metadata['revised']
    accepted = metadata['accepted']
    publication_id = metadata['id']
    authors = _camera_ready_content_value(submission, 'authors')
    if not isinstance(authors, list) or not authors:
        raise ValueError('Camera-ready heading requires the accepted submission author names.')
    names = [_camera_ready_latex_name(name) for name in authors]
    author_line = names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1]
    editor = _camera_ready_editor(client, journal, submission)
    dates_block = (
        rf'\jmlrheading{{{volume}}}{{{publication_month.year}}}{{1-\pageref{{LastPage}}}}'
        rf'{{{submitted}; Revised {revised}}}{{{published}}}{{{publication_id}}}{{{author_line}}}'
        '\n'
        rf'\editor{{{_camera_ready_latex_name(editor)}}}'
    )

    return {
        'camera_ready_submitted': submitted,
        'camera_ready_revised': revised,
        'camera_ready_accepted': accepted,
        'camera_ready_accepted_year': accepted_year,
        'camera_ready_publication_year': publication_month.year,
        'camera_ready_published': published,
        'camera_ready_volume': volume,
        'camera_ready_editor': editor,
        'camera_ready_publication_id': publication_id,
        'camera_ready_public_url': metadata['public_urls']['abstract'],
        'camera_ready_dates_block': dates_block,
    }
