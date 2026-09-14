"""Apply the prior-reviewer identity and pending-review exception policy."""


def is_openreview_profile_id(value):
    """Accept OpenReview's leading-tilde and trailing-number profile boundary."""
    import re

    return bool(
        isinstance(value, str)
        and not re.search(r'[\s/]', value)
        and re.fullmatch(r'~.*\d+', value)
    )


def prior_reviewer_ids(client, journal, previous_submission):
    """Return a complete deterministic set from active and archived assignments."""
    reviewer_ids = set()
    try:
        for archived in (False, True):
            invitation_id = journal.get_reviewer_assignment_id(archived=archived)
            edges = client.get_edges(
                invitation=invitation_id, head=previous_submission.id
            )
            for edge in edges:
                tail = getattr(edge, 'tail', None)
                if not getattr(edge, 'ddate', None) and is_openreview_profile_id(tail):
                    reviewer_ids.add(tail)
    except Exception:
        return []
    return sorted(reviewer_ids)


def active_prior_reviewer_assignment(client, journal, submission, reviewer_id):
    """Preserve Journal's independent prior-history pending-review exception."""
    previous = resolve_previous_submission(client, journal, submission)
    return bool(
        previous
        and reviewer_id in prior_reviewer_ids(client, journal, previous)
    )
