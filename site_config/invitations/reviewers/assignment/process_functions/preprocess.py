def process(client, edge, invitation):
    """Keep the Journal Python preprocess entry point as the first token."""
    journal = openreview.journal.JournalRequest.get_journal(
        client, "{{PROD_JOURNAL_ID}}"
    )
    submission = client.get_note(edge.head)
    assignment_invitation_id = (
        getattr(edge, 'invitation', None)
        or getattr(invitation, 'id', None)
        or journal.get_reviewer_assignment_id()
    )

    def compute_assignment_conflicts(profile_id):
        try:
            return journal.assignment.compute_conflicts(submission, profile_id)
        except Exception:
            raise openreview.OpenReviewException(
                'Can not verify assignment conflicts; assignment was not changed.'
            )

    venue_id = submission.content.get('venueid', {}).get('value')
    if venue_id != journal.under_review_venue_id:
        raise openreview.OpenReviewException(
            f'Can not edit assignments for this submission: {venue_id}'
        )

    actor_id = getattr(edge, 'tauthor', None)
    if not actor_id:
        raise openreview.OpenReviewException(
            'Can not verify assignment actor; assignment was not changed.'
        )
    try:
        actor_is_author = bool(client.get_groups(
            id=journal.get_authors_id(number=submission.number),
            member=actor_id,
        ))
    except Exception:
        raise openreview.OpenReviewException(
            'Can not verify submission authors; assignment was not changed.'
        )
    if actor_is_author:
        raise openreview.OpenReviewException(
            'Submission authors can not change reviewer assignments.'
        )

    decisions = client.get_notes(
        invitation=journal.get_ae_decision_id(number=submission.number)
    )
    if any(not decision.ddate for decision in decisions):
        raise openreview.OpenReviewException(
            f'Can not edit assignments, a decision has already been posted for '
            f'this submission: {submission.number}.'
        )

    if edge.ddate:
        return _native_reviewer_assignment_preprocess(client, edge, invitation)

    global_assignment_invitation_id = journal.get_reviewer_assignment_id()
    paper_assignment_invitation_id = journal.get_reviewer_assignment_id(number=submission.number)
    if assignment_invitation_id != global_assignment_invitation_id:
        raise openreview.OpenReviewException(
            f'Can not add assignment through {assignment_invitation_id}; '
            f'use {global_assignment_invitation_id}.'
        )
    active_invitation = openreview.tools.get_invitation(
        client, paper_assignment_invitation_id
    )
    if active_invitation is None:
        raise openreview.OpenReviewException(
            'Can not add assignment, invitation is not active yet.'
        )

    existing_assignments = client.get_edges(
        invitation=global_assignment_invitation_id,
        head=submission.id,
        tail=edge.tail,
    )
    if any(not assignment.ddate for assignment in existing_assignments):
        raise openreview.OpenReviewException(
            f'Can not add assignment, reviewer {edge.tail} is already assigned to this paper.'
        )

    if compute_assignment_conflicts(edge.tail):
        raise openreview.OpenReviewException(
            f'Can not add assignment, conflict detected for {edge.tail}.'
        )

    is_external_acceptance = is_external_reviewer_acceptance_assignment(client, journal, edge)
    if (
        not is_external_acceptance
        and not client.get_groups(member=edge.tail, id=journal.get_reviewers_id())
    ):
        raise openreview.OpenReviewException(
            f'Can not add assignment, reviewer {edge.tail} is not a member of '
            f'{journal.get_reviewers_id()}.'
        )

    edges = client.get_edges(invitation=journal.get_reviewer_availability_id(), tail=edge.tail)
    availability_edge = edges[0] if edges else None
    if availability_edge and availability_edge.label == 'Unavailable':
        raise openreview.OpenReviewException(
            f'Reviewer {edge.tail} is unavailable.'
        )

    if is_external_acceptance:
        return

    # Keep the existing linked-round backend exception. The unchanged native
    # reviewer browser may still disable Assign before this callback is reached.
    if active_prior_reviewer_assignment(client, journal, submission, edge.tail):
        return

    pending_review_edges = client.get_edges(
        invitation=journal.get_reviewer_pending_review_id(), tail=edge.tail
    )
    if pending_review_edges and pending_review_edges[0].weight >= 1:
        raise openreview.OpenReviewException(
            f'Can not add assignment, reviewer {edge.tail} has '
            f'{pending_review_edges[0].weight} pending reviews.'
        )


# JMLR delta: share the server-only linked-submission and acceptance helpers.
# {{PYTHON_SCRIPT_FILE:invitations/venue/previous_submission.py}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/under_review/previous_submission_reviewer_policy.py}}
# {{PYTHON_SCRIPT_FILE:invitations/venue/under_review/external_reviewer_acceptance.py}}
# {{NATIVE_JOURNAL_CALLBACK:process/reviewer_assignment_pre_process.py:process:_native_reviewer_assignment_preprocess}}
