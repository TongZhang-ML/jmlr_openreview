"""Resolve JMLR's expected reviewer count for a paper."""


def reviewer_target_invitation(journal, paper):
    task = journal.get_reviewer_assignment_id(number=paper.number)
    return f'{task.rsplit("/", 1)[0]}/Number_of_Expected_Reviewers'


def reviewer_target_note(client, journal, paper):
    notes = client.get_notes(forum=paper.id, invitation=reviewer_target_invitation(journal, paper), limit=2)
    if len(notes) > 1 or (notes and (notes[0].forum != paper.id or notes[0].replyto != paper.id)):
        raise openreview.OpenReviewException('Invalid reviewer target record.')
    return notes[0] if notes else None


def reviewer_target(client, journal, paper):
    return reviewer_target_value(journal, reviewer_target_note(client, journal, paper))


def reviewer_target_value(journal, record):
    value = record.content.get('number_of_expected_reviewers', {}).get('value') if record else None
    return int(value) if value in ('1', '2', '3') else journal.get_number_of_reviewers()


def reviewer_target_open(client, journal, paper):
    return (not paper.ddate and paper.id == paper.forum
            and paper.domain == journal.venue_id
            and paper.content.get('venueid', {}).get('value') == journal.under_review_venue_id
            and not client.get_notes(forum=paper.id, invitation=journal.get_ae_decision_id(paper.number), limit=1))


def reviewer_assignment_count(client, journal, paper):
    return client.get_edges_count(invitation=journal.get_reviewer_assignment_id(), head=paper.id)


def reconcile_reviewer_target(client, journal, paper):
    if not reviewer_target_open(client, journal, paper):
        return
    invitation = journal.get_reviewer_assignment_id(number=paper.number)
    tail = journal.get_reviewers_id()
    edges = client.get_edges(invitation=invitation, head=paper.id, tail=tail)
    if reviewer_assignment_count(client, journal, paper) >= reviewer_target(client, journal, paper):
        if not edges:
            client.post_edge(openreview.api.Edge(invitation=invitation, head=paper.id, tail=tail,
                signatures=[journal.get_action_editors_id(number=paper.number)], weight=1))
    elif edges:
        import time
        for edge in edges:
            edge.ddate = int(time.time() * 1000)
            client.post_edge(edge)


def review_workflow_invitation_exists(client, invitation_id):
    try:
        client.get_invitation(invitation_id)
    except openreview.OpenReviewException as error:
        details = error.args[0] if error.args and isinstance(error.args[0], dict) else {}
        if details.get('name') != 'NotFoundError' and details.get('status') != 404:
            raise
        return False
    else:
        return True
