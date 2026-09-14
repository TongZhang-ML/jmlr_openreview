def process(client, edit, invitation):
    journal = openreview.journal.JournalRequest.get_journal(
        client, "{{PROD_JOURNAL_ID}}"
    )
    journal.notify_readers(
        edit, content_fields=["title", "comment"], notify_eics=False
    )
