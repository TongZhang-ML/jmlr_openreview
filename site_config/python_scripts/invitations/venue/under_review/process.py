def process(client, edit, invitation):
    """Run native Under Review setup, then restore JMLR's paper-scoped ACLs."""
    _native_under_review_process(client, edit, invitation)
    journal = openreview.journal.JournalRequest.get_journal(
        client, "{{PROD_JOURNAL_ID}}"
    )
    narrow_action_editor_readers(client, journal, client.get_note(edit.note.id))


# {{NATIVE_JOURNAL_CALLBACK:process/under_review_submission_process.py:process:_native_under_review_process}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/paper_scoped_action_editor_readers.py}}
