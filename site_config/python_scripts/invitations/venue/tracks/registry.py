# JMLR delta: Journal has no ordered managed-track registry.
import json
import re

TRACKS_GROUP_ID = 'JMLR/Tracks'
REGULAR_TRACK_ID = 'Regular'
PREVIOUS_TRACK = 'Previous track'
TRACK_ID_RE = re.compile(r'^[A-Za-z][A-Za-z0-9_]{0,63}$')


def track_records_from_value(value):
    records = json.loads(value or '[]')
    if not isinstance(records, list):
        raise openreview.OpenReviewException('Track registry must be an ordered list.')
    return records


def track_records_from_group(group):
    value = (group.content or {}).get('tracks', {}).get('value', '[]')
    return track_records_from_value(value)


def validate_track_records(records, previous=None):
    seen = set()
    normalized = []
    for record in records:
        if not isinstance(record, dict):
            raise openreview.OpenReviewException('Every track must be an object.')
        track_id = str(record.get('id') or '').strip()
        name = str(record.get('name') or '').strip()
        is_open = record.get('open')
        if track_id == REGULAR_TRACK_ID:
            raise openreview.OpenReviewException('Regular is permanent and is not a managed track.')
        if not TRACK_ID_RE.fullmatch(track_id):
            raise openreview.OpenReviewException(f'Invalid track identifier: {track_id}.')
        if track_id in seen:
            raise openreview.OpenReviewException(f'Duplicate track identifier: {track_id}.')
        if not name:
            raise openreview.OpenReviewException(f'Track {track_id} requires a display name.')
        if not isinstance(is_open, bool):
            raise openreview.OpenReviewException(
                f'Track {track_id} requires a boolean open state.'
            )
        seen.add(track_id)
        normalized.append({
            'id': track_id,
            'name': name,
            'open': is_open,
        })
    previous_ids = {record['id'] for record in (previous or [])}
    if not previous_ids.issubset(seen):
        missing = ', '.join(sorted(previous_ids - seen))
        raise openreview.OpenReviewException(
            f'Tracks cannot be deleted; close them instead: {missing}.'
        )
    return normalized


def open_track_ids(records):
    return [REGULAR_TRACK_ID] + [record['id'] for record in records if record['open']]


def submission_track_ids(records):
    return open_track_ids(records) + [PREVIOUS_TRACK]


def load_track_records(client):
    return validate_track_records(track_records_from_group(client.get_group(TRACKS_GROUP_ID)))


def refresh_track_surfaces(client, journal, records):
    """Refresh the submission choices from the manual track state."""
    submission = client.get_invitation(journal.get_author_submission_id())
    submission.edit['note']['content']['track_id']['value']['param']['enum'] = submission_track_ids(records)
    client.post_invitation_edit(
        invitations=journal.get_meta_invitation_id(),
        signatures=[journal.venue_id],
        invitation=submission,
        replacement=True,
        await_process=True,
    )
