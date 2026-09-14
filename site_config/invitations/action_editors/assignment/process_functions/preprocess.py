def process(client, edge, invitation):
    # This definition must be the first token: OpenReview uses it to select the
    # Python callback runtime. Ordinary assignment delegates to Journal once;
    # JMLR owns only the continuity exception; track is a matching preference.
    journal = openreview.journal.JournalRequest.get_journal(
        client, "{{PROD_JOURNAL_ID}}"
    )
    submission = client.get_note(edge.head)

    continuity = not edge.ddate and active_prior_ae_assignment(
        client, journal, submission, edge.tail
    )
    if continuity:
        authors = client.get_groups(
            id=journal.get_authors_id(number=submission.number),
            member=edge.tauthor,
        )
        if authors:
            raise openreview.OpenReviewException(
                'Authors cannot edit Action Editor assignments.'
            )
        if not journal.is_active_submission(submission):
            raise openreview.OpenReviewException(
                'Action Editor assignments require an active submission.'
            )
        base_members = set(
            client.get_group(journal.get_action_editors_id()).members or []
        )
        if edge.tail not in base_members:
            raise openreview.OpenReviewException(
                'Previous Action Editor is not a current Action Editor.'
            )
        if journal.assignment.compute_conflicts(submission, edge.tail):
            raise openreview.OpenReviewException(
                f'Conflict detected for {edge.tail}.'
            )
        return

    _native_ae_assignment_preprocess(client, edge, invitation)

# Shared continuity classification is appended after the first-token entrypoint.
# {{NATIVE_JOURNAL_CALLBACK:process/ae_assignment_pre_process.py:process:_native_ae_assignment_preprocess}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/ae_assignment_continuity.py}}
