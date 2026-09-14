"""Replace Journal's venue-wide AE readers with the paper's AE group."""


def _paper_scoped(readers, venue_wide, paper_scoped):
    if isinstance(readers, list):
        if venue_wide not in readers:
            return None
        return [paper_scoped if reader == venue_wide else reader for reader in readers]
    if isinstance(readers, dict):
        param = readers.get('param')
        items = param.get('items') if isinstance(param, dict) else None
        if not isinstance(items, list) or not any(
            isinstance(item, dict) and item.get('value') == venue_wide for item in items
        ):
            return None
        scoped_items = []
        for item in items:
            scoped = ({**item, 'value': paper_scoped} if isinstance(item, dict)
                      and item.get('value') == venue_wide else item)
            if scoped not in scoped_items:
                scoped_items.append(scoped)
        return {**readers, 'param': {**param, 'items': scoped_items}}
    return None


def _narrow_note(client, journal, note, venue_wide, paper_scoped):
    readers = _paper_scoped(getattr(note, 'readers', None), venue_wide, paper_scoped)
    if readers is None or 'everyone' in readers:
        return
    client.post_note_edit(
        invitation=journal.get_meta_invitation_id(),
        signatures=[journal.venue_id],
        note=openreview.api.Note(id=note.id, readers=readers),
    )


def _narrow_invitation(client, journal, invitation_id, venue_wide, paper_scoped):
    try:
        invitation = client.get_invitation(id=invitation_id)
    except openreview.OpenReviewException as error:
        details = error.args[0] if error.args and isinstance(error.args[0], dict) else {}
        if details.get('name') == 'NotFoundError' or details.get('status') == 404:
            return
        raise
    edit = getattr(invitation, 'edit', None)
    note = edit.get('note') if isinstance(edit, dict) else None
    edit_readers = _paper_scoped(
        edit.get('readers') if isinstance(edit, dict) else None,
        venue_wide, paper_scoped,
    )
    note_readers = _paper_scoped(
        note.get('readers') if isinstance(note, dict) else None,
        venue_wide, paper_scoped,
    )
    replacement = {}
    if edit_readers is not None:
        replacement['readers'] = edit_readers
    if note_readers is not None:
        replacement['note'] = {'readers': note_readers}
    if not replacement:
        return
    client.post_invitation_edit(
        invitations=journal.get_meta_invitation_id(),
        signatures=[journal.venue_id],
        invitation=openreview.api.Invitation(
            id=invitation_id, edit=replacement
        ),
    )


def _narrow_history(client, journal, submission, venue_wide, paper_scoped):
    for edit in client.get_note_edits(note_id=submission.id, sort='tmdate:asc'):
        readers = _paper_scoped(
            getattr(edit, 'readers', None), venue_wide, paper_scoped
        )
        if readers is None or 'everyone' in readers:
            continue
        edit.readers = readers
        edit.note.mdate = None
        edit.note.cdate = None
        edit.note.forum = None
        edit.invitation = journal.get_meta_invitation_id()
        edit.signatures = [journal.venue_id]
        client.post_edit(edit)


def narrow_action_editor_readers(client, journal, submission):
    """Scope every record of one submission to its own Action Editor group."""
    number = getattr(submission, 'number', None)
    if not isinstance(number, int):
        return
    venue_wide = journal.get_action_editors_id()
    paper_scoped = journal.get_action_editors_id(number=number)
    if venue_wide == paper_scoped:
        return
    for note in client.get_all_notes(forum=submission.id):
        _narrow_note(client, journal, note, venue_wide, paper_scoped)
    _narrow_history(client, journal, submission, venue_wide, paper_scoped)
    invitation_ids = [
        f'{journal.venue_id}/Paper{number}/-/Revision',
        journal.get_review_id(number=number),
        journal.get_ae_decision_id(number=number),
        f'{journal.venue_id}/Paper{number}/-/Official_Comment',
        journal.get_withdrawal_id(number=number),
    ]
    invitation_ids.extend(
        invitation.id
        for invitation in client.get_invitations(replyForum=submission.id)
        if invitation.id.endswith('/-/Rating')
    )
    for invitation_id in invitation_ids:
        _narrow_invitation(client, journal, invitation_id, venue_wide, paper_scoped)
