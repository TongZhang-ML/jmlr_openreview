def process(client, edit, invitation):
    # OpenReview detects the process language from its first token. Preserve
    # native setup timing by delegating before the JMLR normalization write.
    journal = openreview.journal.JournalRequest.get_journal(
        client, "{{PROD_JOURNAL_ID}}"
    )
    note = client.get_note(edit.note.id)
    requested = previous_submission_content_value(note, 'track_id', REGULAR_TRACK_ID)
    _native_author_submission_process(client, edit, invitation)

    if requested != PREVIOUS_TRACK:
        return

    previous = resolve_previous_submission(client, journal, note)
    if not previous:
        raise openreview.OpenReviewException(
            'Previous track no longer resolves to a JMLR submission.'
        )
    inherited = previous_submission_content_value(
        previous, 'track_id', REGULAR_TRACK_ID
    )
    client.post_note_edit(
        invitation=journal.get_meta_invitation_id(),
        signatures=[journal.venue_id],
        note=openreview.api.Note(
            id=note.id,
            content={'track_id': {'value': inherited}},
        ),
        await_process=True,
    )
    applied = client.get_note(note.id)
    if previous_submission_content_value(applied, 'track_id') != inherited:
        raise openreview.OpenReviewException(
            'Previous track normalization readback failed.'
        )


# {{NATIVE_JOURNAL_CALLBACK:process/author_submission_process.py:process:_native_author_submission_process}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/tracks/registry.py}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/previous_submission.py}}
