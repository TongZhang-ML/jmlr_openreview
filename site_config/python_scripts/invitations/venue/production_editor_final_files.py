"""Give Production Editors the accepted record and its final files."""


def _with_production_editors(readers, production_editors_id):
    current = list(readers or [])
    if 'everyone' in current or production_editors_id in current:
        return None
    return current + [production_editors_id]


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
    if not separator or invitation_name != 'EIC_Revision' or not paper_prefix.startswith(f'{journal.venue_id}/Paper'):
        raise openreview.OpenReviewException('JMLR EIC Revision must be paper-scoped.')
    venue_groups = {
        f'{journal.venue_id}/Action_Editors': f'{paper_prefix}/Action_Editors',
        f'{journal.venue_id}/Reviewers': f'{paper_prefix}/Reviewers',
        f'{journal.venue_id}/Authors': f'{paper_prefix}/Authors',
    }
    scoped_readers = list(dict.fromkeys(venue_groups.get(reader, reader) for reader in readers))
    revision.edit['readers'] = scoped_readers
    file_readers = list(dict.fromkeys(scoped_readers + [f'{journal.venue_id}/Production_Editors']))
    for field in fields:
        field['readers'] = list(file_readers)


def grant_production_editor_final_file_access(client, journal, submission):
    """Add the Production Editors group to the record and its final files."""
    production_editors_id = f'{journal.venue_id}/Production_Editors'
    note_readers = _with_production_editors(
        getattr(submission, 'readers', None), production_editors_id
    )
    content = getattr(submission, 'content', None) or {}
    updated_content = {}
    for field_name in ('pdf', 'supplementary_material'):
        field = content.get(field_name)
        if not isinstance(field, dict) or not field.get('value'):
            continue
        field_readers = _with_production_editors(field.get('readers'), production_editors_id)
        if field_readers:
            updated_content[field_name] = {
                'value': field['value'], 'readers': field_readers,
            }
    if not note_readers and not updated_content:
        return
    note = openreview.api.Note(id=submission.id)
    if note_readers:
        note.readers = note_readers
    if updated_content:
        note.content = updated_content
    client.post_note_edit(
        invitation=journal.get_meta_invitation_id(),
        signatures=[journal.venue_id],
        note=note,
    )
