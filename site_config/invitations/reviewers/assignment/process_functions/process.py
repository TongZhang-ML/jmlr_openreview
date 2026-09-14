def process_update(client, edge, invitation, existing_edge):
    """Keep the Journal Python dateprocess entry point as the first token."""
    return _process_update_with_selected_template(
        client, edge, invitation, existing_edge
    )

# {{PYTHON_SCRIPT_FILE:invitations/venue/previous_submission.py}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/under_review/previous_submission_reviewer_policy.py}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/assignment_template_client.py}}
# {{NATIVE_JOURNAL_CALLBACK:process/reviewer_assignment_process.py:process_update:_native_reviewer_assignment_process_update}}

INITIAL_ASSIGNMENT_TEMPLATE = "{{EMAIL_TEMPLATE_JSON:reviewer/assignment_initial.txt}}"
CONTINUITY_ASSIGNMENT_TEMPLATE = "{{EMAIL_TEMPLATE_JSON:reviewer/assignment_continuity.txt}}"


def _process_update_with_selected_template(client, edge, invitation, existing_edge):
    journal = openreview.journal.JournalRequest.get_journal(client, "{{PROD_JOURNAL_ID}}")
    submission = client.get_note(edge.head)
    continuity = (
        not edge.ddate
        and active_prior_reviewer_assignment(client, journal, submission, edge.tail)
    )
    template = CONTINUITY_ASSIGNMENT_TEMPLATE if continuity else INITIAL_ASSIGNMENT_TEMPLATE
    wrapped_client = AssignmentTemplateClient(
        client, journal.get_reviewers_id(), template
    )
    try:
        return _native_reviewer_assignment_process_update(
            wrapped_client, edge, invitation, existing_edge
        )
    except Exception as error:
        raise openreview.OpenReviewException(
            f'Reviewer assignment side effect failed: '
            f'{type(error).__name__}: {error}'
        ) from error
