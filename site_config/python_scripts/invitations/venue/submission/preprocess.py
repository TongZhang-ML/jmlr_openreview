def process(client, edit, invitation):
    # JMLR delta: Journal has no immutable inherited submission track.
    note = edit.note
    current = client.get_note(note.id) if note.id else None
    current_track = previous_submission_content_value(current, 'track_id', 'Regular')
    requested = previous_submission_content_value(note, 'track_id', current_track)
    current_previous_url = previous_submission_content_value(
        current, 'previous_JMLR_submission_url'
    )
    previous_url = previous_submission_content_value(
        note, 'previous_JMLR_submission_url', current_previous_url
    )

    if current:
        if requested != current_track:
            raise openreview.OpenReviewException('Track is immutable after submission.')
        if previous_url != current_previous_url:
            raise openreview.OpenReviewException(
                'Previous link is immutable after submission.'
            )
        return

    if requested == PREVIOUS_TRACK and not previous_url:
        raise openreview.OpenReviewException(
            'Previous track requires the previous submission URL.'
        )

    if previous_url:
        previous_id = parse_openreview_forum_id(previous_url)
        if not previous_id:
            raise openreview.OpenReviewException(
                'Previous link must be an OpenReview forum URL of the form '
                'https://openreview.net/forum?id=...'
            )

        journal = openreview.journal.JournalRequest.get_journal(
            client, "{{PROD_JOURNAL_ID}}"
        )
        previous = resolve_previous_submission(
            client, journal, note, previous_url=previous_url
        )
        if not previous:
            raise openreview.OpenReviewException(
                'Previous link does not resolve to a JMLR submission.'
            )

        actor = getattr(edit, 'tauthor', None)
        if not actor:
            signatures = list(getattr(edit, 'signatures', None) or [])
            actor = signatures[0] if len(signatures) == 1 and signatures[0].startswith('~') else None
        authors = client.get_group(
            journal.get_authors_id(number=previous.number)
        ).members or []
        if not actor or actor not in authors:
            raise openreview.OpenReviewException(
                'Only an author of the previous submission may link a resubmission.'
            )

        if previous_submission_content_value(previous, 'venueid') != journal.rejected_venue_id:
            raise openreview.OpenReviewException(
                'The previous submission is not in the Rejected state.'
            )

        decision = latest_active_ae_decision(client, journal, previous)
        permitted = bool(
            decision
            and previous_submission_content_value(decision, 'recommendation') == 'Reject'
            and previous_submission_content_value(
                decision, 'resubmission_of_major_revision'
            )
        )
        if not permitted:
            raise openreview.OpenReviewException(
                'The previous JMLR decision does not permit resubmission.'
            )

        if requested != PREVIOUS_TRACK:
            raise openreview.OpenReviewException(
                'For a resubmission, select Previous track.'
            )
    else:
        records = json.loads(client.get_group('JMLR/Tracks').content['tracks']['value'])
        if requested not in open_track_ids(records):
            raise openreview.OpenReviewException(f'Track {requested} is not open for new submissions.')


# {{PYTHON_SCRIPT_FILE:invitations/venue/tracks/registry.py}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/previous_submission.py}}
