def process(client, edit, invitation):
    import copy
    import time

    journal = openreview.journal.JournalRequest.get_journal(client, "{{PROD_JOURNAL_ID}}")
    submission = client.get_note(edit.note.id)
    if not _optional_recommendations_open(client, journal, submission):
        return

    invitation_id = journal.get_ae_recommendation_id(number=submission.number)
    existing = openreview.tools.get_invitation(client, invitation_id)
    if existing:
        # Never reopen an invitation expired by the native assignment callback.
        if existing.ddate or (existing.expdate and existing.expdate <= time.time() * 1000):
            return
        # The pinned SDK reads transform but drops it in to_json(). Replacing
        # such a custom page would silently remove behavior we do not own.
        if getattr(existing, 'transform', None) is not None:
            raise openreview.OpenReviewException(
                'Cannot adapt an AE recommendation page with a custom transform.'
            )
        payload = _optional_recommendation_payload(existing)
        if (existing.web == payload['web'] and existing.minReplies == 0
                and existing.maxReplies == 3 and not existing.date_processes):
            return
        client.post_invitation_edit(
            invitations=journal.get_meta_invitation_id(), readers=[journal.venue_id],
            writers=[journal.venue_id], signatures=[journal.venue_id],
            invitation=_OptionalRecommendationInvitation(payload), replacement=True,
        )
        return

    wait_for_native_groups(
        client, [journal.get_authors_id(number=submission.number), journal.get_action_editors_id()],
        'JMLR author recommendation setup did not become ready.',
    )
    # Group creation may have taken time; do not open a task for an AE that was
    # assigned while this callback was waiting.
    submission = client.get_note(edit.note.id)
    if not _optional_recommendations_open(client, journal, submission):
        return
    # Copy the builder, not Journal or its global client. Keep native web code,
    # ACLs, edit schema, and author edge-browser behavior unchanged.
    builder = copy.copy(journal.invitation_builder)
    builder.client = _OptionalRecommendationClient(client, invitation_id)
    builder.set_ae_recommendation_invitation(
        submission, journal.get_due_date(weeks=journal.get_ae_recommendation_period_length())
    )


def _optional_recommendation_payload(invitation):
    import json

    instructions = "{{MESSAGE_TEMPLATE_JSON:author/ae_recommendation_instructions.txt}}".strip()
    if not instructions:
        raise openreview.OpenReviewException('Missing optional AE recommendation instructions.')
    old = 'For your submission, please select at least 3 AEs to recommend.'
    replacement = json.dumps(instructions)[1:-1]
    web = invitation.web or ''
    if old in web:
        web = web.replace(old, replacement)
    elif replacement not in web:
        raise openreview.OpenReviewException('Unrecognized native AE recommendation instructions.')
    # The API rejects an empty dateprocesses list. Omit it for a new page;
    # existing pages use replacement=True to remove their reminder schedule.
    # Keep all other native fields, and restore minReplies=0 explicitly because
    # Invitation.to_json() omits zero.
    payload = invitation.to_json()
    payload.pop('dateprocesses', None)
    payload.update(web=web, minReplies=0, maxReplies=3)
    return payload


class _OptionalRecommendationInvitation:
    def __init__(self, payload):
        self.payload = payload

    def to_json(self):
        return self.payload


class _OptionalRecommendationClient:
    def __init__(self, client, invitation_id):
        self.client = client
        self.invitation_id = invitation_id

    def post_invitation_edit(self, **kwargs):
        invitation = kwargs['invitation']
        if invitation.id != self.invitation_id:
            raise openreview.OpenReviewException('Unexpected AE recommendation invitation.')
        payload = _optional_recommendation_payload(invitation)
        kwargs['invitation'] = _OptionalRecommendationInvitation(payload)
        return self.client.post_invitation_edit(**kwargs)


def _optional_recommendations_open(client, journal, submission):
    return (journal.venue_id == 'JMLR' and not journal.should_skip_ac_recommendation()
            and not submission.ddate and submission.domain == journal.venue_id
            and submission.forum == submission.id
            and journal.get_author_submission_id() in submission.invitations
            and submission.content.get('venueid', {}).get('value') in (
                journal.submitted_venue_id, journal.assigning_AE_venue_id)
            and not client.get_edges(
                invitation=journal.get_ae_assignment_id(), head=submission.id))


# {{PYTHON_SCRIPT_FILE:invitations/venue/native_setup_wait.py}}
