def process(client, edit, invitation):
    """Preserve Journal review processing and open Decision at JMLR thresholds."""
    import datetime
    journal = openreview.journal.JournalRequest.get_journal(client, "{{PROD_JOURNAL_ID}}")
    review_note = client.get_note(edit.note.id)
    submission = client.get_note(review_note.forum)
    _native_review_process(client, edit, invitation)
    # Journal releases reviews to the whole board; keep them on this paper.
    narrow_action_editor_readers(client, journal, submission)

    review_edits = client.get_note_edits(note_id=review_note.id, sort='tcdate:asc', limit=1)
    if edit.id != review_edits[0].id:
        print('Review edited, exit')
        return

    if journal.get_release_review_id(number=submission.number) in review_note.invitations:
        print('Review already released, exit')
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
        return
    except openreview.OpenReviewException as error:
        details = error.args[0] if error.args and isinstance(error.args[0], dict) else {}
        if details.get('name') != 'NotFoundError' and details.get('status') != 404:
            raise

    journal.invitation_builder.set_note_decision_invitation(
        submission,
        datetime.datetime.now(),
        journal.get_due_date(weeks=journal.get_decision_period_length()),
    )


# {{NATIVE_JOURNAL_CALLBACK:process/review_process.py:process:_native_review_process}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/paper_scoped_action_editor_readers.py}}
