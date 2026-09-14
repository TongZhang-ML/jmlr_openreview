def process(client, edge, invitation):
    """Create Ready once, then allow only an in-place Ready-to-Published update."""
    journal = openreview.journal.JournalRequest.get_journal(client, "{{PROD_JOURNAL_ID}}")
    submission = client.get_note(edge.head)
    venue = journal.venue_id
    if edge.tail != venue:
        raise openreview.OpenReviewException('Publication state must point to the journal group.')
    venue_id = submission.content.get('venueid', {}).get('value')
    if venue_id not in (journal.accepted_venue_id, venue):
        raise openreview.OpenReviewException('Publication state is only valid for an accepted paper.')

    current = client.get_edges(invitation=invitation.id, head=edge.head, tail=venue)
    if len(current) > 1:
        raise openreview.OpenReviewException('More than one publication state edge is not allowed.')

    previous = None
    # OpenReview assigns an id before running preprocess for a new Edge. Only
    # resolve that id as an update when an active state already exists.
    if getattr(edge, 'id', None) and current:
        previous = client.get_edge(edge.id)

    signatures = set(edge.signatures or [])
    if previous is None:
        if current or edge.label != 'Ready' or signatures != {venue}:
            raise openreview.OpenReviewException('Only the journal may create the one initial Ready state.')
        return

    if (
        previous.invitation != invitation.id or previous.head != edge.head
        or previous.tail != venue or len(current) != 1 or current[0].id != previous.id
    ):
        raise openreview.OpenReviewException('Publication state updates must target the existing state edge.')
    editors = {journal.get_editors_in_chief_id(), f'{venue}/Production_Editors'}
    if (
        previous.label != 'Ready' or edge.label != 'Published'
        or len(signatures) != 1 or not signatures.issubset(editors)
    ):
        raise openreview.OpenReviewException(
            'The only publication state transition is Ready to Published by an Editor-in-Chief or Production Editor.'
        )
