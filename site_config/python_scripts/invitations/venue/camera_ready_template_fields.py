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
    chain = [submission]
    seen = {submission.id}
    current = submission
    previous_field = f'previous_{journal.short_name}_submission_url'

    while True:
        previous_url = _camera_ready_content_value(current, previous_field)
        if not previous_url:
            break
        # Match native Journal URL parsing, including copied noteId suffixes
        # and query parameters before id.
        previous_id = parse_qs(urlparse(previous_url).query).get('id', [None])[0]
        if not previous_id or previous_id in seen:
            break
        try:
            previous = client.get_note(previous_id)
        except Exception as error:
            print(f'Could not resolve previous submission for camera-ready dates: {error}')
            break
        chain.append(previous)
        seen.add(previous_id)
        current = previous

    return {
        'submitted': _month_year(_timestamp(chain[-1])),
        'revised': _month_year(_timestamp(submission)),
        'accepted': _month_year(_timestamp(accepted_decision)),
    }


def get_jmlr_publication_metadata(client, journal, submission, accepted_decision):
    """Return the canonical paper-specific metadata shared by all three roles."""
    dates = get_jmlr_submission_dates(
        client, journal, submission, accepted_decision
    )
    accepted_timestamp = _timestamp(accepted_decision)
    accepted_date = datetime.datetime.fromtimestamp(
        accepted_timestamp / 1000.0, datetime.timezone.utc
    )
    accepted_year = accepted_date.year
    accepted_year_short = f'{accepted_year % 100:02d}'
    submission_number_padded = f'{submission.number % 100000:05d}'
    publication_id = f'{accepted_year_short}-{submission_number_padded}'
    volume = (accepted_year % 100) + 1
    return {
        'submitted': dates['submitted'],
        'revised': dates['revised'],
        'accepted': dates['accepted'],
        'id': publication_id,
        'public_urls': {
            'abstract': f'https://www.jmlr.org/papers/v{volume}/{publication_id}.html'
        },
    }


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


def get_camera_ready_template_fields(client, journal, submission, decision):
    metadata = get_jmlr_publication_metadata(
        client, journal, submission, decision
    )
    accepted_timestamp = _timestamp(decision)
    accepted_date = datetime.datetime.fromtimestamp(
        accepted_timestamp / 1000.0, datetime.timezone.utc
    )
    submitted = metadata['submitted']
    revised = metadata['revised']
    accepted = metadata['accepted']
    accepted_year = accepted_date.year
    publication_id = metadata['id']
    dates_block = (
        '\\jmlropenreviewdates{\n'
        f'  submitted = {{{submitted}}},\n'
        f'  revised = {{{revised}}},\n'
        f'  accepted = {{{accepted}}},\n'
        f'  paperid = {{{publication_id}}}\n'
        '}'
    )

    return {
        'camera_ready_submitted': submitted,
        'camera_ready_revised': revised,
        'camera_ready_accepted': accepted,
        'camera_ready_accepted_year': accepted_year,
        'camera_ready_volume': (accepted_year % 100) + 1,
        'camera_ready_publication_id': publication_id,
        'camera_ready_public_url': metadata['public_urls']['abstract'],
        'camera_ready_dates_block': dates_block,
    }
