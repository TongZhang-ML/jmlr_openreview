def process(client, edit, invitation):
    # OpenReview detects the postprocess language from its first token. Shared
    # helper definitions are appended below and are available when this runs.
    # JMLR delta: Journal weights continuity later; JMLR attempts it immediately.
    journal = openreview.journal.JournalRequest.get_journal(client, "{{PROD_JOURNAL_ID}}")
    note = client.get_note(edit.note.id)
    revision = wait_for_native_invitation(
        client,
        journal.get_revision_id(number=note.number),
        'Submitted JMLR paper setup did not become ready.',
    )
    remove_resubmission_revision_fields(
        client, journal, revision, 'JMLR Revision field removal readback failed.'
    )
    edits = client.get_note_edits(note_id=note.id, sort='tcdate:asc')
    if not edits or edit.id != edits[0].id:
        return

    previous_url = note.content.get('previous_JMLR_submission_url', {}).get('value')
    if not previous_url:
        return
    previous_id = previous_url.split('?id=')[-1].split('&')[0]
    wait_for_native_groups(client, (
        journal.get_authors_id(number=note.number),
        journal.get_action_editors_id(number=note.number),
    ), 'Linked submission setup did not become ready.')
    ensure_previous_submission_access_for_current_ae(client, journal, note)

    prior = []
    for assignment_id in (
        journal.get_ae_assignment_id(),
        journal.get_ae_assignment_id(archived=True),
    ):
        prior.extend(client.get_edges(invitation=assignment_id, head=previous_id))
    if not prior:
        return

    base_members = set(client.get_group(journal.get_action_editors_id()).members or [])
    for edge in sorted(prior, key=lambda item: item.tcdate or 0, reverse=True):
        candidate = edge.tail
        if candidate not in base_members:
            continue
        if journal.assignment.compute_conflicts(note, candidate):
            continue
        if client.get_edges(invitation=journal.get_ae_assignment_id(), head=note.id):
            return
        client.post_edge(openreview.api.Edge(
            invitation=journal.get_ae_assignment_id(),
            signatures=[journal.get_editors_in_chief_id()],
            head=note.id,
            tail=candidate,
            weight=1,
            label='Resubmission continuity',
        ))
        return
# {{PYTHON_SCRIPT_FILE:invitations/venue/native_setup_wait.py}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/revision_fields.py}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/previous_submission.py}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/previous_submission_ae_membership.py}}
