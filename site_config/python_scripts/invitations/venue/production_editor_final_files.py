"""Preserve paper-scoped access to accepted records and final file fields."""


def _with_production_editors(readers, venue_id, paper_prefix):
    if readers is not None and (not isinstance(readers, list) or any(not isinstance(reader, str) for reader in readers)):
        raise openreview.OpenReviewException('Accepted JMLR access requires explicit reader lists.')
    current = list(readers or [])
    if 'everyone' in current:
        raise openreview.OpenReviewException('Accepted JMLR records and files must remain private.')
    scoped = {f'{venue_id}/{role}': f'{paper_prefix}/{role}'
              for role in ('Action_Editors', 'Authors', 'Reviewers')}
    required = [venue_id, f'{venue_id}/Editors_In_Chief', f'{paper_prefix}/Action_Editors',
                f'{paper_prefix}/Authors', f'{venue_id}/Production_Editors']
    current = [scoped.get(reader, reader) for reader in current]
    if any(reader not in required + [f'{paper_prefix}/Reviewers'] for reader in current):
        raise openreview.OpenReviewException('Accepted JMLR readers must use the required paper-scoped roles.')
    return list(dict.fromkeys(current + required))


def preserve_production_editor_revision_file_readers(journal, revision):
    """Paper-scope native readers and keep final files available to Production Editors."""
    content = revision.edit.get('note', {}).get('content', {})
    fields = [content[name] for name in ('pdf', 'supplementary_material') if name in content]
    if not fields:
        return
    readers = revision.edit.get('readers')
    if not isinstance(readers, list):
        raise openreview.OpenReviewException('JMLR EIC Revision file readers must be an explicit list.')
    paper_prefix, separator, invitation_name = revision.id.rpartition('/-/')
    number = paper_prefix.removeprefix(f'{journal.venue_id}/Paper')
    if (not separator or invitation_name != 'EIC_Revision' or not number.isdigit()
            or int(number) < 1 or paper_prefix != f'{journal.venue_id}/Paper{int(number)}'):
        raise openreview.OpenReviewException('JMLR EIC Revision must be paper-scoped.')
    scoped_readers = _with_production_editors(readers, journal.venue_id, paper_prefix)
    # Journal leaves this note-number template in generated file-field schemas.
    # Resolve only its known paper roles, using the validated invitation identity;
    # actual root/file reader lists must still contain concrete group IDs.
    native_file_roles = {f'{journal.venue_id}/Paper${{4/number}}/{role}': f'{paper_prefix}/{role}'
                         for role in ('Action_Editors', 'Authors', 'Reviewers')}
    # Validate every field before changing the invitation, including empty fields.
    file_readers = []
    for field in fields:
        current = field.get('readers', scoped_readers)
        if isinstance(current, list):
            current = [native_file_roles.get(reader, reader) if isinstance(reader, str) else reader
                       for reader in current]
        file_readers.append(_with_production_editors(current, journal.venue_id, paper_prefix))
    revision.edit['readers'] = scoped_readers
    for field, readers in zip(fields, file_readers):
        field['readers'] = readers


def grant_production_editor_final_file_access(client, journal, submission):
    """Complete the required readers, including present but empty file fields."""
    number = getattr(submission, 'number', None)
    if type(number) is not int or number < 1:
        raise openreview.OpenReviewException('Accepted JMLR paper number is required.')
    paper_prefix = f'{journal.venue_id}/Paper{number}'
    original_readers = getattr(submission, 'readers', None)
    note_readers = _with_production_editors(original_readers, journal.venue_id, paper_prefix)
    content = getattr(submission, 'content', None) or {}
    updated_content = {}
    for field_name in ('pdf', 'supplementary_material'):
        field = content.get(field_name)
        if not isinstance(field, dict):
            continue
        # An unrestricted field inherits the root readers. Preserve them when
        # introducing explicit file readers for the production handoff.
        field_readers = _with_production_editors(
            field.get('readers', original_readers), journal.venue_id, paper_prefix
        )
        if field.get('readers') != field_readers:
            updated_content[field_name] = dict(field, readers=field_readers)
    if note_readers == original_readers and not updated_content:
        return
    note = openreview.api.Note(id=submission.id)
    if note_readers != original_readers:
        note.readers = note_readers
    if updated_content:
        note.content = updated_content
    client.post_note_edit(
        invitation=journal.get_meta_invitation_id(),
        signatures=[journal.venue_id],
        note=note,
    )
