def process(client, edit, invitation):
    """Run Journal's release workflow for the paper's single accepted request."""
    journal = openreview.journal.JournalRequest.get_journal(client, "{{PROD_JOURNAL_ID}}")
    paper = client.get_note(edit.note.forum)
    if not reviewer_target_open(client, journal, paper):
        return
    release_id = journal.get_release_review_id(number=paper.number)
    if not review_workflow_invitation_exists(client, release_id):
        journal.release_reviews_process(paper)
        return
    for review in client.get_notes(forum=paper.id, invitation=journal.get_review_id(number=paper.number)):
        if not review.ddate:
            ensure_review_rating(client, journal, paper, review)


# {{PYTHON_SCRIPT_FILE:invitations/venue/reviewer_target/common.py}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/reviewer_target/rating.py}}
