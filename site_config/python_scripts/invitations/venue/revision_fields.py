def remove_resubmission_revision_fields(client, journal, revision, failure_message):
    """Remove creation-only fields, replace the invitation, and verify fresh readback."""
    content = revision.edit.get('note', {}).get('content', {})
    content.pop('track_id', None)
    content.pop('previous_JMLR_submission_url', None)
    client.post_invitation_edit(
        invitations=journal.get_meta_invitation_id(), signatures=[journal.venue_id],
        invitation=revision, replacement=True, await_process=True,
    )
    applied_revision = client.get_invitation(revision.id)
    applied_content = applied_revision.edit.get('note', {}).get('content', {})
    if 'track_id' in applied_content or 'previous_JMLR_submission_url' in applied_content:
        raise openreview.OpenReviewException(failure_message)
