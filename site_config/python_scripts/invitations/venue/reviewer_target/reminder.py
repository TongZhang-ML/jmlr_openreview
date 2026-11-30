def process(client, invitation):
    journal = openreview.journal.JournalRequest.get_journal(client, "{{PROD_JOURNAL_ID}}")
    paper = client.get_note(invitation.edit['head']['param']['const'])
    if (reviewer_target_open(client, journal, paper)
            and reviewer_assignment_count(client, journal, paper) < reviewer_target(client, journal, paper)):
        _native_assignment_reminder(client, invitation)


# {{PYTHON_SCRIPT_FILE:invitations/venue/reviewer_target/common.py}}
