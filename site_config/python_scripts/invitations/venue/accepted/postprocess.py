def process(client, edit, invitation):
    # JMLR delta: Journal has no private manual jmlr.org production handoff.
    journal = openreview.journal.JournalRequest.get_journal(client, "{{PROD_JOURNAL_ID}}")
    submission = client.get_note(edit.note.id)
    accepted_edits = client.get_note_edits(
        note_id=submission.id, invitation=journal.get_accepted_id(), sort='tcdate:asc'
    )
    if not accepted_edits or edit.id != accepted_edits[0].id:
        return

    eic_revision = wait_for_native_invitation(
        client,
        journal.get_eic_revision_id(number=submission.number),
        'Accepted JMLR paper setup did not become ready.',
    )
    preserve_production_editor_revision_file_readers(journal, eic_revision)
    remove_resubmission_revision_fields(
        client, journal, eic_revision, 'JMLR EIC Revision field removal readback failed.'
    )
    grant_accepted_peer_review_access(client, journal, submission)

    metadata_invitation = f'{journal.venue_id}/-/Publication_Metadata'
    metadata_edges = client.get_edges(
        invitation=metadata_invitation, head=submission.id, tail=journal.venue_id
    )
    if len(metadata_edges) > 1:
        raise openreview.OpenReviewException(
            'More than one publication metadata payload exists for this paper.'
        )
    if not metadata_edges:
        decision = get_latest_accepted_decision(
            client, journal, submission
        )
        if not decision:
            raise openreview.OpenReviewException(
                'Accepted JMLR paper has no accepted Action Editor decision.'
            )
        import json
        metadata = get_jmlr_publication_metadata(
            client, journal, submission, decision
        )
        readers = [
            journal.get_editors_in_chief_id(),
            f'{journal.venue_id}/Production_Editors',
        ]
        client.post_edge(openreview.api.Edge(
            invitation=metadata_invitation,
            signatures=[journal.venue_id],
            readers=readers,
            writers=[journal.venue_id],
            head=submission.id,
            tail=journal.venue_id,
            label=json.dumps(metadata, sort_keys=True, separators=(',', ':')),
        ))

    state_invitation = f'{journal.venue_id}/-/Publication_State'
    state_edges = client.get_edges(
        invitation=state_invitation, head=submission.id, tail=journal.venue_id
    )
    if len(state_edges) > 1 or (state_edges and state_edges[0].label not in ('Ready', 'Published')):
        raise openreview.OpenReviewException('Publication state is ambiguous or invalid.')
    if not state_edges:
        readers = [journal.get_editors_in_chief_id(), f'{journal.venue_id}/Production_Editors']
        try:
            posted = client.post_edge(openreview.api.Edge(
                invitation=state_invitation, signatures=[journal.venue_id],
                readers=readers, writers=readers, head=submission.id,
                tail=journal.venue_id, label='Ready',
            ))
        except Exception:
            state_edges = client.get_edges(invitation=state_invitation, head=submission.id, tail=journal.venue_id)
            if len(state_edges) != 1 or state_edges[0].label not in ('Ready', 'Published'):
                raise
        else:
            state_edges = client.get_edges(invitation=state_invitation, head=submission.id, tail=journal.venue_id)
            if len(state_edges) != 1 or state_edges[0].id != posted.id or state_edges[0].label not in ('Ready', 'Published'):
                raise openreview.OpenReviewException('Publication Ready state did not have an exact readback.')

    # The accepted root owns final files; metadata and state stay separate.
    grant_production_editor_final_file_access(client, journal, submission)


# {{PYTHON_SCRIPT_FILE:invitations/venue/camera_ready_template_fields.py}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/accepted_review_readers.py}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/production_editor_final_files.py}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/native_setup_wait.py}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/revision_fields.py}}
