def process(client, edit, invitation):
    """Keep native link checks, then require an approved encouraged rejection."""
    _native_submission_preprocess(client, edit, invitation)
    if not (edit.note.content or {}).get('previous_JMLR_submission_url', {}).get('value'):
        return

    journal = openreview.journal.JournalRequest.get_journal(client, "{{PROD_JOURNAL_ID}}")
    previous = client.get_note(journal.get_previous_submission_id(edit.note))
    require_approved_resubmission(client, journal, previous)


# {{PYTHON_SCRIPT_FILE:invitations/venue/submission/eligible_previous.py}}

# {{NATIVE_JOURNAL_CALLBACK:process/submission_pre_process.py:process:_native_submission_preprocess}}
