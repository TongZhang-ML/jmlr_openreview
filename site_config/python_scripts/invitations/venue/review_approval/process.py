def process(client, edit, invitation):
    """Run native Review Approval, then apply JMLR desk-rejection policy."""
    journal = openreview.journal.JournalRequest.get_journal(
        client, "{{PROD_JOURNAL_ID}}"
    )
    _native_review_approval_process(client, edit, invitation)

    if "{{AUTOMATIC_DESK_REJECTION_APPROVAL_JSON}}" != "true":
        return
    review_approval = client.get_note(edit.note.id)
    if review_approval.content.get('under_review', {}).get('value') != 'Desk Reject':
        return
    submission = client.get_note(review_approval.forum)
    action_editor_prefix = journal.get_action_editors_id(
        number=submission.number, anon=True
    )
    if not any(
        signature.startswith(action_editor_prefix)
        for signature in (review_approval.signatures or [])
    ):
        return

    approval_id = journal.get_desk_rejection_approval_id(
        number=submission.number
    )
    wait_for_native_invitation(
        client,
        approval_id,
        'Native desk-rejection approval invitation did not become ready.',
    )
    approval_result = post_standard_eic_approval(
        client=client,
        approval_invitation_id=approval_id,
        forum_id=submission.id,
        replyto_id=review_approval.id,
        eic_signature=journal.get_editors_in_chief_id(),
        expected_approval_value="I approve the AE's decision.",
        comment_field='comment',
        comment_text='Automatically approved per JMLR desk-rejection policy.',
        authoritative_existing_values=(
            "I don't approve the AE's decision. Submission should be appropriate for review.",
        ),
        readback_error='Automatic desk-rejection approval readback failed.',
    )
    require_desk_rejection_settled(
        client, journal, submission, review_approval, approval_id, approval_result,
    )


# {{PYTHON_SCRIPT_FILE:invitations/venue/automatic_eic_approval.py}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/desk_rejection_settlement.py}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/native_setup_wait.py}}
# {{NATIVE_JOURNAL_CALLBACK:process/review_approval_process.py:process:_native_review_approval_process}}
