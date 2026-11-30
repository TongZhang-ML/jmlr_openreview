def process_update(client, edge, invitation, existing_edge):
    _native_reviewer_assignment(client, edge, invitation, existing_edge)
    paper = client.get_note(edge.head)
    journal = openreview.journal.JournalRequest.get_journal(client, "{{PROD_JOURNAL_ID}}")
    if reviewer_target(client, journal, paper) in (1, 2):
        reconcile_reviewer_target(client, journal, paper)


# {{NATIVE_JOURNAL_CALLBACK:process/reviewer_assignment_process.py:process_update:_native_reviewer_assignment}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/reviewer_target/common.py}}
