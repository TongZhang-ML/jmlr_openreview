"""Resolve one validated previous JMLR submission from its forum URL."""


def previous_submission_content_value(note, key, default=None):
    value = (getattr(note, 'content', None) or {}).get(key, default)
    if isinstance(value, dict) and 'value' in value:
        return value['value']
    return value


def parse_openreview_forum_id(value):
    """Return one structurally valid production/DEV OpenReview forum id."""
    import re

    if not isinstance(value, str):
        return None
    match = re.fullmatch(
        r'https://(?:openreview\.net|dev\.openreview\.net)'
        r'/forum\?id=([^/?#&\s=]+)',
        value,
    )
    return match.group(1) if match else None


def is_jmlr_submission(note, journal):
    if not note or getattr(note, 'domain', None) != journal.venue_id:
        return False
    invitations = list(getattr(note, 'invitations', None) or [])
    invitation = getattr(note, 'invitation', None)
    if invitation:
        invitations.append(invitation)
    return journal.get_author_submission_id() in invitations


def resolve_previous_submission(client, journal, submission, previous_url=None):
    """Resolve the linked round without traversing any earlier history."""
    previous_id = parse_openreview_forum_id(
        previous_url if previous_url is not None else previous_submission_content_value(
            submission, 'previous_JMLR_submission_url'
        )
    )
    if not previous_id:
        return None
    try:
        previous = client.get_note(previous_id)
    except Exception:
        return None
    return (
        previous
        if getattr(previous, 'id', None) == previous_id
        and is_jmlr_submission(previous, journal)
        else None
    )


def latest_active_ae_decision(client, journal, submission):
    """Return the deterministic latest non-deleted Action Editor decision."""
    decisions = client.get_notes(
        invitation=journal.get_ae_decision_id(number=submission.number)
    )
    active = [decision for decision in decisions if not getattr(decision, 'ddate', None)]
    return max(
        active,
        key=lambda decision: (
            getattr(decision, 'tcdate', None) or 0,
            getattr(decision, 'id', None) or '',
        ),
        default=None,
    )
