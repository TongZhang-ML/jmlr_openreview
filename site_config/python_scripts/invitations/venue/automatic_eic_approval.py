# JMLR delta: Journal exposes standard EIC approval invitations but has no
# reusable native-first helper for the two independently configurable automatic
# approval adapters.
def post_standard_eic_approval(
    client,
    approval_invitation_id,
    forum_id,
    replyto_id,
    eic_signature,
    expected_approval_value,
    comment_field=None,
    comment_text=None,
    authoritative_existing_values=(),
    readback_error='Automatic EIC approval readback failed.',
):
    """Post one standard EIC approval and require exact persisted readback."""
    def content_value(note, key):
        item = (getattr(note, 'content', None) or {}).get(key)
        return item.get('value') if isinstance(item, dict) else item

    def exact_readback(allowed_values, require_automatic_comment=False):
        replies = [
            note for note in client.get_notes(
                forum=forum_id, invitation=approval_invitation_id
            )
            if getattr(note, 'replyto', None) == replyto_id
        ]
        note = replies[0] if len(replies) == 1 else None
        invitation_matches = note and (
            approval_invitation_id
            in list(getattr(note, 'invitations', None) or [])
            or getattr(note, 'invitation', None) == approval_invitation_id
        )
        comment_matches = (
            not require_automatic_comment
            or not (comment_field and comment_text)
            or content_value(note, comment_field) == comment_text
        )
        if len(replies) > 1 or note and not (
            invitation_matches
            and getattr(note, 'forum', None) == forum_id
            and list(getattr(note, 'signatures', None) or []) == [eic_signature]
            and content_value(note, 'approval') in allowed_values
            and comment_matches
        ):
            raise openreview.OpenReviewException(readback_error)
        return note

    existing_note = exact_readback(
        (expected_approval_value,) + tuple(authoritative_existing_values),
    )
    if existing_note:
        return {
            'created': False,
            'approval_value': content_value(existing_note, 'approval'),
        }

    content = {
        'approval': {'value': expected_approval_value},
    }
    if comment_field and comment_text:
        content[comment_field] = {'value': comment_text}
    client.post_note_edit(
        invitation=approval_invitation_id,
        signatures=[eic_signature],
        note=openreview.api.Note(
            forum=forum_id,
            replyto=replyto_id,
            content=content,
        ),
        await_process=True,
    )

    persisted = exact_readback(
        (expected_approval_value,),
        require_automatic_comment=True,
    )
    if not persisted:
        raise openreview.OpenReviewException(readback_error)
    return {'created': True, 'approval_value': expected_approval_value}
