"""Verify one native desk-rejection approval outcome without replay."""


def require_desk_rejection_settled(
    client, journal, submission, review_approval, approval_id, approval_result
):
    approval = approval_result['approval_value']
    approval_notes = [
        note for note in client.get_notes(forum=submission.id, invitation=approval_id)
        if note.replyto == review_approval.id
    ]
    if len(approval_notes) != 1:
        raise openreview.OpenReviewException(
            'Automatic desk-rejection approval readback failed.')

    current = client.get_note(submission.id)
    if approval == "I approve the AE's decision.":
        subject = (
            f'[{journal.short_name}] Decision for your {journal.short_name} '
            f'submission {submission.number}: '
            f'{submission.content["title"]["value"]}'
        )
        messages = client.get_messages(subject=subject)
        if len(messages) > 1:
            raise openreview.OpenReviewException(
                'Automatic desk-rejection author notification duplicated.')
        root_settled = (
            current.content.get('venueid', {}).get('value')
            == journal.desk_rejected_venue_id)
        released = client.get_note(review_approval.id)
        readers_settled = (
            journal.get_authors_id(submission.number) in (released.readers or []))
        if not root_settled or not readers_settled or len(messages) != 1:
            raise openreview.OpenReviewException(
                'Automatic desk-rejection approval outcome did not settle.')
        return

    decline = (
        "I don't approve the AE's decision. "
        "Submission should be appropriate for review.")
    if approval == decline:
        continued = [
            note for note in client.get_notes(
                forum=submission.id,
                invitation=journal.get_review_approval_id(submission.number))
            if note.content.get('under_review', {}).get('value')
            == 'Appropriate for Review']
        if len(continued) > 1:
            continuation_ids = ', '.join(
                str(getattr(note, 'id', '<missing id>')) for note in continued)
            raise openreview.OpenReviewException(
                'Declined desk-rejection continuation duplicated: '
                f'{continuation_ids}.')
        if not continued:
            raise openreview.OpenReviewException(
                'Declined desk-rejection continuation is missing.')
        continuation_id = getattr(continued[0], 'id', None)
        if not continuation_id:
            raise openreview.OpenReviewException(
                'Declined desk-rejection continuation is missing an id.')
        wait_for_native_invitation(
            client,
            journal.get_reviewer_assignment_id(number=submission.number),
            'Declined desk-rejection reviewer assignment for continuation '
            f'{continuation_id} did not settle.',
        )
        current = client.get_note(submission.id)
        if (
            current.content.get('venueid', {}).get('value')
            != journal.under_review_venue_id):
            raise openreview.OpenReviewException(
                'Declined desk-rejection continuation '
                f'{continuation_id} left submission outside Under Review.')
        return

    raise openreview.OpenReviewException(
        'Automatic desk-rejection approval readback failed.')
