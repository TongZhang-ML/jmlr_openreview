def process(client, edit, invitation):
    """Keep native link checks, then require an approved encouraged rejection."""
    _native_submission_preprocess(client, edit, invitation)
    if not (edit.note.content or {}).get('previous_JMLR_submission_url', {}).get('value'):
        return

    journal = openreview.journal.JournalRequest.get_journal(client, "{{PROD_JOURNAL_ID}}")
    previous_id = journal.get_previous_submission_id(edit.note)
    denied = openreview.OpenReviewException(
        'A linked resubmission is permitted only after the previous paper has '
        'an approved rejection decision with resubmission_of_major_revision '
        'checked (Reject with encouragement to resubmit). Please wait for '
        'decision approval or contact the JMLR Editors-in-Chief.'
    )
    previous = client.get_note(previous_id)
    if _resubmission_value(previous, 'venueid') != journal.rejected_venue_id:
        raise denied

    decisions = [note for note in client.get_notes(
        invitation=journal.get_ae_decision_id(number=previous.number), forum=previous.id
    ) if not note.ddate]
    if len(decisions) != 1:
        raise denied
    decision = decisions[0]
    if (decision.forum != previous.id
            or _resubmission_value(decision, 'recommendation') != 'Reject'
            or _resubmission_value(decision, 'resubmission_of_major_revision') not in (
                'Reject with encouragement to resubmit',
                'The authors may consider submitting a major revision at a later time.',
            )
            or journal.get_release_decision_id(number=previous.number) not in decision.invitations):
        raise denied

    approvals = [note for note in client.get_notes(
        invitation=journal.get_decision_approval_id(number=previous.number), forum=previous.id
    ) if not note.ddate and note.replyto == decision.id]
    if (len(approvals) != 1
            or approvals[0].forum != previous.id
            or journal.get_editors_in_chief_id() not in approvals[0].signatures
            or _resubmission_value(approvals[0], 'approval') != "I approve the AE's decision."):
        raise denied


def _resubmission_value(note, field):
    return (note.content or {}).get(field, {}).get('value')


# {{NATIVE_JOURNAL_CALLBACK:process/submission_pre_process.py:process:_native_submission_preprocess}}
