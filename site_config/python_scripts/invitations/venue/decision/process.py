def process(client, edit, invitation):
    """Run the native Journal decision process, then apply JMLR approval policy."""
    journal = openreview.journal.JournalRequest.get_journal(
        client, "{{PROD_JOURNAL_ID}}"
    )
    _native_submission_decision_process(client, edit, invitation)
    if "{{AUTOMATIC_DECISION_APPROVAL_JSON}}" != "true":
        return

    decision = client.get_note(edit.note.id)
    submission = client.get_note(decision.forum)
    action_editor_prefix = journal.get_action_editors_id(
        number=submission.number, anon=True
    )
    if not any(
        signature.startswith(action_editor_prefix)
        for signature in (decision.signatures or [])
    ):
        return
    approval_id = journal.get_decision_approval_id(number=submission.number)
    post_standard_eic_approval(
        client=client,
        approval_invitation_id=approval_id,
        forum_id=submission.id,
        replyto_id=decision.id,
        eic_signature=journal.get_editors_in_chief_id(),
        expected_approval_value="I approve the AE's decision.",
        comment_field='comment_to_the_AE',
        comment_text=(
            'Automatically approved per JMLR policy. This approval uses the '
            'standard Journal decision-approval value.'
        ),
        authoritative_existing_values=(
            "I don't approve the AE's decision. The AE needs to revise their decision.",
        ),
        readback_error='Automatic decision approval readback failed.',
    )


# {{PYTHON_SCRIPT_FILE:invitations/venue/automatic_eic_approval.py}}
# {{NATIVE_JOURNAL_CALLBACK:process/submission_decision_process.py:process:_native_submission_decision_process}}
