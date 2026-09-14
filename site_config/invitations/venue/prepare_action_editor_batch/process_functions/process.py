def process(client, edit, invitation):
    journal = openreview.journal.JournalRequest.get_journal(client, "{{PROD_JOURNAL_ID}}")
    prepare_ae_batch(client, journal, edit.note)


# {{PYTHON_SCRIPT_FILE:invitations/venue/ae_batch/preparation.py}}
