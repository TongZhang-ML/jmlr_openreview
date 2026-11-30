def ensure_review_rating(client, journal, paper, review):
    signature = review.signatures[0]
    if not signature.startswith(journal.get_reviewers_id(number=paper.number, anon=True)):
        return
    if review_workflow_invitation_exists(client, journal.get_review_rating_id(signature=signature)):
        return
    # Journal's rating builder opens tasks for all existing reviews, so use
    # its invitation for just the new review to preserve earlier due dates.
    due = journal.get_due_date(weeks=journal.get_decision_period_length())
    venue = journal.venue_id
    client.post_invitation_edit(
        invitations=journal.get_review_rating_id(),
        readers=[venue], writers=[venue], signatures=[venue],
        content={
            'noteId': {'value': paper.id},
            'noteNumber': {'value': paper.number},
            'replytoId': {'value': review.id},
            'signature': {'value': signature},
            'duedate': {'value': openreview.tools.datetime_millis(due)},
        },
    )
