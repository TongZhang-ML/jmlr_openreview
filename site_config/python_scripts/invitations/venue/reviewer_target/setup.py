def process(client, edit, invitation):
    _native_under_review(client, edit, invitation)
    journal = openreview.journal.JournalRequest.get_journal(client, "{{PROD_JOURNAL_ID}}")
    configure_reviewer_target(client, journal, client.get_note(edit.note.id))


def configure_reviewer_target(client, journal, paper):
    if not reviewer_target_open(client, journal, paper):
        return
    task = client.get_invitation(journal.get_reviewer_assignment_id(number=paper.number))
    editors = journal.get_action_editors_id(number=paper.number)
    authors = journal.get_authors_id(number=paper.number)
    eics = journal.get_editors_in_chief_id()
    signature_prefix = journal.get_action_editors_id(number=paper.number, anon=True)
    venue = journal.venue_id
    readers = [venue, editors, eics]
    title = 'Number of expected reviewers'
    target_id = reviewer_target_invitation(journal, paper)
    if len(task.date_processes or []) != 1:
        raise openreview.OpenReviewException('The native Reviewer Assignment task has changed.')
    reminder = task.date_processes[0].copy()
    native_script = reminder['script']
    if not native_script.startswith('def process(client, invitation):') or 'ae_edge_reminder_script' not in native_script:
        raise openreview.OpenReviewException('The native Reviewer Assignment reminder has changed.')

    target = openreview.api.Invitation(id=target_id, invitees=readers, noninvitees=[authors],
        readers=readers, writers=[venue], signatures=[venue], maxReplies=1, edit={
            'readers': readers, 'nonreaders': [authors], 'writers': readers,
            'signatures': {'param': {'items': [
                {'value': venue, 'optional': True}, {'value': eics, 'optional': True},
                {'prefix': signature_prefix, 'optional': True},
            ]}},
            'note': {'id': {'param': {'withInvitation': target_id, 'optional': True}},
                'forum': paper.id, 'replyto': paper.id, 'readers': readers, 'nonreaders': [authors],
                'writers': readers, 'signatures': ['${3/signatures}'], 'content': {
                    'title': {'value': {'param': {'type': 'string', 'const': title, 'hidden': True}}},
                    'number_of_expected_reviewers': {
                        'description': 'Choose how many reviews you expect this round. OpenReview uses this number for reviewer assignment, review sharing, and reviewer rating.',
                        'value': {'param': {'type': 'string', 'input': 'select', 'enum': ['1', '2', '3'], 'default': '3'}},
                    },
            }},
        }, preprocess="{{PYTHON_SCRIPT_JSON:invitations/venue/reviewer_target/preprocess.py}}",
        process="{{PYTHON_SCRIPT_JSON:invitations/venue/reviewer_target/process.py}}")
    journal.invitation_builder.save_invitation(target)
    record = reviewer_target_note(client, journal, paper)
    if not record:
        client.post_note_edit(invitation=target_id, signatures=[venue],
            note=openreview.api.Note(forum=paper.id, replyto=paper.id,
                content={'title': {'value': title},
                         'number_of_expected_reviewers': {'value': str(journal.get_number_of_reviewers())}}))

    wrapper = "{{PYTHON_SCRIPT_JSON:invitations/venue/reviewer_target/reminder.py}}"
    native_entry = 'def _native_assignment_reminder(client, invitation):'
    if '\n' + native_entry in native_script:
        _, _, body = native_script.partition('\n' + native_entry)
        wrapped_script = wrapper + '\n' + native_entry + body
    else:
        wrapped_script = wrapper + '\n' + native_script.replace('def process(', 'def _native_assignment_reminder(', 1)
    if wrapped_script != native_script:
        reminder['script'] = wrapped_script
        task.date_processes = [reminder]
        journal.invitation_builder.save_invitation(task)


# {{NATIVE_JOURNAL_CALLBACK:process/under_review_submission_process.py:process:_native_under_review}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/reviewer_target/common.py}}
