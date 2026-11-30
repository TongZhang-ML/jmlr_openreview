def process(client, edit, invitation):
    """Credit reviewers of the admitted immediate prior round to the new handling AE."""
    import time

    submission = client.get_note(edit.note.id)
    if not _resubmission_value(submission, 'previous_JMLR_submission_url'):
        return
    journal = openreview.journal.JournalRequest.get_journal(client, "{{PROD_JOURNAL_ID}}")
    venue = journal.venue_id
    submission_invitation = journal.get_author_submission_id()
    if (venue != 'JMLR' or submission.ddate or submission.domain != venue
            or submission.id != submission.forum or submission_invitation not in submission.invitations):
        return

    # A later Revision may change the URL on the current root. Only the first
    # Submission edit can create this note, and its admitted link is binding.
    first = client.get_note_edits(note_id=submission.id, invitation=submission_invitation,
                                  sort='tcdate:asc', limit=1, trash=True)
    if len(first) != 1:
        raise openreview.OpenReviewException('Missing original submission edit for previous reviewers.')
    creation = first[0]
    if creation.ddate or creation.id != edit.id:
        return
    if creation.note.id != submission.id or not _resubmission_value(creation.note, 'authorids'):
        raise openreview.OpenReviewException('Original submission identity or authors unavailable.')
    previous_id = journal.get_previous_submission_id(creation.note)
    if not previous_id or previous_id != journal.get_previous_submission_id(submission):
        return

    previous = client.get_note(previous_id)
    prior_authors = set(_resubmission_value(previous, 'authorids') or [])
    if (previous.id != previous_id or previous.id == submission.id or previous.domain != venue
            or previous.forum != previous.id or not prior_authors.intersection(
                _resubmission_value(creation.note, 'authorids'))):
        raise openreview.OpenReviewException('Invalid original link for previous reviewers.')
    require_approved_resubmission(client, journal, previous)
    if not prior_authors.intersection(_resubmission_value(submission, 'authorids') or []):
        return

    editors = journal.get_action_editors_id(number=submission.number)
    authors = journal.get_authors_id(number=submission.number)
    excluded = [journal.get_authors_id(number=previous.number), authors]
    readers = [venue, editors]
    invitation_id = f'{venue}/Paper{submission.number}/-/Previous_Reviewers'
    venue_only = [venue]
    permissions = dict(readers=readers, nonreaders=excluded, writers=venue_only, signatures=venue_only)
    title = 'Previous reviewers'

    lines, reviewer_ids = _previous_reviewer_lines(client, journal, previous)

    def existing_reply():
        notes = client.get_notes(forum=submission.id, invitation=invitation_id, trash=True)
        if not notes:
            return None
        reply = notes[0]
        if (len(notes) != 1 or reply.ddate or reply.forum != submission.id or reply.replyto != submission.id
                or set(reply.readers or []) != set(readers) or set(reply.nonreaders or []) != set(excluded)
                or reply.writers != venue_only or reply.signatures != venue_only
                or invitation_id not in reply.invitations or _resubmission_value(reply, 'title') != title
                or not lines or _resubmission_value(reply, 'reviewers') != lines):
            raise openreview.OpenReviewException('Previous reviewers reply failed private readback.')
        return reply

    posted = existing_reply()
    if not lines:
        return
    # Readers are fixed in the schema. Edits, including edit history, are
    # venue-only. With no callback on this invitation no email is sent.
    schema = dict(readers=venue_only, nonreaders=excluded, writers=venue_only, signatures=venue_only,
                  note=dict(**permissions, forum=submission.id, replyto=submission.id,
                            content={'title': {'value': title},
                                     'reviewers': {'value': {'param': {'type': 'string'}}}}))
    invitation = openreview.api.Invitation(id=invitation_id, maxReplies=1, readers=venue_only,
        writers=venue_only, signatures=venue_only, invitees=venue_only, edit=schema)
    def stored_invitation():
        # Include closed/deleted invitations. A retry must never recreate or
        # reopen a venue's previously retired invitation.
        try:
            matches = client.get_invitations(id=invitation_id, trash=True)
        except openreview.OpenReviewException as error:
            if _is_native_setup_not_found(error):
                return None
            raise
        if len(matches) > 1:
            raise openreview.OpenReviewException('Multiple Previous Reviewers invitations.')
        return matches[0] if matches else None

    stored = stored_invitation()
    if not stored:
        if posted:
            raise openreview.OpenReviewException('Cannot verify the existing Previous Reviewers invitation.')
        wait_for_native_groups(client, [authors, editors], 'Resubmission paper groups are not ready.')
        try:
            client.post_invitation_edit(invitations=journal.get_meta_invitation_id(),
                readers=venue_only, writers=venue_only, signatures=venue_only, invitation=invitation)
        except openreview.OpenReviewException:
            # A concurrent creator can win this invitation ID.
            stored = stored_invitation()
            if not stored:
                raise
        else:
            stored = stored_invitation()
    if (not stored or stored.id != invitation_id or stored.edit != schema
            or stored.maxReplies != 1 or stored.invitees != venue_only
            or stored.readers != venue_only or stored.writers != venue_only or stored.signatures != venue_only
            or stored.process or stored.post_processes or stored.preprocess or stored.date_processes):
        raise openreview.OpenReviewException('Unexpected Previous Reviewers invitation schema.')

    if not posted:
        now = time.time() * 1000
        if stored.ddate or any(date and date <= now for date in (stored.expdate, stored.responseArchiveDate)):
            raise openreview.OpenReviewException('Previous Reviewers invitation is closed.')

        note = openreview.api.Note(forum=submission.id, replyto=submission.id, **permissions,
                                   content={'title': {'value': title}, 'reviewers': {'value': lines}})
        try:
            client.post_note_edit(invitation=invitation_id, signatures=venue_only,
                                  readers=venue_only, nonreaders=excluded, writers=venue_only, note=note)
        except openreview.OpenReviewException:
            # Another callback may have posted the reply, or the server may
            # have saved it before the response failed.
            posted = existing_reply()
            if not posted:
                raise
        else:
            posted = existing_reply()
        if not posted:
            raise openreview.OpenReviewException('Previous reviewers reply content failed readback.')

    # Keep the exemption available after archiving, once the private note is in place.
    volunteers = journal.get_solicit_reviewers_id(number=submission.number)
    group, = wait_for_native_groups(client, [volunteers], 'Resubmission paper groups are not ready.')
    if set(group.readers or []) != set(readers):
        raise openreview.OpenReviewException('Unexpected readers on the resubmission volunteer group.')
    missing = sorted(set(reviewer_ids) - set(group.members or []))
    nonreaders = list(dict.fromkeys([*(group.nonreaders or []), *excluded]))
    if missing or nonreaders != group.nonreaders:
        client.post_group_edit(
            invitation=journal.get_meta_invitation_id(), signatures=venue_only,
            readers=venue_only, writers=venue_only,
            group=openreview.api.Group(id=volunteers, nonreaders=nonreaders,
                                       members={'add': missing} if missing else None),
        )


def _previous_reviewer_lines(client, journal, previous):
    import re
    from openreview.tools import get_preferred_name

    review_id = journal.get_review_id(number=previous.number)
    prefix = journal.get_reviewers_id(number=previous.number, anon=True)
    signatures = set()
    for review in client.get_all_notes(forum=previous.id, invitation=review_id):
        if review.ddate:
            continue
        if (review.forum != previous.id or review.replyto != previous.id
                or review_id not in review.invitations or len(review.signatures or []) != 1
                or not re.fullmatch(re.escape(prefix) + r'[A-Za-z0-9_-]+', review.signatures[0])):
            raise openreview.OpenReviewException('Invalid reviewer signature on a previous review.')
        signatures.add(review.signatures[0])

    lines, reviewer_ids = [], []
    for signature in sorted(signatures):
        group = client.get_group(signature)
        if group.id != signature or len(group.members or []) != 1:
            raise openreview.OpenReviewException('Cannot resolve a previous review signature.')
        profile = client.get_profile(group.members[0])
        name = ' '.join(get_preferred_name(profile).split())
        if not name or not re.fullmatch(r'~[^()\s]+', profile.id):
            raise openreview.OpenReviewException('Cannot resolve a previous reviewer profile.')
        lines.append(f'{signature} — {name} ({profile.id})')
        reviewer_ids.append(profile.id)
    return '\n'.join(lines), reviewer_ids


# {{PYTHON_SCRIPT_FILE:invitations/venue/submission/eligible_previous.py}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/native_setup_wait.py}}
