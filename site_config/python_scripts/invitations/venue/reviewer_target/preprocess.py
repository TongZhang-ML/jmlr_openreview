def process(client, edit, invitation):
    journal = openreview.journal.JournalRequest.get_journal(client, "{{PROD_JOURNAL_ID}}")
    existing = client.get_note(edit.note.id) if edit.note.id else None
    paper = client.get_note(existing.forum if existing else edit.note.forum)
    if invitation.id != reviewer_target_invitation(journal, paper):
        raise openreview.OpenReviewException('The reviewer target belongs to another paper.')
    if not reviewer_target_open(client, journal, paper):
        raise openreview.OpenReviewException('The reviewer target can only be changed before a decision is submitted.')
    value = edit.note.content.get('number_of_expected_reviewers', {}).get('value')
    if value not in ('1', '2', '3'):
        raise openreview.OpenReviewException('Choose 1, 2, or 3 expected reviewers.')
    record = reviewer_target_note(client, journal, paper)
    if edit.signatures == [journal.venue_id] and not record:
        return
    editors = journal.get_action_editors_id(number=paper.number)
    prefix = journal.get_action_editors_id(number=paper.number, anon=True)
    if not record or edit.note.id != record.id:
        raise openreview.OpenReviewException('Update the existing reviewer target for this paper.')
    if edit.signatures in ([journal.venue_id], [journal.get_editors_in_chief_id()]):
        return
    if len(edit.signatures or []) != 1 or not edit.signatures[0].startswith(prefix):
        raise openreview.OpenReviewException('Use the assigned action editor signature for this paper.')
    members = set(client.get_group(edit.signatures[0]).members or [])
    assigned = set(client.get_group(editors).members or [])
    authors = set(client.get_group(journal.get_authors_id(number=paper.number)).members or [])
    if not members or not members.issubset(assigned) or members.intersection(authors):
        raise openreview.OpenReviewException('Only an assigned action editor may change the reviewer target.')


# {{PYTHON_SCRIPT_FILE:invitations/venue/reviewer_target/common.py}}
