def process(client, edit, invitation):
    # Journal has no private manual jmlr.org production handoff.
    journal = openreview.journal.JournalRequest.get_journal(client, "{{PROD_JOURNAL_ID}}")
    submission = client.get_note(edit.note.id)
    if submission.content.get('venueid', {}).get('value') != journal.accepted_venue_id:
        return
    eic_revision = wait_for_native_invitation(
        client, journal.get_eic_revision_id(number=submission.number),
        'Accepted JMLR paper setup did not become ready.',
    )
    preserve_production_editor_revision_file_readers(journal, eic_revision)
    client.post_invitation_edit(
        invitations=journal.get_meta_invitation_id(), signatures=[journal.venue_id],
        invitation=eic_revision, replacement=True, await_process=True,
    )
    grant_accepted_peer_review_access(client, journal, submission)
    grant_production_editor_final_file_access(client, journal, submission)

    metadata_invitation = f'{journal.venue_id}/-/Publication_Metadata'
    existing = client.get_edges(
        invitation=metadata_invitation, head=submission.id, tail=journal.venue_id
    )
    if len(existing) > 1:
        raise openreview.OpenReviewException('Ambiguous publication metadata.')
    if existing:
        return
    decision = get_latest_accepted_decision(client, journal, submission)
    if not decision:
        raise openreview.OpenReviewException('Accepted paper has no accepted AE decision.')
    import json
    metadata = get_jmlr_publication_metadata(client, journal, submission, decision)
    client.post_edge(openreview.api.Edge(
        invitation=metadata_invitation, signatures=[journal.venue_id],
        readers=[journal.get_editors_in_chief_id(), f'{journal.venue_id}/Production_Editors'],
        writers=[journal.venue_id], head=submission.id, tail=journal.venue_id,
        label=json.dumps(metadata, sort_keys=True, separators=(',', ':')),
    ))


# {{PYTHON_SCRIPT_FILE:invitations/venue/camera_ready_template_fields.py}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/accepted_review_readers.py}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/production_editor_final_files.py}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/native_setup_wait.py}}
