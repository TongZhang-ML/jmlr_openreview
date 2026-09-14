def process(client, invitation):
    """Remind EICs only; never run assignment archiving from the scheduler."""
    import datetime
    import openreview

    expected_id = 'JMLR/-/Annual_EIC_Archive_Reminder'
    if invitation.id != expected_id:
        raise ValueError('Unexpected annual reminder invitation.')
    current = client.get_invitation(expected_id)
    now = datetime.datetime.now(datetime.timezone.utc)
    if (current.id != expected_id or current.ddate
            or (current.expdate is not None and current.expdate <= now.timestamp() * 1000)):
        return 'inactive'
    content = current.content or {}
    if content.get('enabled', {}).get('value') is not True:
        return 'disabled'

    journal = openreview.journal.JournalRequest.get_journal(client, "{{PROD_JOURNAL_ID}}")
    if journal.venue_id != 'JMLR' or journal.get_editors_in_chief_id() != 'JMLR/Editors_In_Chief':
        raise ValueError('Annual reminder must target the JMLR EIC group.')
    message = content.get('message', {}).get('value')
    if not isinstance(message, str) or not message.strip():
        raise ValueError('Annual reminder message is missing.')
    subject_template = content.get('subject', {}).get('value')
    if not isinstance(subject_template, str) or '{year}' not in subject_template:
        raise ValueError('Annual reminder subject must include {year}.')
    subject = subject_template.format(year=now.year).strip()
    if client.get_messages(subject=subject, limit=1):
        return 'already_sent'
    client.post_message(
        subject=subject, recipients=[journal.get_editors_in_chief_id()], message=message,
        invitation=journal.get_meta_invitation_id(), signature=journal.venue_id,
        replyTo=journal.contact_info, sender=journal.get_message_sender())
    return 'sent'
