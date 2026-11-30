def start_expected_review_workflow(client, journal, paper, reviews):
    if not reviews or not reviewer_target_open(client, journal, paper):
        return
    release_id = journal.get_release_review_id(number=paper.number)
    if review_workflow_invitation_exists(client, release_id):
        # Journal shares reviews before opening rating. Fill in any missing
        # tasks if a previous attempt stopped after sharing.
        for review in reviews:
            ensure_review_rating(client, journal, paper, review)
        return
    if len(reviews) < reviewer_target(client, journal, paper):
        return

    task_id = f'{journal.venue_id}/Paper{paper.number}/-/Expected_Review_Release'
    venue = [journal.venue_id]
    title = 'Review release request'
    if not review_workflow_invitation_exists(client, task_id):
        task = openreview.api.Invitation(
            id=task_id, invitees=venue, readers=venue, writers=venue,
            signatures=venue, maxReplies=1,
            edit={
                'readers': venue, 'writers': venue, 'signatures': venue,
                'note': {
                    'id': {'param': {'withInvitation': task_id, 'optional': True}},
                    'forum': paper.id, 'replyto': paper.id,
                    'readers': venue, 'writers': venue, 'signatures': venue,
                    'content': {'title': {'value': title}},
                },
            },
            process="{{PYTHON_SCRIPT_JSON:invitations/venue/reviewer_target/release_task.py}}",
        )
        try:
            client.post_invitation_edit(
                invitations=journal.get_meta_invitation_id(), signatures=venue,
                readers=venue, writers=venue, invitation=task,
            )
        except openreview.OpenReviewException:
            if not review_workflow_invitation_exists(client, task_id):
                raise
    stored = client.get_invitation(task_id)
    if (stored.maxReplies != 1 or stored.invitees != venue or stored.readers != venue
            or stored.writers != venue or stored.signatures != venue):
        raise openreview.OpenReviewException('Unexpected permissions on the review release task.')
    if not reviewer_target_open(client, journal, paper) or len(reviews) < reviewer_target(client, journal, paper):
        return
    try:
        client.post_note_edit(
            invitation=task_id, signatures=venue,
            note=openreview.api.Note(forum=paper.id, replyto=paper.id, content={'title': {'value': title}}),
        )
    except openreview.OpenReviewException as error:
        details = error.args[0] if error.args and isinstance(error.args[0], dict) else {}
        if details.get('name') != 'TooManyError' or details.get('status') != 400:
            raise
        requests = client.get_notes(forum=paper.id, invitation=task_id, limit=2)
        if len(requests) != 1:
            raise
        if not review_workflow_invitation_exists(client, release_id):
            edits = client.get_note_edits(note_id=requests[0].id, sort='tcdate:desc', limit=1)
            logs = client.get_process_logs(id=edits[0].id) if edits else []
            if any(log['status'] not in ('ok', 'queued', 'pending', 'running') for log in logs):
                raise openreview.OpenReviewException(
                    'Review release failed before sharing. Check the private release request and retry it.'
                ) from error


# {{PYTHON_SCRIPT_FILE:invitations/venue/reviewer_target/rating.py}}
