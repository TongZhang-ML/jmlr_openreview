def process(client, edit, invitation):
    # JMLR delta: Journal has no paper-specific JMLR verification guidance.
    wait_for_camera_ready_revision_process(client, edit.id, invitation.id)
    journal = openreview.journal.JournalRequest.get_journal(
        client, "{{PROD_JOURNAL_ID}}"
    )
    submission = client.get_note(edit.note.id)
    decision = get_latest_accepted_decision(
        client, journal, submission
    )
    if not decision:
        raise openreview.OpenReviewException(
            'Camera-ready JMLR paper has no accepted Action Editor decision.'
        )
    fields = get_camera_ready_template_fields(
        client, journal, submission, decision
    )
    title = submission.content['title']['value']
    recommendation = decision.content['recommendation']['value']
    author_guidelines_url = journal.get_website_url(
        'camera_ready_author_guidelines'
    )
    volume = fields['camera_ready_volume']
    paper_id = fields['camera_ready_publication_id']
    description = "{{MESSAGE_TEMPLATE_JSON:ae/camera_ready_verification_checklist.txt}}".format(
        recommendation=recommendation,
        title=title,
        author_guidelines_url=author_guidelines_url,
        dates_block=fields['camera_ready_dates_block'],
        editor=fields['camera_ready_editor'],
        volume=volume,
        publication_year=fields['camera_ready_publication_year'],
        submitted=fields['camera_ready_submitted'],
        revised=fields['camera_ready_revised'],
        published=fields['camera_ready_published'],
        paper_id=paper_id,
        paper_url=fields['camera_ready_public_url'],
    ).rstrip('\n')

    verification_id = journal.get_camera_ready_verification_id(
        number=submission.number
    )
    verification = wait_for_native_invitation(
        client,
        verification_id,
        'Camera-ready verification setup did not become ready.',
    )
    verification.edit['note']['content']['verification']['description'] = description
    client.post_invitation_edit(
        invitations=journal.get_meta_invitation_id(),
        signatures=[journal.venue_id],
        invitation=verification,
        replacement=True,
    )


def wait_for_camera_ready_revision_process(client, edit_id, invitation_id, timeout=30):
    """Wait for the native process on this upload to recreate the AE form."""
    import time

    deadline = time.monotonic() + timeout
    while True:
        logs = client.get_process_logs(id=edit_id)
        # Native Journal runs as process 0. The JMLR postprocess runs
        # concurrently as process 1 and can see the form from a prior upload.
        native = [
            log for log in logs
            if log['id'] == edit_id and log['invitation'] == invitation_id
            and log.get('processIndex') == 0
        ]
        if len(native) > 1 or (native and native[0]['status'] not in (
            'ok', 'queued', 'pending', 'running'
        )):
            raise openreview.OpenReviewException(
                'Native camera-ready revision did not complete successfully.'
            )
        if native and native[0]['status'] == 'ok':
            return
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise openreview.OpenReviewException(
                'Native camera-ready revision did not complete before the checklist deadline.'
            )
        time.sleep(min(1, remaining))


# {{PYTHON_SCRIPT_FILE:invitations/venue/camera_ready_template_fields.py}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/native_setup_wait.py}}
