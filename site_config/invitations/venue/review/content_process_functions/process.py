def process(client, edit, invitation):
    """Keep Journal notifications and counters and apply JMLR's review thresholds."""
    import datetime
    journal = openreview.journal.JournalRequest.get_journal(client, "{{PROD_JOURNAL_ID}}")
    review_note = client.get_note(edit.note.id)
    submission = client.get_note(review_note.forum)
    _native_review_process(client, edit, invitation)

    review_edits = client.get_note_edits(note_id=review_note.id, sort='tcdate:asc', limit=1)
    if edit.id != review_edits[0].id:
        print('Review edited, exit')
        return

    reviews = [review for review in client.get_notes(
        forum=review_note.forum, invitation=edit.invitation
    ) if not review.ddate]
    print(f'Reviews found {len(reviews)}')
    if not reviews:
        return

    decision_id = journal.get_ae_decision_id(number=submission.number)
    try:
        client.get_invitation(decision_id)
    except openreview.OpenReviewException as error:
        details = error.args[0] if error.args and isinstance(error.args[0], dict) else {}
        if details.get('name') != 'NotFoundError' and details.get('status') != 404:
            raise
        journal.invitation_builder.set_note_decision_invitation(
            submission,
            datetime.datetime.now(),
            journal.get_due_date(weeks=journal.get_decision_period_length()),
        )

    start_expected_review_workflow(client, journal, submission, reviews)


# The build omits Journal's release threshold from this callback. The paper's
# private release request runs that workflow when the expected count is met.
# {{NATIVE_JOURNAL_CALLBACK:process/review_process.py:process:_native_review_process}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/reviewer_target/common.py}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/reviewer_target/review_workflow.py}}
