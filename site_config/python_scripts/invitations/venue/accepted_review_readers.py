"""Let assigned reviewers read peer reviews after acceptance."""


def grant_accepted_peer_review_access(client, journal, submission):
    reviewers_id = f'{journal.venue_id}/Paper{submission.number}/Reviewers'
    reviews = client.get_notes(
        forum=submission.id,
        invitation=journal.get_review_id(number=submission.number),
    )
    for review in reviews:
        readers = list(getattr(review, 'readers', None) or [])
        if not readers or 'everyone' in readers or reviewers_id in readers:
            continue
        client.post_note_edit(
            invitation=journal.get_meta_invitation_id(), signatures=[journal.venue_id],
            note=openreview.api.Note(id=review.id, readers=readers + [reviewers_id]),
        )
