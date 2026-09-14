def process(client, edge, invitation):
    """Keep native AE eligibility checks and allow at most three suggestions."""
    _native_ae_recommendation_preprocess(client, edge, invitation)
    if edge.ddate:
        return

    journal = openreview.journal.JournalRequest.get_journal(client, "{{PROD_JOURNAL_ID}}")
    submission = client.get_note(edge.head)
    if (journal.venue_id != 'JMLR' or submission.ddate
            or submission.domain != journal.venue_id or submission.forum != submission.id
            or journal.get_author_submission_id() not in submission.invitations
            or submission.content.get('venueid', {}).get('value') not in (
                journal.submitted_venue_id, journal.assigning_AE_venue_id)
            or client.get_edges(invitation=journal.get_ae_assignment_id(), head=submission.id)):
        raise openreview.OpenReviewException('AE recommendations are closed for this paper.')

    others = client.get_edges(invitation=journal.get_ae_recommendation_id(), head=edge.head)
    tails = {existing.tail for existing in others
             if not existing.ddate and existing.id != edge.id}
    if len(tails | {edge.tail}) > 3:
        raise openreview.OpenReviewException(
            'You may optionally recommend up to three AEs. Remove one before adding another.'
        )


# {{NATIVE_JOURNAL_CALLBACK:process/ae_recommendation_pre_process.py:process:_native_ae_recommendation_preprocess}}
