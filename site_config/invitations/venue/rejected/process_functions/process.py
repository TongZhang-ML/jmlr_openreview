def process(client, edit, invitation):
    # JMLR delta: Journal has one reject email; JMLR has terminal/permitted outcomes.
    journal = openreview.journal.JournalRequest.get_journal(client, "{{PROD_JOURNAL_ID}}")
    submission = client.get_note(edit.note.id)
    decision = latest_active_ae_decision(client, journal, submission)
    permitted = bool(
        decision
        and decision.content.get('resubmission_of_major_revision', {}).get('value')
    )
    template = (
        "{{EMAIL_TEMPLATE_JSON:author/decision_reject_with_resubmission.txt}}"
        if permitted else
        "{{EMAIL_TEMPLATE_JSON:author/decision_reject_without_resubmission.txt}}"
    )
    subject = "{{EMAIL_TEMPLATE_JSON:author/decision_subject.txt}}".format(
        short_name=journal.short_name,
        submission_number=submission.number,
        submission_title=submission.content['title']['value'],
    ).strip()
    client.post_message(
        invitation=journal.get_meta_invitation_id(), signature=journal.venue_id,
        recipients=[journal.get_authors_id(number=submission.number)],
        subject=subject,
        message=template.format(
            short_name=journal.short_name, submission_number=submission.number,
            submission_title=submission.content['title']['value'],
            paper_url=f'{{SITE_URL}}/forum?id={submission.id}',
            homepage_url=f'{{SITE_URL}}/group?id={journal.venue_id}',
            track_name=submission.content.get('track_id', {}).get('value', 'Regular'),
            website=journal.website,
        ),
        replyTo=journal.contact_info, sender=journal.get_message_sender(),
    )
    journal.invitation_builder.expire_paper_invitations(submission)
    journal.invitation_builder.set_note_authors_deanonymization_invitation(submission)


# {{PYTHON_SCRIPT_FILE:invitations/venue/previous_submission.py}}
