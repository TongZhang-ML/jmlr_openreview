def process(client, edit, invitation):
    journal = openreview.journal.JournalRequest.get_journal(client, "{{PROD_JOURNAL_ID}}")
    record = client.get_note(edit.note.id)
    paper = client.get_note(record.forum)
    reconcile_reviewer_target(client, journal, paper)
    latest = client.get_note_edits(note_id=record.id, sort='tcdate:desc', limit=1)
    if not latest or latest[0].id != edit.id:
        return
    reviews = client.get_notes(forum=paper.id, invitation=journal.get_review_id(number=paper.number))
    start_expected_review_workflow(client, journal, paper, [review for review in reviews if not review.ddate])


# {{PYTHON_SCRIPT_FILE:invitations/venue/reviewer_target/common.py}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/reviewer_target/review_workflow.py}}
