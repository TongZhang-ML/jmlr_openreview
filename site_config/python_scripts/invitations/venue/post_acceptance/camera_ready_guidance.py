def build_author_camera_ready_description(
    base_description, author_guidelines_url, dates_block
):
    return "{{MESSAGE_TEMPLATE_JSON:author/camera_ready_guidance.txt}}".format(
        base_description=base_description,
        author_guidelines_url=author_guidelines_url,
        dates_block=dates_block,
    ).rstrip('\n')


def apply_camera_ready_guidance(client, journal, submission, decision):
    """Add JMLR publication guidance after automatic approval settles."""
    revision = wait_for_native_invitation(
        client,
        journal.get_camera_ready_revision_id(number=submission.number),
        'Camera-ready JMLR setup did not become ready.',
    )
    current_description = revision.edit['note']['content']['pdf'].get('description')
    fields = get_camera_ready_template_fields(client, journal, submission, decision)
    author_guidelines_url = journal.get_website_url(
        'camera_ready_author_guidelines'
    )
    dates_block = fields['camera_ready_dates_block']
    pdf_field = revision.edit['note']['content']['pdf']
    base_description = current_description or ''
    for heading in ('**Prepare your PDF**', 'Official JMLR Author Guidelines:', 'JMLR LaTeX metadata:'):
        base_description = base_description.partition(f'\n\n{heading}')[0]
    pdf_field['description'] = build_author_camera_ready_description(
        base_description, author_guidelines_url, dates_block
    )
    if current_description == pdf_field['description']:
        return
    client.post_invitation_edit(
        invitations=journal.get_meta_invitation_id(),
        signatures=[journal.venue_id],
        invitation=revision,
        replacement=True,
    )
    applied = client.get_invitation(revision.id)
    applied_description = applied.edit['note']['content']['pdf']['description']
    if applied_description != pdf_field['description']:
        raise openreview.OpenReviewException(
            'Camera-ready JMLR guidance readback failed.'
        )


# {{PYTHON_SCRIPT_FILE:invitations/venue/camera_ready_template_fields.py}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/native_setup_wait.py}}
